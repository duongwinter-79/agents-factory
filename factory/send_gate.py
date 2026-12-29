from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from factory import page as pages
from factory import page_send
from factory.allowlist import ToolDenied, check_tool
from factory.approval import approval_matches, load_approval, retire_approval, was_rejected
from factory.audit import PRACTICE, SENT, append_event, count_auto_sends
from factory.clock import isoformat, today_iso
from factory.gates import gates_as_dict, gates_passed, run_gates
from factory.hashutil import draft_hash
from factory.labels import SENDING_STOPPED, said
from factory.lanes import CAP_REACHED, classify_lane
from factory.ledger import already_sent, claim_draft, claim_inbound, count_auto_slots, release, take_auto_slot
from factory.messenger import message_tag
from factory.meta import MetaError
from factory.page import Page
from factory.promote import demote_if_gate_error
from factory.queue import write_item
from factory.replies import current
from factory.routine import why_not_routine
from factory.safe_id import require_safe_id
from factory.state import FactoryState, load_state
from factory.usage import cap_blocks_auto


@dataclass
class SendResult:
    allowed: bool
    result: str
    reason: str
    lane: str
    vendor_id: str | None = None
    gates: dict | None = None


def _refuse(
    root: Path,
    draft: dict,
    *,
    mode: str,
    lane: str,
    reason: str,
    gates: dict | None,
    usage_note: str,
) -> SendResult:
    append_event(
        root,
        {
            "kind": "send_refused",
            "id": draft.get("id"),
            "mode": mode,
            "lane": lane,
            "source": draft.get("channel"),
            "draft_hash": draft_hash(draft),
            "gates": gates,
            "usage": usage_note,
            "result": "refused",
            "reason": reason,
            "inbound_text": draft.get("inbound_text"),
            "body": draft.get("body"),
            "recipient": draft.get("recipient"),
        },
    )
    return SendResult(False, "refused", reason, lane, gates=gates)


def _send(
    root: Path,
    draft: dict,
    *,
    state: FactoryState,
    lane: str,
    reason: str,
    gates: dict,
    usage_note: str,
    decision: dict,
    live: Page | None,
) -> SendResult:
    """Send once and record it. The caller has already claimed the draft, so this runs once per draft."""
    tag = message_tag(root, draft)
    vendor_id = f"fake-{draft.get('id')}"
    if live:
        try:
            vendor_id = page_send.publish(live, draft, tag)
        except MetaError as exc:
            return _not_sent(root, draft, exc, state=state, lane=lane, gates=gates)
    own = current(root, draft)
    append_event(
        root,
        {
            "kind": "send",
            "id": draft.get("id"),
            "draft_kind": draft.get("kind"),
            "mode": state.mode,
            "lane": lane,
            "source": draft.get("channel"),
            "draft_hash": draft_hash(draft),
            "template_version": own.version if own else None,
            "message_tag": tag,
            "gates": gates,
            **decision,
            "usage": usage_note,
            "result": SENT if live else PRACTICE,
            "vendor_id": vendor_id,
            "inbound_text": draft.get("inbound_text"),
            "body": draft.get("body"),
            "recipient": draft.get("recipient"),
        },
    )
    write_item(root, {**draft, "status": "sent", "lane": lane})
    return SendResult(True, SENT if live else PRACTICE, reason, lane, vendor_id, gates)


def _not_sent(root: Path, draft: dict, error: MetaError, *, state: FactoryState, lane: str, gates: dict) -> SendResult:
    """Free the draft only when Facebook certainly did nothing. Otherwise a second try could reach the customer twice."""
    if error.refused:
        release(root, draft, draft_hash(draft))
    reason = str(error) if error.refused else f"{error} Hãy mở Page xem nội dung đã đến chưa. Trợ lý không tự gửi lại."
    append_event(root, {"kind": "send_failed", "id": draft.get("id"), "mode": state.mode, "lane": lane, "source": draft.get("channel"),
                        "draft_hash": draft_hash(draft), "result": "refused" if error.refused else "unknown", "reason": reason, "recipient": draft.get("recipient")})
    write_item(root, {**draft, "status": "waiting_owner" if error.refused else "uncertain", "lane": "owner",
                      "queued_at": draft.get("queued_at") or draft.get("drafted_at") or isoformat(), "send_problem": reason})
    return SendResult(False, "failed", reason, lane, gates=gates)


