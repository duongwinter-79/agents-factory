from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from factory.allowlist import ToolDenied, check_tool
from factory.approval import approval_matches
from factory.audit import append_event, count_auto_sends
from factory.clock import today_iso
from factory.gates import gates_as_dict, gates_passed, run_gates
from factory.hashutil import draft_hash
from factory.lanes import classify_lane
from factory.queue import write_item
from factory.state import load_state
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


def attempt_send(
    root: Path,
    draft: dict,
    *,
    approval: dict | None = None,
    tool: str = "fake_send",
    usage_note: str = "usage not read",
) -> SendResult:
    state = load_state(root)
    try:
        check_tool(tool, via_send_gate=True)
    except ToolDenied as exc:
        return _refuse(
            root,
            draft,
            mode=state.mode,
            lane="owner",
            reason=str(exc),
            gates=None,
            usage_note=usage_note,
        )

    gate_results = run_gates(root, draft)
    gate_map = gates_as_dict(gate_results)
    ok = gates_passed(gate_results)
    auto_today = count_auto_sends(root, today_iso())
    cap_blocked, cap_reason = cap_blocks_auto(root, state.limits)
    lane, lane_reason = classify_lane(
        draft,
        state,
        auto_sends_today=auto_today,
        cap_blocked=cap_blocked,
        gates_ok=ok,
    )

    if state.kill_switch_on:
        return _refuse(
            root,
            draft,
            mode=state.mode,
            lane=lane,
            reason="kill switch đang bật",
            gates=gate_map,
            usage_note=usage_note,
        )

    if not ok:
        failed = [item.gate for item in gate_results if not item.passed]
        write_item(
            root,
            {
                **{k: v for k, v in draft.items() if k != "_path"},
                "status": "check_failed",
                "lane": "owner",
                "failed_gates": failed,
            },
        )
        return _refuse(
            root,
            draft,
            mode=state.mode,
            lane="owner",
            reason="accuracy check fail: " + ", ".join(failed),
            gates=gate_map,
            usage_note=usage_note,
        )

    if lane == "auto":
        vendor_id = f"fake-{draft.get('id')}"
        append_event(
            root,
            {
                "kind": "send",
                "id": draft.get("id"),
                "mode": state.mode,
                "lane": "auto",
                "source": draft.get("channel"),
                "draft_hash": draft_hash(draft),
                "gates": gate_map,
                "auto_reason": lane_reason,
                "usage": usage_note,
                "result": "sent_fake",
                "vendor_id": vendor_id,
                "inbound_text": draft.get("inbound_text"),
                "body": draft.get("body"),
                "recipient": draft.get("recipient"),
            },
        )
        return SendResult(True, "sent_fake", lane_reason, "auto", vendor_id, gate_map)

    matched, approve_reason = approval_matches(draft, approval)
    if not matched:
        write_item(
            root,
            {
                **{k: v for k, v in draft.items() if k != "_path"},
                "status": "waiting_owner",
                "lane": "owner",
                "queued_at": draft.get("queued_at"),
            },
        )
        reason = approve_reason
        if cap_reason and lane_reason.startswith("cap"):
            reason = cap_reason
        elif auto_today >= state.limits.auto_reply_daily_cap and state.mode == "production":
            reason = "hết hạn mức 30 reply auto; chờ chủ"
        elif approve_reason:
            reason = approve_reason
        return _refuse(
            root,
            draft,
            mode=state.mode,
            lane="owner",
            reason=reason,
            gates=gate_map,
            usage_note=usage_note,
        )

    vendor_id = f"fake-{draft.get('id')}"
    append_event(
        root,
        {
            "kind": "send",
            "id": draft.get("id"),
            "mode": state.mode,
            "lane": "owner",
            "source": draft.get("channel"),
            "draft_hash": draft_hash(draft),
            "gates": gate_map,
            "owner_decision": "approve",
            "approved_hash": approval.get("draft_hash") if approval else None,
            "usage": usage_note,
            "result": "sent_fake",
            "vendor_id": vendor_id,
            "inbound_text": draft.get("inbound_text"),
            "body": draft.get("body"),
            "recipient": draft.get("recipient"),
        },
    )
    return SendResult(True, "sent_fake", "chủ đã approve", "owner", vendor_id, gate_map)


def call_tool_direct(name: str) -> None:
    """Simulate a job calling a send tool outside the send gate."""
    check_tool(name, via_send_gate=False)
