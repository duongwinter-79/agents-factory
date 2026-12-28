from __future__ import annotations

from pathlib import Path

from factory.gates import detect_injection
from factory.ledger import already_answered
from factory.messenger import message_tag
from factory.promote import seen_by_owner
from factory.received import was_received
from factory.replies import OWN_REPLY, current, match


def why_not_routine(root: Path, draft: dict) -> str | None:
    """None only when the message is the owner's question and nothing else, and the reply is the owner's, word for word."""
    if draft.get("kind") != OWN_REPLY:
        return "tin này không khớp với câu trả lời tự động nào chủ đã viết"
    inbound = str(draft.get("inbound_text") or "")
    if detect_injection(inbound):
        return "tin nhắn của khách có chứa mệnh lệnh dành cho Trợ lý"
    own = current(root, draft)
    if not own or match(root, inbound) != own:
        return "tin nhắn hoặc câu trả lời không khớp với câu trả lời tự động chủ đã viết"
    if not seen_by_owner(root, own.version):
        return "câu trả lời tự động này mới hoặc vừa được sửa, nên lần đầu cần chủ duyệt"
    if not was_received(root, draft):
        return "không tìm thấy tin nhắn gốc của khách trong cuộc trò chuyện này"
    if message_tag(root, draft):
        return "đã quá 24 giờ, và Meta chỉ cho người thật trả lời sau thời hạn này"
    if already_answered(root, draft):
        return "khách gửi lại một câu đã được trả lời"
    return None
