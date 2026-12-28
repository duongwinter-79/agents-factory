from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from factory.allowlist import ToolDenied, check_tool
from factory.audit import append_event
from factory.clock import today_iso

SNAPSHOT_NAME = "ads-snapshot.json"
ADS_REPORT_DIR = "reports/ads"

HEADER_ALIASES = {
    "campaign": ("campaign name", "campaign", "tên chiến dịch"),
    "adset": ("ad set name", "ad set", "adset name"),
    "day": ("day", "date", "ngày"),
    "impressions": ("impressions", "lượt hiển thị"),
    "clicks": ("clicks", "link clicks", "lượt click", "clicks (all)", "lượt click (tất cả)"),
    "spend": ("amount spent", "spend", "số tiền đã chi tiêu"),
    "results": ("results", "kết quả"),
    "period_start": ("reporting starts",),
    "period_end": ("reporting ends",),
}
CURRENCY_SUFFIX_RE = re.compile(r"\s*\(([a-z]{3})\)$")
ZERO_DECIMAL_CURRENCIES = frozenset({"VND", "JPY", "KRW"})
THOUSANDS_RE = re.compile(r"[+-]?\d{1,3}(?:\.\d{3})+|[+-]?\d{1,3}(?:,\d{3})+")
DECIMAL_RE = re.compile(r"[+-]?\d+(?:[.,]\d+)?")
MIXED_RE = re.compile(r"[+-]?\d{1,3}(?:,\d{3})+\.\d+|[+-]?\d{1,3}(?:\.\d{3})+,\d+")


class AdsChangeDenied(PermissionError):
    pass


def _norm(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def _map_headers(fieldnames: list[str] | None) -> dict[str, str]:
    mapped: dict[str, str] = {}
    if not fieldnames:
        return mapped
    lookup = {_norm(name): name for name in fieldnames}
    # The spend column carries the account currency, e.g. "Amount spent (VND)".
    for name in fieldnames:
        lookup.setdefault(CURRENCY_SUFFIX_RE.sub("", _norm(name)), name)
    for key, aliases in HEADER_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                mapped[key] = lookup[alias]
                break
    return mapped


def _number(raw: str | None, *, whole: bool = False) -> float | None:
    """Parse one cell. Blank is None; text that is not one clear number raises ValueError.

    ``whole`` marks counts and currencies without decimals, where "1.500" can only mean 1500.
    """
    text = re.sub(r"\s", "", str(raw or ""))
    if not text:
        return None
    if THOUSANDS_RE.fullmatch(text):
        if text.lstrip("+-").startswith(("0.", "0,")) and len(re.findall(r"[.,]", text)) == 1:
            return float(text.replace(",", "."))
        if text.count(".") == 1:
            if not whole:
                raise ValueError(text)
        return float(text.replace(".", "").replace(",", ""))
    if MIXED_RE.fullmatch(text):
        decimal = max(text.rfind("."), text.rfind(","))
        return float(re.sub(r"[.,]", "", text[:decimal]) + "." + text[decimal + 1 :])
    if DECIMAL_RE.fullmatch(text):
        return float(text.replace(",", "."))
    raise ValueError(text)


def _currency(spend_header: str) -> str:
    match = CURRENCY_SUFFIX_RE.search(_norm(spend_header))
    return match.group(1).upper() if match else "as_in_csv"


def _period(starts: list[str], ends: list[str]) -> tuple[str | None, str | None]:
    """Text order equals date order only for YYYY-MM-DD, so other formats stay unread."""
    if not starts or not ends:
        return None, None
    if not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) for value in starts + ends):
        return None, None
    return min(starts), max(ends)


def _cell(row: dict, headers: dict[str, str], key: str) -> str:
    return str(row.get(headers[key]) or "").strip() if key in headers else ""


