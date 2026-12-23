from __future__ import annotations

import csv
import json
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
    "clicks": ("clicks", "link clicks", "lượt click", "c licks (all)"),
    "spend": (
        "amount spent (vnd)",
        "amount spent",
        "spend",
        "số tiền đã chi tiêu",
        "amount spent (usd)",
    ),
    "results": ("results", "kết quả"),
}


class AdsChangeDenied(PermissionError):
    pass


def _norm(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def _map_headers(fieldnames: list[str] | None) -> dict[str, str]:
    mapped: dict[str, str] = {}
    if not fieldnames:
        return mapped
    lookup = {_norm(name): name for name in fieldnames}
    for key, aliases in HEADER_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                mapped[key] = lookup[alias]
                break
    return mapped


def _number(raw: str | None) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip().replace(",", "").replace(" ", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def read_csv_rows(path: Path) -> tuple[list[dict], dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = _map_headers(reader.fieldnames)
        rows = [dict(row) for row in reader]
    return rows, headers


def analyze_csv(path: Path) -> dict:
    if not path.is_file():
        return {
            "status": "not read",
            "source": str(path),
            "reason": "Không thấy file CSV.",
        }
    rows, headers = read_csv_rows(path)
    required = ("impressions", "clicks", "spend")
    missing = [key for key in required if key not in headers]
    if missing:
        return {
            "status": "not read",
            "source": str(path),
            "reason": "CSV thiếu cột: " + ", ".join(missing),
        }

    impressions = 0.0
    clicks = 0.0
    spend = 0.0
    results = 0.0
    results_seen = "results" in headers
    days: list[str] = []
    campaigns: set[str] = set()
    skipped = 0
    for row in rows:
        imp = _number(row.get(headers["impressions"]))
        clk = _number(row.get(headers["clicks"]))
        spd = _number(row.get(headers["spend"]))
        if imp is None or clk is None or spd is None:
            skipped += 1
            continue
        impressions += imp
        clicks += clk
        spend += spd
        if results_seen:
            res = _number(row.get(headers["results"]))
            if res is not None:
                results += res
        if "day" in headers and row.get(headers["day"]):
            days.append(str(row.get(headers["day"])).strip())
        if "campaign" in headers and row.get(headers["campaign"]):
            campaigns.add(str(row.get(headers["campaign"])).strip())

    ctr = (clicks / impressions) if impressions else None
    cpc = (spend / clicks) if clicks else None
    date_from = min(days) if days else None
    date_to = max(days) if days else None
    spend_header = headers["spend"]
    currency = "VND" if "vnd" in spend_header.lower() else "as_in_csv"

    return {
        "status": "ok",
        "source": str(path).replace("\\", "/"),
        "platform": "meta",
        "ingest": "csv",
        "date_from": date_from,
        "date_to": date_to,
        "campaigns": sorted(campaigns),
        "rows_used": len(rows) - skipped,
        "rows_skipped": skipped,
        "impressions": impressions,
        "clicks": clicks,
        "spend": spend,
        "currency": currency,
        "results": results if results_seen else None,
        "ctr": ctr,
        "cpc": cpc,
        "budget_changes": False,
    }


def render_ads_commentary(snapshot: dict) -> str:
    if snapshot.get("status") != "ok":
        return (
            "# Phân tích ads\n\n"
            f"- Nguồn: {snapshot.get('source', 'not read')}\n"
            "- Kết quả: not read\n"
            f"- Lý do: {snapshot.get('reason', 'không đọc được')}\n"
            "- Không đổi ngân sách, bid, hay trạng thái chiến dịch.\n"
        )
    ctr = snapshot.get("ctr")
    cpc = snapshot.get("cpc")
    ctr_text = "không tính được" if ctr is None else f"{ctr * 100:.2f}%"
    cpc_text = "không tính được" if cpc is None else f"{cpc:.2f}"
    results = snapshot.get("results")
    results_text = "not read" if results is None else str(int(results) if results == int(results) else results)
    date_from = snapshot.get("date_from") or "not read"
    date_to = snapshot.get("date_to") or "not read"
    lines = [
        "# Phân tích ads",
        "",
        f"- Nguồn: `{snapshot.get('source')}`",
        f"- Khoảng ngày: {date_from} → {date_to}",
        f"- Nền tảng: Meta (CSV Ads Manager, chưa nối Insights)",
        f"- Spend: {snapshot.get('spend')} {snapshot.get('currency')}",
        f"- Impressions: {int(snapshot['impressions']) if snapshot['impressions'] == int(snapshot['impressions']) else snapshot['impressions']}",
        f"- Clicks: {int(snapshot['clicks']) if snapshot['clicks'] == int(snapshot['clicks']) else snapshot['clicks']}",
        f"- CTR: {ctr_text}",
        f"- CPC: {cpc_text} {snapshot.get('currency')}",
        f"- Kết quả: {results_text}",
        "",
        "Nhận xét: các số trên lấy từ CSV, không bịa. "
        "Số liệu ads có thể estimated và còn đổi sau khi chiến dịch kết thúc.",
        "Không đổi ngân sách, bid, hay trạng thái chiến dịch — kể cả khi chủ approve. "
        "Chủ tự sửa trên nền tảng ads.",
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
    write_snapshot(root, snapshot)
    folder = root / ADS_REPORT_DIR
    folder.mkdir(parents=True, exist_ok=True)
    report_path = folder / f"{today_iso()}.md"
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
            "reason": "Không đổi ngân sách, bid, hay trạng thái chiến dịch.",
        },
    )
    raise AdsChangeDenied(
        "Không đổi ngân sách, bid, hay trạng thái ads. Chủ tự làm trên nền tảng."
    )
