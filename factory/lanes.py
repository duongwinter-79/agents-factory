from __future__ import annotations

from factory.state import FactoryState

HARD_KINDS = frozenset(
    {
        "legal",
        "medical",
        "payment",
        "refund",
        "complaint",
        "angry",
        "unclear",
        "phap_ly",
        "y_te",
        "thanh_toan",
        "hoan_tien",
        "khieu_nai",
    }
)
PUBLIC_POST_KINDS = frozenset({"facebook_post", "public_post", "post"})
REPLY_CHANNELS = frozenset(
    {"facebook_messenger", "messenger", "facebook_comment", "gmail"}
)

# Read and drafted, but the owner has not opened automatic replies there (plan, section 10).
OWNER_ONLY_CHANNELS = frozenset({"gmail"})


def hard_blocked(draft: dict) -> bool:
    kind = str(draft.get("kind") or "").lower()
    if kind in HARD_KINDS:
        return True
    if draft.get("angry") is True:
        return True
    if draft.get("unclear") is True:
        return True
    return False


def is_public_post(draft: dict) -> bool:
    kind = str(draft.get("kind") or "").lower()
    channel = str(draft.get("channel") or "").lower()
    return kind in PUBLIC_POST_KINDS or channel in PUBLIC_POST_KINDS


def same_thread_recipient(draft: dict) -> bool:
    if draft.get("new_conversation") is True:
        return False
    extra = draft.get("extra_recipients") or []
    if extra:
        return False
    recipient = str(draft.get("recipient") or "")
    inbound_from = str(draft.get("inbound_from") or "")
    if not recipient or not inbound_from:
        return False
    return recipient == inbound_from


CAP_REACHED = "đã chạm giới hạn token/usage do chủ đặt, hoặc không đọc được mức sử dụng (usage not read)"


def classify_lane(
    draft: dict,
    state: FactoryState,
    *,
    auto_sends_today: int,
    cap_blocked: bool,
    gates_ok: bool,
    not_routine: str | None,
) -> tuple[str, str]:
    """Return (lane, reason). Development has no auto lane.

    ``not_routine`` says why a person should read this message, or is None for a plain FAQ.
    """
    if state.mode != "production":
        return "owner", "đang ở development, mọi lần gửi đều cần chủ đồng ý"
    if state.kill_switch_on:
        return "owner", "kill switch đang bật"
    if state.config_error:
        return "owner", f"file cấu hình lỗi, đã ngừng trả lời tự động: {state.config_error}"
    if not gates_ok:
        return "owner", "chưa qua các bước kiểm tra độ chính xác"
    if is_public_post(draft) and state.lane_config.public_posts_require_owner:
        return "owner", "bài đăng công khai mặc định phải chờ chủ"
    if hard_blocked(draft):
        return "owner", "nội dung nhạy cảm, không được trả lời tự động"
    kind = str(draft.get("kind") or "")
    if kind not in state.lane_config.auto_types:
        return "owner", "chủ chưa bật trả lời tự động cho loại việc này"
    channel = str(draft.get("channel") or "")
    if channel in OWNER_ONLY_CHANNELS:
        return "owner", "kênh này chưa được trả lời tự động"
    if channel not in REPLY_CHANNELS:
        return "owner", "kênh này không phải kênh trả lời khách"
    if not same_thread_recipient(draft):
        return "owner", "không phải câu trả lời cho đúng cuộc trò chuyện hoặc đúng người nhận"
    if not_routine:
        return "owner", not_routine
    if auto_sends_today >= state.limits.auto_reply_daily_cap:
        return "owner", f"đã hết hạn mức {state.limits.auto_reply_daily_cap} câu trả lời tự động trong ngày"
    if cap_blocked:
        return "owner", CAP_REACHED
    return "auto", "câu hỏi thường gặp, trả lời theo mẫu đã duyệt, đúng cuộc trò chuyện, còn hạn mức"