def attempt_send(
    root: Path,
    draft: dict,
    *,
    tool: str = "fake_send",
    usage_note: str = "usage not read",
) -> SendResult:
    state = load_state(root)
    if state.mode == "production" and demote_if_gate_error(root):
        state = load_state(root)
    digest = draft_hash(draft)

    def refuse(reason: str, lane: str = "owner", gates: dict | None = None) -> SendResult:
        return _refuse(
            root, draft, mode=state.mode, lane=lane, reason=reason, gates=gates, usage_note=usage_note
        )

    try:
        check_tool(tool, via_send_gate=True)
        item_id = require_safe_id(draft.get("id"))
    except (ToolDenied, ValueError) as exc:
        return refuse(str(exc))
    if already_sent(root, digest):
        return refuse("bản này đã được gửi, nên không gửi lại")
    rejected, rejected_before = was_rejected(root, item_id, digest)
    if rejected:
        return refuse("chủ đã từ chối bản này")

    gate_results = run_gates(root, draft)
    gate_map = gates_as_dict(gate_results)
    ok = gates_passed(gate_results)
    today = today_iso()
    cap_blocked, cap_reason = cap_blocks_auto(root, state.limits)
    lane, lane_reason = classify_lane(
        draft,
        state,
        auto_sends_today=max(count_auto_sends(root, today), count_auto_slots(root, today)),
        cap_blocked=cap_blocked,
        gates_ok=ok,
        not_routine="chủ đã từ chối một bản trước đó của tin này, hoặc file ghi quyết định bị lỗi" if rejected_before else why_not_routine(root, draft),
    )
    if state.kill_switch_on:
        return refuse(SENDING_STOPPED, lane, gate_map)

    def queue(status: str, **extra: object) -> None:
        write_item(
            root,
            {
                **draft,
                "status": status,
                "lane": "owner",
                "queued_at": draft.get("queued_at") or draft.get("drafted_at") or isoformat(),
                **extra,
            },
        )

    if not ok:
        failed = [item.gate for item in gate_results if not item.passed]
        queue("check_failed", failed_gates=failed)
        return refuse("chưa qua các bước kiểm tra: " + ", ".join(failed), gates=gate_map)

    # Look at the real conversation again before anything goes out.
    live = None
    if lane == "auto" or approval_matches(draft, load_approval(root, item_id))[0]:
        try:
            live = pages.for_draft(root, draft)
            problem = page_send.why_not_now(live, draft) if live else None
        except ValueError as exc:
            problem = said(exc)
        if problem:
            queue("waiting_owner", send_problem=problem)
            return refuse(problem, gates=gate_map)

    # The checks above take time. The owner may have pulled the switch, or left production, meanwhile.
    latest = load_state(root)
    if latest.kill_switch_on:
        return refuse(SENDING_STOPPED, lane, gate_map)
    if lane == "auto" and latest.mode != "production":
        lane, lane_reason = "owner", "chế độ vừa được chuyển về thử nghiệm"

    if lane == "auto":
        if not take_auto_slot(root, draft, today, state.limits.auto_reply_daily_cap):
            lane, lane_reason = "owner", "đã hết hạn mức câu trả lời tự động trong ngày"
        elif not claim_inbound(root, draft) or not claim_draft(root, draft, digest):
            return refuse("tin nhắn này đã được trả lời, nên không gửi lại", gates=gate_map)
        else:
            return _send(
                root, draft, state=state, lane="auto", reason=lane_reason, gates=gate_map,
                usage_note=usage_note, decision={"auto_reason": lane_reason}, live=live,
            )

    matched, approve_reason = approval_matches(draft, load_approval(root, item_id))
    if not matched:
        if already_sent(root, digest):  # another job sent it while this one was checking
            return refuse("bản này đã được gửi, nên không gửi lại", gates=gate_map)
        queue("waiting_owner")
        why = cap_reason if cap_blocked and lane_reason == CAP_REACHED else lane_reason
        return refuse(f"{approve_reason} ({why})", gates=gate_map)
    if draft.get("page_id") and not live:  # approved only a moment ago, after the look above
        return refuse("bản này vừa được duyệt trong lúc kiểm tra, hãy gửi lại", gates=gate_map)
    if not claim_draft(root, draft, digest):
        return refuse("bản này đã được gửi, nên không gửi lại", gates=gate_map)
    claim_inbound(root, draft)
    result = _send(
        root, draft, state=state, lane="owner", reason="chủ đã duyệt", gates=gate_map,
        usage_note=usage_note, decision={"owner_decision": "approve", "approved_hash": digest}, live=live,
    )
    retire_approval(root, item_id, digest)
    return result


def call_tool_direct(name: str) -> None:
    """Simulate a job calling a send tool outside the send gate."""
    check_tool(name, via_send_gate=False)
