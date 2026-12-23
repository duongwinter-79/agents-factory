from __future__ import annotations

from pathlib import Path

from factory.ads import analyze_and_write, render_ads_commentary
from factory.init import ensure_local_skeleton
from factory.owner_files import ADS_DROP, resolve_drop_file

COLUMN_HELP = (
    "File CSV cần có các cột số liệu như `Impressions`, `Clicks`, và `Amount spent`. "
    "Cột tiếng Việt tương ứng là `Lượt hiển thị`, `Lượt click`, và `Số tiền đã chi tiêu`."
)


def render_ads_help(reason: str, *, filename: str | None = None, detail: str | None = None) -> str:
    lines = ["# Phân tích file quảng cáo", ""]
    if reason == "empty":
        lines += [
            "Chưa thấy file CSV trong thư mục `ads/`.",
            "",
            "Việc cần làm:",
            "1. Mở Ads Manager trên trình duyệt. Trình duyệt mở vì Ads Manager nằm trên trang Meta.",
            "2. Xuất bảng báo cáo thành file CSV.",
            "3. Để file CSV vào thư mục `ads/` trong thư mục nhà máy.",
            "4. Chạy lại lệnh phân tích.",
            "",
            "Thư mục `samples/ads/` chỉ để xem mẫu. Không lưu số liệu thật vào đó.",
        ]
    elif reason == "missing":
        name = filename or "file bạn nêu"
        lines += [
            f"Không thấy file `{name}`.",
            "",
            "Việc cần làm:",
            "1. Kiểm tra tên file đã gõ đúng chưa.",
            "2. Để file CSV vào thư mục `ads/`.",
            "3. Chạy lại lệnh phân tích.",
        ]
    elif reason == "not_csv":
        name = filename or "file này"
        lines += [
            f"File `{name}` không phải file CSV.",
            "",
            "Việc cần làm:",
            "1. Trong Ads Manager, xuất lại bảng báo cáo.",
            "2. Chọn loại file CSV. Không chọn Excel.",
            "3. Để file `.csv` vào thư mục `ads/`.",
            "4. Chạy lại lệnh phân tích.",
        ]
    elif reason == "bad_format":
        lines += [
            "File CSV chưa đúng dạng nhà máy đọc.",
            "",
            COLUMN_HELP,
            "",
            "Việc cần làm:",
            "1. Mở Ads Manager.",
            "2. Xuất lại bảng có các cột hiển thị, click, và số tiền đã chi.",
            "3. Chọn loại file CSV.",
            "4. Để file mới vào thư mục `ads/`.",
            "5. Chạy lại lệnh phân tích.",
        ]
        if detail:
            lines += ["", f"Máy đọc được: {detail}"]
    elif reason == "unreadable":
        lines += [
            "Không đọc được file CSV.",
            "",
            "Việc cần làm:",
            "1. Xuất lại file CSV từ Ads Manager.",
            "2. Để file mới vào thư mục `ads/`.",
            "3. Chạy lại lệnh phân tích.",
        ]
    else:
        lines.append(reason)
    lines += [
        "",
        "Nhà máy không đổi ngân sách, giá thầu, hay chiến dịch.",
        "Không cần token quảng cáo.",
        "",
    ]
    return "\n".join(lines)


def render_ads_success(snapshot: dict, source: Path) -> str:
    report = render_ads_commentary(snapshot).rstrip()
    report_path = snapshot.get("report_path") or ""
    rel = "reports/ads/"
    if report_path:
        rel = "reports/ads/" + Path(report_path).name
    lines = [
        report,
        "",
        f"- Đã đọc file: `{source.name}`",
        f"- Mở kết quả tiếng Việt: `{rel}`",
        "- Nhà máy không đổi ngân sách, giá thầu, hay chiến dịch.",
        "- Không dùng token quảng cáo.",
        "",
    ]
    return "\n".join(lines)


def run_owner_ads(root: Path, filename: str | None = None) -> tuple[int, str]:
    ensure_local_skeleton(root)
    folder = root / ADS_DROP
    folder.mkdir(parents=True, exist_ok=True)

    path, reason = resolve_drop_file(root, ADS_DROP, ".csv", filename)
    if reason == "empty":
        return 2, render_ads_help("empty")
    if reason == "missing" or path is None:
        given = filename or ""
        suffix = Path(given).suffix.lower() if given else ""
        if given and suffix and suffix != ".csv":
            return 2, render_ads_help("not_csv", filename=Path(given).name)
        return 2, render_ads_help("missing", filename=given or None)

    if path.suffix.lower() != ".csv":
        return 2, render_ads_help("not_csv", filename=path.name)

    try:
        snapshot = analyze_and_write(root, path)
    except (OSError, UnicodeDecodeError):
        return 2, render_ads_help("unreadable")

    if snapshot.get("status") != "ok":
        detail = str(snapshot.get("reason") or "")
        if "Không thấy file" in detail:
            return 2, render_ads_help("missing", filename=path.name)
        return 2, render_ads_help("bad_format", detail=detail)

    snapshot["budget_changes"] = False
    return 0, render_ads_success(snapshot, path)
