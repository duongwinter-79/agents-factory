from __future__ import annotations

from pathlib import Path

from factory.ads import analyze_and_write, render_ads_commentary
from factory.init import ensure_local_skeleton
from factory.owner_files import ADS_DROP, resolve_drop_file

COLUMN_HELP = (
    "File CSV cần có các cột `Impressions`, `Clicks` và `Amount spent`. "
    "Nếu Ads Manager dùng tiếng Việt, đó là các cột `Lượt hiển thị`, `Lượt click` và `Số tiền đã chi tiêu`."
)


def render_ads_help(reason: str, *, filename: str | None = None, detail: str | None = None) -> str:
    lines = ["# Phân tích file quảng cáo", ""]
    if reason == "empty":
        lines += [
            "Trong thư mục `ads/` chưa có file CSV nào.",
            "",
            "Việc cần làm:",
            "1. Mở Ads Manager trong trình duyệt.",
            "2. Xuất bảng báo cáo ra file CSV.",
            "3. Lưu file CSV vào thư mục `ads/` của Trợ lý.",
            "4. Chạy lại lệnh phân tích.",
            "",
            "Thư mục `samples/ads/` chỉ chứa file ví dụ. Đừng lưu số liệu thật vào đó.",
        ]
    elif reason == "missing":
        lines += [
            f"Không tìm thấy file `{filename}`." if filename else "Không tìm thấy file bạn cần.",
            "",
            "Việc cần làm:",
            "1. Kiểm tra xem bạn đã gõ đúng tên file chưa.",
            "2. Kiểm tra xem file đã nằm trong thư mục `ads/` chưa.",
            "3. Chạy lại lệnh phân tích.",
        ]
    elif reason == "not_csv":
        lines += [
            f"File `{filename}` không phải là file CSV." if filename else "File này không phải là file CSV.",
            "",
            "Việc cần làm:",
            "1. Trong Ads Manager, xuất lại bảng báo cáo.",
            "2. Chọn định dạng CSV, không chọn Excel.",
            "3. Lưu file `.csv` vào thư mục `ads/`.",
            "4. Chạy lại lệnh phân tích.",
        ]
    elif reason == "bad_format":
        lines += [
            "Trợ lý chưa đọc được file CSV này.",
            "",
            COLUMN_HELP,
            "",
            "Việc cần làm:",
            "1. Mở Ads Manager.",
            "2. Xuất lại bảng, nhớ chọn các cột lượt hiển thị, lượt nhấp và số tiền đã chi.",
            "3. Chọn định dạng CSV.",
            "4. Lưu file mới vào thư mục `ads/`.",
            "5. Chạy lại lệnh phân tích.",
        ]
        if detail:
            lines += ["", f"Chi tiết: {detail}"]
    elif reason == "unreadable":
        lines += [
            "Không mở được file CSV.",
            "",
            "Việc cần làm:",
            "1. Xuất lại file CSV từ Ads Manager.",
            "2. Lưu file mới vào thư mục `ads/`.",
            "3. Chạy lại lệnh phân tích.",
        ]
    else:
        lines.append(reason)
    lines += [
        "",
        "Trợ lý chỉ đọc số liệu, không thay đổi ngân sách, giá thầu hay chiến dịch, và không cần token quảng cáo.",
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
        f"File đã đọc: `{source.name}`",
        f"Kết quả được lưu tại: `{rel}`",
        "Trợ lý chỉ dùng file CSV này, không cần token quảng cáo.",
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
        if "Không tìm thấy file" in detail:
            return 2, render_ads_help("missing", filename=path.name)
        return 2, render_ads_help("bad_format", detail=detail)

    snapshot["budget_changes"] = False
    return 0, render_ads_success(snapshot, path)
