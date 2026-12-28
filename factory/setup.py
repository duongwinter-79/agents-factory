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
from factory.labels import CONNECTIONS, label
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
        "human_agent_approved": facebook.get("human_agent_approved") is True,
        "facebook_status": facebook.get("status") or "not_connected",
        "ads_status": ads.get("status") or "not_connected",
        "gmail_unconfirmed": not gmail.get("mailbox"),
    }


def render_setup_status(status: dict) -> str:
    lines = [
        "# Tình trạng cài đặt",
        "",
        "## Gmail công việc",
    ]
    if status.get("gmail_unconfirmed"):
        lines.append("- Chưa xác nhận hộp thư công việc. Bạn cần tự nhập đúng địa chỉ, Trợ lý không đoán thay.")
    else:
        lines.append(f"- Hộp thư đã khai báo: {status.get('gmail_mailbox')}")
        lines.append("- Để kết nối, bạn hãy chạy `.\\gmail-connect.cmd` hoặc `./gmail-connect` trong terminal. Kết nối này chỉ có quyền đọc. Đừng dán token vào khung chat.")
    lines += [
        "",
        "## Facebook",
        f"- Trạng thái: {label(CONNECTIONS, status.get('facebook_status'))}",
        f"- Page: {status.get('facebook_page') or 'chưa khai báo'}",
        "- Thời hạn trả lời trên Messenger: "
        + ("7 ngày với câu trả lời bạn tự duyệt, 24 giờ với câu trả lời tự động" if status.get("human_agent_approved") else "24 giờ"),
        "- Theo kế hoạch, Trợ lý sẽ kiểm tra tin mới từ Meta mỗi 15 phút khi máy đang bật. Phần này chưa được xây dựng.",
        "- Khi chưa kết nối, Trợ lý chưa nhận được tin nhắn và chưa soạn được câu trả lời cho khách.",
        "",
        "## Quảng cáo",
        f"- Trạng thái: {label(CONNECTIONS, status.get('ads_status'))}",
        "- Để phân tích, hãy lưu file CSV của Ads Manager vào `ads/` rồi gõ `/ads-csv`. Trợ lý không thay đổi ngân sách.",
        "",
        "## Sử dụng Trợ lý",
        f"- Để bổ sung thông tin, chạy `{setup_command()}` trong terminal hoặc gõ `/setup` trong Claude Code.",
        "- Dữ liệu của bạn chỉ nằm trên máy, không đưa lên git.",
        (
            f"- {render_missing_runtime()}"
            if not runtime_available()
            else "- Máy đã có Python."
        ),
        f"- Để kiểm tra máy, chạy `{doctor_command()}` hoặc gõ `/doctor`.",
        "- Mặc định, Trợ lý ở chế độ development (thử nghiệm) và kill switch đang bật.",
        "- Hiện tại, Trợ lý chỉ gửi giả lập và bạn phải duyệt từng bản.",
        "- Để xem báo cáo ngày, gõ `/daily-report`. Để xem các bản nháp đang chờ, gõ `/approval-queue`.",
        "",
    ]
    return "\n".join(lines)


def _write_connector(root: Path, name: str, data: dict, actor: str) -> None:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được ghi thông tin kết nối.")
    path = root / "connectors" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def confirm_gmail_mailbox(root: Path, mailbox: str, actor: str = "owner") -> dict:
    value = (mailbox or "").strip()
    if not value:
        raise ValueError("Chủ chưa cho biết hộp thư Gmail công việc.")
    if TOKENISH_RE.search(value):
        raise ValueError("Đừng nhập token vào đây. Chủ sẽ tự kết nối Gmail trên máy.")
    if not EMAIL_RE.match(value):
        raise ValueError("Địa chỉ Gmail phải có dạng tên@miền.")
    data = {
        "status": "named_unconnected",
        "mailbox": value,
        "note": "Chủ đã khai báo hộp thư công việc và sẽ tự kết nối. File này không lưu token.",
    }
    _write_connector(root, "gmail", data, actor)
    return data


def confirm_facebook_page(
    root: Path, page: str, actor: str = "owner", human_agent_approved: bool | None = None
) -> dict:
    """human_agent_approved: what the owner says Meta decided. None keeps the earlier answer for the same Page."""
    value = (page or "").strip()
    if not value:
        raise ValueError("Chủ chưa cho biết tên Page Facebook.")
    if TOKENISH_RE.search(value):
        raise ValueError("Đừng nhập token của Page vào đây. Chủ sẽ tự cấp quyền trên máy.")
    if human_agent_approved is None:
        known = load_connectors(root).get("facebook") or {}
        human_agent_approved = known.get("page") == value and known.get("human_agent_approved") is True
    data = {
        "status": "named_paste",
        "network": "facebook",
        "ingest": "paste_or_csv",
        "page": value,
        "human_agent_approved": human_agent_approved,
        "note": "Chủ đã khai báo Page, nhưng chưa kết nối. File này không lưu token.",
    }
    _write_connector(root, "facebook", data, actor)
    return data