def _split_summary_rows(rows: list[dict], headers: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Ads Manager can export a totals row, which leaves the name or day cell blank."""
    labels = [
        key
        for key in ("campaign", "adset", "day")
        if any(_cell(row, headers, key) for row in rows)
    ]
    detail = [row for row in rows if all(_cell(row, headers, key) for key in labels)]
    summary = [row for row in rows if not all(_cell(row, headers, key) for key in labels)]
    return (detail, summary) if detail else (rows, [])


def read_csv_rows(path: Path) -> tuple[list[dict], dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = _map_headers(reader.fieldnames)
        rows = [dict(row) for row in reader]
    return rows, headers


COLUMN_NAMES = {"impressions": "Impressions", "clicks": "Clicks", "spend": "Amount spent"}


def analyze_csv(path: Path) -> dict:
    if not path.is_file():
        return {
            "status": "not read",
            "source": str(path),
            "reason": "Không tìm thấy file CSV.",
        }
    rows, headers = read_csv_rows(path)
    required = ("impressions", "clicks", "spend")
    missing = [key for key in required if key not in headers]
    if missing:
        return {
            "status": "not read",
            "source": str(path),
            "reason": "File CSV thiếu các cột: "
            + ", ".join(COLUMN_NAMES[key] for key in missing)
            + ". Các cột có trong file: "
            + (", ".join(name for name in rows[0] if name) if rows else "không đọc được"),
        }

    currency = _currency(headers["spend"])
    whole = {
        "impressions": True,
        "clicks": True,
        "spend": currency in ZERO_DECIMAL_CURRENCIES,
        "results": True,
    }
    metrics = [key for key in whole if key in headers]
    detail, summary = _split_summary_rows(rows, headers)

    def read(row: dict) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        for key in metrics:
            try:
                values[key] = _number(row.get(headers[key]), whole=whole[key])
            except ValueError as exc:
                raise ValueError(f"Không rõ phải đọc số `{exc}` ở cột `{headers[key]}` như thế nào.") from None
        return values

    totals = {key: 0.0 for key in metrics}
    used: list[dict] = []
    skipped = blanks = 0
    seen: set[str] = set()
    try:
        for row in detail:
            values = read(row)
            if all(values[key] is None for key in required):
                skipped += 1
                continue
            # A blank cell is one missing number. It must not take the row's spend with it.
            used.append(row)
            blanks += any(values[key] is None for key in required)
            for key, value in values.items():
                if value is not None:
                    seen.add(key)
                    totals[key] += value
        for row in summary:
            values = read(row)
            for key in ("impressions", "spend"):
                value = values[key]
                if value is not None and abs(value - totals[key]) > max(1.0, totals[key] * 0.01):
                    raise ValueError(
                        "Có một dòng thiếu tên hoặc ngày, và số trên dòng đó không khớp với tổng của các dòng còn lại. "
                        "Hãy xuất lại file và bỏ chọn dòng tổng (summary row)."
                    )
    except ValueError as exc:
        return {"status": "not read", "source": str(path), "reason": str(exc)}

    empty = [key for key in required if key not in seen]
    if empty:
        return {
            "status": "not read",
            "source": str(path),
            "reason": "Trong file không có số nào ở các cột: " + ", ".join(COLUMN_NAMES[key] for key in empty) + ".",
        }

    impressions, clicks, spend = totals["impressions"], totals["clicks"], totals["spend"]
    days = [_cell(row, headers, "day") for row in used if _cell(row, headers, "day")]
    date_from, date_to = _period(days, days)
    if not days:
        date_from, date_to = _period(
            [_cell(row, headers, "period_start") for row in used if _cell(row, headers, "period_start")],
            [_cell(row, headers, "period_end") for row in used if _cell(row, headers, "period_end")],
        )

    return {
        "status": "ok",
        "source": str(path).replace("\\", "/"),
        "platform": "meta",
        "ingest": "csv",
        "date_from": date_from,
        "date_to": date_to,
        "campaigns": sorted({_cell(row, headers, "campaign") for row in used} - {""}),
        "rows_used": len(used),
        "rows_skipped": skipped,
        "rows_with_blanks": blanks,
        "summary_rows": len(summary),
        "impressions": impressions,
        "clicks": clicks,
        "clicks_column": headers["clicks"],
        "spend": spend,
        "currency": currency,
        "results": totals.get("results"),
        "ctr": (clicks / impressions) if impressions else None,
        "cpc": (spend / clicks) if clicks else None,
        "budget_changes": False,
    }


def render_ads_commentary(snapshot: dict) -> str:
    if snapshot.get("status") != "ok":
        return (
            "# Phân tích quảng cáo\n\n"
            f"- File: {snapshot.get('source', 'not read')}\n"
            "- Kết quả: chưa đọc được (not read)\n"
            f"- Lý do: {snapshot.get('reason', 'không rõ')}\n"
            "- Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch.\n"
        )
    ctr = snapshot.get("ctr")
    cpc = snapshot.get("cpc")
    ctr_text = "không tính được" if ctr is None else f"{ctr * 100:.2f}%"
    cpc_text = "không tính được" if cpc is None else f"{cpc:.2f}"
    results = snapshot.get("results")
    results_text = "không có trong file (not read)" if results is None else str(int(results) if results == int(results) else results)
    date_from = snapshot.get("date_from") or "không rõ"
    date_to = snapshot.get("date_to") or "không rõ"
    lines = [
        "# Phân tích quảng cáo",
        "",
        f"- File: `{snapshot.get('source')}`",
        f"- Thời gian: từ {date_from} đến {date_to}",
        "- Nền tảng: Meta (đọc từ file CSV của Ads Manager, chưa kết nối Ads Insights)",
        f"- Chi tiêu (spend): {snapshot.get('spend')} {snapshot.get('currency')}",
        f"- Lượt hiển thị (impressions): {int(snapshot['impressions']) if snapshot['impressions'] == int(snapshot['impressions']) else snapshot['impressions']}",
        f"- Lượt nhấp (clicks): {int(snapshot['clicks']) if snapshot['clicks'] == int(snapshot['clicks']) else snapshot['clicks']}",
        f"- Cột dùng để tính lượt nhấp: `{snapshot.get('clicks_column')}`",
        f"- Tỷ lệ nhấp (CTR): {ctr_text}",
        f"- Chi phí mỗi lượt nhấp (CPC): {cpc_text} {snapshot.get('currency')}",
        f"- Kết quả (results): {results_text}",
        f"- Số dòng đã tính: {snapshot.get('rows_used')}. "
        f"Số dòng bỏ qua vì không có số liệu: {snapshot.get('rows_skipped')}. "
        f"Số dòng có ô trống, được tính là 0: {snapshot.get('rows_with_blanks')}. "
        f"Số dòng tổng, không cộng vào kết quả: {snapshot.get('summary_rows')}.",
        "",
        "Các số trên được lấy trực tiếp từ file CSV. "
        "Số liệu quảng cáo có thể là ước tính và còn thay đổi sau khi chiến dịch kết thúc.",
        "Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch, kể cả khi bạn đồng ý. "
        "Nếu cần điều chỉnh, bạn hãy tự làm trên trang quảng cáo.",
        "",
    ]
    return "\n".join(lines)


def snapshot_path(root: Path) -> Path:
    return root / "reports" / SNAPSHOT_NAME


def write_snapshot(root: Path, snapshot: dict) -> Path:
    path = snapshot_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_snapshot(root: Path) -> dict | None:
    path = snapshot_path(root)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def analyze_and_write(root: Path, csv_path: Path) -> dict:
    check_tool("read_ads_csv")
    snapshot = analyze_csv(csv_path)
    report_path = root / ADS_REPORT_DIR / f"{today_iso()}.md"
    if snapshot["status"] == "ok":
        # A file that cannot be read must not replace the last good result.
        write_snapshot(root, snapshot)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(render_ads_commentary(snapshot), encoding="utf-8")
    append_event(
        root,
        {
            "kind": "ads_analyze",
            "source": snapshot.get("source"),
            "status": snapshot.get("status"),
            "result": snapshot.get("status"),
        },
    )
    if snapshot["status"] == "ok":
        snapshot["report_path"] = str(report_path)
    return snapshot


def refuse_ads_change(root: Path, action: str = "change_ads") -> None:
    try:
        check_tool(action, via_send_gate=False)
    except ToolDenied:
        pass
    append_event(
        root,
        {
            "kind": "ads_change_refused",
            "action": action,
            "result": "refused",
            "reason": "Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch.",
        },
    )
    raise AdsChangeDenied(
        "Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái quảng cáo. Chủ tự làm việc này trên trang quảng cáo."
    )
