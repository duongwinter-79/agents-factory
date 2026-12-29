"""Vietnamese wording for the codes stored in files. Unknown codes are shown as they are."""

from __future__ import annotations

import re
import sys

VIETNAMESE = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
SENDING_STOPPED = "công tắc dừng gửi đang bật"
OLD_SENDING_STOPPED = "kill switch đang bật"  # in logs written before 29/12/2026

MODES = {"development": "thử nghiệm", "production": "chính thức"}

CONNECTIONS = {
    "connected": "đã kết nối",
    "not_connected": "chưa kết nối",
    "named_paste": "đã khai báo Page, chưa kết nối",
    "error": "không đọc được file cấu hình",
}

ITEM_STATUS = {
    "waiting_owner": "đang chờ bạn",
    "check_failed": "chưa qua bước kiểm tra",
    "approved": "đã duyệt",
    "rejected": "đã từ chối",
    "sent": "đã gửi",
    "superseded": "khách đã nhắn thêm",
    "answered": "đã trả lời trên Page",
    "uncertain": "chưa rõ đã gửi được chưa",
}

CHANNELS = {
    "facebook_messenger": "Tin nhắn Messenger",
    "messenger": "Tin nhắn Messenger",
    "facebook_comment": "Bình luận Facebook",
    "facebook_post": "Bài đăng Facebook",
}

KINDS = {
    "faq_hours": "hỏi giờ mở cửa",
    "faq_price": "hỏi giá",
    "faq_address": "hỏi địa chỉ",
    "own_reply": "câu hỏi bạn đã viết sẵn câu trả lời",
    "complaint": "khiếu nại",
    "angry": "khách đang giận",
    "medical": "sức khỏe",
    "legal": "pháp lý",
    "payment": "thanh toán",
    "refund": "hoàn tiền, đổi trả",
    "lead": "muốn mua hoặc đặt lịch",
    "spam": "nghi là spam",
    "needs_owner": "chưa rõ ý",
    "facebook_post": "bài đăng Facebook",
    "public_post": "bài đăng công khai",
    "post": "bài đăng",
}

PROMOTION_CHECKS = {
    "supervised_development_send": "Đã gửi đủ số câu trả lời có bạn duyệt",
    "gates_on_every_send": "Mọi lần gửi đều qua đủ các bước kiểm tra",
    "log_readable": "Nhật ký không có dòng nào bị hỏng",
    "kill_switch_tested": "Lúc bạn chặn gửi, câu trả lời viết sẵn đã được giữ lại đúng cách",
    "unapproved_send_refused": "Lúc bạn chưa duyệt, câu trả lời viết sẵn đã được giữ lại đúng cách",
    "knowledge_is_yours": "Đã thay hết dữ liệu mẫu bằng thông tin thật",
    "config_valid": "File cấu hình không có lỗi",
    "own_reply_ready": "Có câu trả lời tự động bạn đã viết và đang bật",
    "auto_reply_cap_set": "Đã đặt số câu trả lời tự động tối đa mỗi ngày",
    "token_cap_optional": "Giới hạn mức sử dụng (không bắt buộc)",
}


def keep_detail(text: str) -> None:
    """For whoever looks into a problem: logs/dashboard.log, or Claude when it runs a command. Never the owner's terminal."""
    if sys.stderr and not sys.stderr.isatty():
        print(text, file=sys.stderr, flush=True)


def said(problem: object, otherwise: str = "Trợ lý gặp lỗi khi làm việc này. Hãy thử lại.") -> str:
    """Words for the owner. English from the system or from Claude Code is kept aside for whoever looks into it."""
    text = str(problem)
    if VIETNAMESE.search(text):
        return text
    keep_detail(f"{type(problem).__name__}: {text}")
    if isinstance(problem, FileNotFoundError):
        return "Không tìm thấy một file mà Trợ lý cần."
    if isinstance(problem, PermissionError):
        return "Máy không cho đọc hoặc ghi file. Có thể file đang mở trong chương trình khác."
    if isinstance(problem, OSError):
        return "Đĩa đã đầy. Hãy dọn bớt rồi thử lại." if problem.errno == 28 else f"Máy không cho làm thao tác này (mã {problem.errno})."
    if isinstance(problem, (UnicodeError, ValueError)):
        return "Trợ lý không đọc được dữ liệu của mục này."
    return otherwise


def label(table: dict[str, str], code: object) -> str:
    return table.get(str(code), str(code or ""))
