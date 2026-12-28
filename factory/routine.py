from __future__ import annotations

from pathlib import Path

from factory.classify import classify, is_plain_question
from factory.facts import FAQ, fact_lines, render_faq
from factory.gates import detect_injection
from factory.ledger import already_answered
from factory.messenger import message_tag
from factory.received import was_received


def why_not_routine(root: Path, draft: dict) -> str | None:
    """None only when the message is a plain FAQ and the reply is exactly the approved wording plus facts."""
    kind = str(draft.get("kind") or "")
    if kind not in FAQ:
        return "loại việc này không có câu trả lời mẫu"
    inbound = str(draft.get("inbound_text") or "")
    if detect_injection(inbound):
        return "tin nhắn của khách có chứa mệnh lệnh dành cho Trợ lý"
    if classify(inbound) != kind:
        return "khách không chỉ hỏi đúng một câu hỏi thường gặp này"
    if not is_plain_question(kind, inbound, " ".join(fact_lines(root, FAQ[kind][1]))):
        return "tin nhắn của khách có nội dung khác ngoài câu hỏi thường gặp"
    expected = render_faq(root, kind)
    if expected.problem:
        return expected.problem
    if draft.get("template_id") != expected.template_id or draft.get("body") != expected.body:
        return "câu trả lời không khớp với mẫu và thông tin hiện tại"
    if not was_received(root, draft):
        return "không tìm thấy tin nhắn gốc của khách trong cuộc trò chuyện này"
    if message_tag(root, draft):
        return "đã quá 24 giờ, và Meta chỉ cho người thật trả lời sau thời hạn này"
    if already_answered(root, draft):
        return "khách gửi lại một câu đã được trả lời"
    return None
