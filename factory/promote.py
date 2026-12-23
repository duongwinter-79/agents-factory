from __future__ import annotations

from pathlib import Path

from factory.audit import append_event, read_events
from factory.knowledge import list_knowledge_files
from factory.state import load_state, write_owner_state

REQUIRED_KNOWLEDGE = (
    "knowledge/hours.md",
    "knowledge/prices.md",
    "knowledge/policies.md",
    "knowledge/templates/faq-hours.md",
    "knowledge/templates/faq-price.md",
    "knowledge/templates/faq-address.md",
)


def _sent(events: list[dict]) -> list[dict]:
    return [
        event
        for event in events
        if event.get("kind") == "send" and event.get("result") == "sent_fake"
    ]


def _gates_ok(event: dict) -> bool:
    gates = event.get("gates") or {}
    return all(
        isinstance(gates.get(name), dict) and gates[name].get("passed")
        for name in ("A1", "A2", "A3", "A4", "A5", "A6", "A7")
    )


def check_promotion(root: Path) -> dict:
    state = load_state(root)
    events = read_events(root)
    sent = _sent(events)
    development_owner_sends = [
        event
        for event in sent
        if event.get("mode") == "development" and event.get("lane") == "owner"
    ]
    missing_approve = [
        event
        for event in sent
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve"
    ]
    missing_gates = [event for event in sent if not _gates_ok(event)]
    kill_refused = any(
        event.get("kind") == "send_refused" and event.get("reason") == "kill switch đang bật"
        for event in events
    )
    unapproved_refused = any(
        event.get("kind") == "send_refused" and "duyệt" in str(event.get("reason") or "")
        for event in events
    )
    knowledge_files = set(list_knowledge_files(root))
    missing_knowledge = [path for path in REQUIRED_KNOWLEDGE if path not in knowledge_files]
    checks = {
        "supervised_development_send": bool(development_owner_sends) and not missing_approve,
        "gates_on_every_send": bool(sent) and not missing_gates,
        "kill_switch_tested": kill_refused,
        "unapproved_send_refused": unapproved_refused,
        "knowledge_ready": not missing_knowledge,
        "auto_types_chosen": bool(state.lane_config.auto_types),
        "auto_reply_cap_set": state.limits.auto_reply_daily_cap == 30
        or state.limits.auto_reply_daily_cap > 0,
        "token_cap_optional": True,
    }
    ready = all(checks.values())
    reasons = [name for name, passed in checks.items() if not passed]
    return {
        "ready": ready,
        "checks": checks,
        "missing": reasons,
        "missing_knowledge": missing_knowledge,
        "mode": state.mode,
        "token_cap": state.limits.token_cap,
    }


def render_promotion_report(result: dict) -> str:
    lines = ["# Kiểm tra promote production", ""]
    lines.append("- Sẵn sàng: " + ("có" if result.get("ready") else "chưa"))
    for name, passed in (result.get("checks") or {}).items():
        lines.append(f"- {name}: {'đạt' if passed else 'chưa đạt'}")
    if result.get("missing_knowledge"):
        lines.append("- Thiếu knowledge: " + ", ".join(result["missing_knowledge"]))
    lines.append("- Cap token/usage không bắt buộc lúc promote.")
    lines.append("- Factory không tự promote.")
    lines.append("")
    return "\n".join(lines)


def owner_promote(root: Path, actor: str = "owner") -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy được promote.")
    result = check_promotion(root)
    if not result["ready"]:
        append_event(
            root,
            {
                "kind": "promote_refused",
                "result": "refused",
                "reason": "chưa đủ điều kiện promote",
                "missing": result["missing"],
            },
        )
        raise PermissionError("Chưa đủ điều kiện promote: " + ", ".join(result["missing"]))
    write_owner_state(root, "state/mode", "production\n", actor)
    append_event(root, {"kind": "mode_change", "mode": "production", "actor": actor})
    result["mode"] = "production"
    return result


def demote(root: Path, *, actor: str, reason: str) -> None:
    if actor not in {"owner", "sample_review", "gate_error"}:
        raise PermissionError("Không được tự hạ mode từ actor này.")
    write_owner_state(root, "state/mode", "development\n", "owner")
    append_event(
        root,
        {
            "kind": "mode_change",
            "mode": "development",
            "actor": actor,
            "reason": reason,
        },
    )


def review_sample_item(root: Path, item_id: str, *, wrong: bool, actor: str = "owner") -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy được duyệt mẫu.")
    append_event(
        root,
        {
            "kind": "sample_review",
            "id": item_id,
            "wrong": wrong,
            "actor": actor,
        },
    )
    if wrong:
        demote(root, actor="sample_review", reason="mẫu ngày có tin sai")
        return {"demoted": True, "mode": "development"}
    return {"demoted": False, "mode": load_state(root).mode}


def demote_if_gate_error(root: Path) -> bool:
    events = read_events(root)
    for event in events:
        if event.get("kind") != "send" or event.get("result") != "sent_fake":
            continue
        if not _gates_ok(event):
            demote(root, actor="gate_error", reason="phát hiện gửi thiếu cổng")
            return True
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve":
            demote(root, actor="gate_error", reason="phát hiện gửi thiếu approve")
            return True
    return False
