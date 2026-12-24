from __future__ import annotations

import json
import re
from pathlib import Path

from factory.connectors import load_connectors
from factory.install import (
    doctor_command,
    render_missing_runtime,
    runtime_available,
    setup_command,
)
from factory.state import write_owner_state

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TOKENISH_RE = re.compile(r"(token|secret|password|bearer|api[_-]?key)", re.I)


def setup_status(root: Path) -> dict:
    connectors = load_connectors(root)
    gmail = connectors.get("gmail") or {}
    facebook = connectors.get("facebook") or {}
    ads = connectors.get("ads") or {}
    return {
        "gmail_mailbox": gmail.get("mailbox"),
        "gmail_status": gmail.get("status") or "unconfirmed",
        "facebook_page": facebook.get("page"),
        "facebook_status": facebook.get("status") or "not_connected",
        "ads_status": ads.get("status") or "not_connected",
        "gmail_unconfirmed": not gmail.get("mailbox"),
    }


def render_setup_status(status: dict) -> str:
    lines = [
        "# Setup trợ lý agent",
        "",
        "## Gmail việc",
    ]
    if status.get("gmail_unconfirmed"):
        lines.append("- Chưa xác nhận hộp việc. Hỏi chủ nêu đúng địa chỉ. Không bịa.")
    else:
        lines.append(f"- Hộp chủ đã nêu: {status.get('gmail_mailbox')}")
        lines.append("- Chủ nối trong terminal: `gmail-connect.cmd` hoặc `./gmail-connect`. Chỉ quyền đọc. Không dán token vào chat.")
    lines += [
        "",
        "## Facebook",
        f"- Trạng thái: {status.get('facebook_status')}",
        f"- Page: {status.get('facebook_page') or 'chưa nêu'}",
        "- Mục tiêu: đọc tin Page bằng cách hỏi Meta mỗi 15 phút khi máy bật. Bước này chưa làm.",
        "- Chưa nối thì chưa nhận tin khách và chưa soạn trả lời khách.",
        "",
        "## Ads",
        f"- Trạng thái: {status.get('ads_status')}",
        "- Để CSV Ads Manager vào `ads/`, rồi chạy lệnh phân tích. Không đổi ngân sách.",
        "",
        "## Chạy agent",
        f"- Chủ chạy `{setup_command()}` trong terminal. Câu hỏi init hỏi bằng tiếng Việt.",
        "- Skill `/setup` gọi cùng lệnh đó.",
        "- File theo chủ máy nằm local, không đưa lên git.",
        (
            f"- Nếu máy thiếu bộ chạy nội bộ: {render_missing_runtime()}"
            if not runtime_available()
            else "- Bộ chạy nội bộ đã sẵn."
        ),
        f"- Kiểm tra máy: `{doctor_command()}` hoặc `/doctor`.",
        "- Mode mặc định: development. Kill switch mặc định bật.",
        "- Gửi hiện chỉ là gửi giả, cần chủ approve.",
        "- Báo cáo ngày: `/daily-report`. Hàng chờ: `/approval-queue`.",
        "",
    ]
    return "\n".join(lines)


def _write_connector(root: Path, name: str, data: dict, actor: str) -> None:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy được ghi cấu hình connector.")
    path = root / "connectors" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def confirm_gmail_mailbox(root: Path, mailbox: str, actor: str = "owner") -> dict:
    value = (mailbox or "").strip()
    if not value:
        raise ValueError("Chủ chưa nêu hộp Gmail việc.")
    if TOKENISH_RE.search(value):
        raise ValueError("Không nhận token. Chủ tự kết nối Gmail MCP trên máy.")
    if not EMAIL_RE.match(value):
        raise ValueError("Hộp Gmail phải là địa chỉ chủ nêu, dạng tên@miền.")
    data = {
        "status": "named_unconnected",
        "mailbox": value,
        "note": "Chủ đã nêu hộp việc. MCP do chủ tự kết nối. Không lưu token.",
    }
    _write_connector(root, "gmail", data, actor)
    return data


def confirm_facebook_page(root: Path, page: str, actor: str = "owner") -> dict:
    value = (page or "").strip()
    if not value:
        raise ValueError("Chủ chưa nêu tên Page Facebook.")
    if TOKENISH_RE.search(value):
        raise ValueError("Không nhận token Page. Chủ tự cấp quyền trên máy.")
    data = {
        "status": "named_paste",
        "network": "facebook",
        "ingest": "paste_or_csv",
        "page": value,
        "note": "Chủ đã nêu Page. Chưa nối live. Không lưu token.",
    }
    _write_connector(root, "facebook", data, actor)
    return data
