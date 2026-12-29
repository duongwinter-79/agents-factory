"""Vietnamese wording for the codes stored in files. Unknown codes are shown as they are."""

from __future__ import annotations

MODES = {"development": "development (thử nghiệm)", "production": "production (chính thức)"}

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
    "token_cap_optional": "Giới hạn token/usage (không bắt buộc)",
}


def label(table: dict[str, str], code: object) -> str:
    return table.get(str(code), str(code or ""))
