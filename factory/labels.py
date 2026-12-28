"""Vietnamese wording for the codes stored in files. Unknown codes are shown as they are."""

from __future__ import annotations

MODES = {"development": "development (thử nghiệm)", "production": "production (chính thức)"}

CONNECTIONS = {
    "connected": "đã kết nối",
    "not_connected": "chưa kết nối",
    "unconfirmed": "chưa xác nhận",
    "named_unconnected": "đã khai báo, chưa kết nối",
    "named_paste": "đã khai báo Page, chưa kết nối",
    "error": "không đọc được file cấu hình",
}

ITEM_STATUS = {
    "waiting_owner": "đang chờ bạn duyệt",
    "check_failed": "chưa qua bước kiểm tra",
    "approved": "đã duyệt",
    "rejected": "đã từ chối",
    "sent": "đã gửi giả lập",
}

CHANNELS = {
    "facebook_messenger": "Tin nhắn Messenger",
    "messenger": "Tin nhắn Messenger",
    "facebook_comment": "Bình luận Facebook",
    "facebook_post": "Bài đăng Facebook",
    "gmail": "Gmail",
}

KINDS = {
    "faq_hours": "hỏi giờ mở cửa",
    "faq_price": "hỏi giá",
    "faq_address": "hỏi địa chỉ",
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
    "supervised_development_send": "Đã gửi giả lập đủ số bản có duyệt",
    "every_auto_type_tried": "Đã thử mọi loại câu trả lời tự động",
    "gates_on_every_send": "Mọi lần gửi đều qua đủ các bước kiểm tra",
    "log_readable": "Nhật ký không có dòng nào bị hỏng",
    "kill_switch_tested": "Đã thử gửi khi kill switch đang bật và bị từ chối",
    "unapproved_send_refused": "Đã thử gửi khi chưa duyệt và bị từ chối",
    "knowledge_ready": "Có đủ thông tin trong knowledge/",
    "knowledge_is_yours": "Đã thay hết dữ liệu mẫu bằng thông tin thật",
    "templates_use_facts": "Câu trả lời mẫu có chỗ điền thông tin",
    "config_valid": "File cấu hình không có lỗi",
    "auto_types_chosen": "Đã chọn loại câu hỏi được trả lời tự động",
    "auto_reply_cap_set": "Đã đặt số câu trả lời tự động tối đa mỗi ngày",
    "token_cap_optional": "Giới hạn token/usage (không bắt buộc)",
}


def label(table: dict[str, str], code: object) -> str:
    return table.get(str(code), str(code or ""))
