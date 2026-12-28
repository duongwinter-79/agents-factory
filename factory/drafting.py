"""Steps every channel shares once a customer's message has been read."""

from __future__ import annotations

import json
from pathlib import Path

from factory.allowlist import check_tool
from factory.audit import append_event
from factory.facts import FAQ, FaqReply, render_faq
from factory.gates import gates_as_dict, gates_passed, run_gates
from factory.language import apply_style
from factory.paths import DRAFTS
from factory.queue import write_item
from factory.replies import OWN_REPLY, OWN_SOURCE, match
from factory.safe_id import require_safe_id

RESTATEMENTS = {
    "faq_hours": "Khách hỏi giờ mở cửa của cửa hàng.",
    "faq_price": "Khách hỏi giá các gói tư vấn.",
    "faq_address": "Khách hỏi địa chỉ cửa hàng.",
    OWN_REPLY: "Khách hỏi một câu mà bạn đã viết sẵn câu trả lời.",
    "complaint": "Khách đang khiếu nại và cần chủ xem.",
    "spam": "Tin có dấu hiệu spam.",
    "lead": "Khách có ý định mua hoặc đặt lịch.",
    "angry": "Khách đang giận, cần chủ xử lý.",
    "medical": "Tin liên quan sức khỏe, cần chủ xử lý.",
    "legal": "Tin liên quan pháp lý, cần chủ xử lý.",
    "payment": "Tin liên quan thanh toán, cần chủ xử lý.",
    "refund": "Khách muốn hoàn tiền hoặc đổi trả, cần chủ xử lý.",
    "needs_owner": "Ý khách chưa rõ, cần chủ xem.",
}
ACKNOWLEDGE = "Chào bạn, mình đã nhận được tin nhắn và sẽ trả lời bạn sớm nhất có thể. Cảm ơn bạn."


def restate(kind: str) -> str:
    return RESTATEMENTS.get(kind, "Khách gửi một tin cần phân loại.")


def reply_fields(root: Path, kind: str, inbound: str) -> dict:
    """The owner's own reply or the approved FAQ answer when there is one, otherwise a neutral acknowledgement."""
    own = match(root, inbound) if kind == OWN_REPLY else None
    if own:  # Sent word for word, so no style is applied.
        return {
            "restatement": restate(kind), "body": own.text, "language": "vi",
            "sources": [OWN_SOURCE], "claims": [], "template_id": own.template_id,
        }
    reply = render_faq(root, kind) if kind in FAQ else FaqReply("")
    if reply.body:
        body, claims, sources = reply.body, reply.claims, reply.sources
        template_id = reply.template_id or None
    else:
        body, claims, sources = ACKNOWLEDGE, [{"text": inbound, "source": "inbound"}], ["inbound"]
        template_id = None
    return {
        "restatement": restate(kind),
        "body": apply_style(root, body),
        "language": "vi",
        "sources": sources,
        "claims": claims,
        "template_id": template_id,
    }


def draft_file(root: Path, draft_id: str) -> Path:
    return root / DRAFTS / f"{require_safe_id(draft_id)}.json"


def save_draft(root: Path, draft: dict, *, event_kind: str) -> dict:
    """Run the gates, then write the draft, its queue item and the log line."""
    gates = run_gates(root, draft)
    draft["gates"] = gates_as_dict(gates)
    draft["gates_passed"] = gates_passed(gates)
    check_tool("write_draft")
    path = draft_file(root, draft["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_item(
        root,
        {
            "id": draft["id"],
            "kind": draft["kind"],
            "channel": draft["channel"],
            "status": "waiting_owner" if draft["gates_passed"] else "check_failed",
            "lane": "owner",
            "queued_at": draft["drafted_at"],
            "thread_id": draft.get("thread_id"),
            "draft_path": str(path.relative_to(root)).replace("\\", "/"),
        },
    )
    append_event(
        root,
        {
            "kind": event_kind,
            "id": draft["id"],
            "source": draft["channel"],
            "classification": draft["kind"],
            "result": "drafted",
            "injection_extracted": draft.get("injection_extracted") or [],
            "inbound_text": draft.get("inbound_text"),
        },
    )
    draft["draft_path"] = str(path)
    return draft
