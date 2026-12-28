from __future__ import annotations

from pathlib import Path

from factory.audit import append_event, damaged_lines, read_events
from factory.facts import FACT_FILES, FAQ, current_template_version, render_faq, template_file
from factory.knowledge import list_knowledge_files, still_sample
from factory.labels import PROMOTION_CHECKS, label
from factory.replies import OWN_REPLY
from factory.replies import load as load_replies
from factory.state import load_state, write_owner_state

# Different replies the owner has approved and seen sent before anything may send by itself.
MIN_SUPERVISED_SENDS = 5

REQUIRED_KNOWLEDGE = (
    "knowledge/hours.md",
    "knowledge/prices.md",
    "knowledge/address.md",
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


def _since_last_failure(events: list[dict]) -> list[dict]:
    """A wrong reply or a skipped check sends the system back to development. What came before proves nothing now."""
    failed = [
        index
        for index, event in enumerate(events)
        if event.get("kind") == "mode_change" and event.get("actor") in {"sample_review", "gate_error"}
    ]
    return events[failed[-1] + 1 :] if failed else events


def seen_by_owner(root: Path, version: str) -> bool:
    """True once the owner approved a reply in exactly this wording and it was sent, since the last wrong reply."""
    return any(
        event.get("template_version") == version and event.get("lane") == "owner" and event.get("owner_decision") == "approve"
        for event in _sent(_since_last_failure(read_events(root)))
    )


def check_promotion(root: Path) -> dict:
    state = load_state(root)
    events = _since_last_failure(read_events(root))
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
    # An owner who only uses replies of their own never set up these templates, and nothing is sent from them.
    auto_types = [kind for kind in state.lane_config.auto_types if template_file(FAQ[kind][0]) in knowledge_files]
    own = {one.version for one in load_replies(root)[0] if one.on}
    missing_knowledge = [path for path in REQUIRED_KNOWLEDGE if path not in knowledge_files] if auto_types or not own else []
    sample_knowledge = [relative for relative in FACT_FILES if still_sample(root, relative)]
    # A saved reply or an FAQ reply counts only if the owner saw it in the wording that would be sent now.
    evidence = [
        event
        for event in development_owner_sends
        if event.get("draft_kind") not in (*FAQ, OWN_REPLY)
        or (event["draft_kind"] == OWN_REPLY and event.get("template_version") in own)
        or (event["draft_kind"] in FAQ and event.get("template_version") == current_template_version(root, event["draft_kind"]))
    ]
    supervised = {event.get("draft_hash") for event in evidence if event.get("draft_hash")}
    tried_kinds = {event.get("draft_kind") for event in evidence}
    template_problems = [
        reply.problem
        for kind in auto_types
        if FAQ[kind][1] not in sample_knowledge and (reply := render_faq(root, kind)).problem
    ]
    checks = {
        "supervised_development_send": len(supervised) >= MIN_SUPERVISED_SENDS and not missing_approve,
        "every_auto_type_tried": bool(auto_types or own) and set(auto_types) <= tried_kinds,
        "gates_on_every_send": bool(sent) and not missing_gates,
        "log_readable": not damaged_lines(root),
        "kill_switch_tested": kill_refused,
        "unapproved_send_refused": unapproved_refused,
        "knowledge_ready": not missing_knowledge,
        "knowledge_is_yours": not sample_knowledge,
        "templates_use_facts": not template_problems,
        "config_valid": state.config_error is None,
        "auto_types_chosen": bool(auto_types or own),
        "auto_reply_cap_set": state.limits.auto_reply_daily_cap > 0,
        "token_cap_optional": True,
    }
    ready = all(checks.values())
    reasons = [name for name, passed in checks.items() if not passed]
    return {
        "ready": ready,
        "checks": checks,
        "missing": reasons,
        "missing_knowledge": missing_knowledge,
        "sample_knowledge": sample_knowledge,
        "template_problems": template_problems,
        "config_error": state.config_error,
        "supervised_sends": len(supervised),
        "mode": state.mode,
        "token_cap": state.limits.token_cap,
    }


def render_promotion_report(result: dict) -> str:
    lines = ["# Kiểm tra điều kiện chuyển sang production", ""]
    lines.append("- Kết quả: " + ("đã đủ điều kiện" if result.get("ready") else "chưa đủ điều kiện"))
    for name, passed in (result.get("checks") or {}).items():
        lines.append(f"- {label(PROMOTION_CHECKS, name)}: {'đạt' if passed else 'chưa đạt'}")
    if result.get("missing_knowledge"):
        lines.append("- Các file còn thiếu: " + ", ".join(result["missing_knowledge"]))
    lines.append(
        f"- Số bản khác nhau đã duyệt và gửi giả lập: {result.get('supervised_sends', 0)}/{MIN_SUPERVISED_SENDS}"
    )
    if result.get("sample_knowledge"):
        lines.append("- Các file vẫn là dữ liệu mẫu, bạn cần thay bằng thông tin thật: " + ", ".join(result["sample_knowledge"]))
    for problem in result.get("template_problems") or []:
        lines.append(f"- {problem}")
    if result.get("config_error"):
        lines.append(f"- File cấu hình bị lỗi: {result['config_error']}")
    lines.append("- Không bắt buộc phải đặt giới hạn token/usage.")
    lines.append("- Trợ lý không tự chuyển sang production. Chỉ chủ máy mới làm được việc này.")
    lines.append("")
    return "\n".join(lines)


def owner_promote(root: Path, actor: str = "owner") -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được chuyển sang production.")
    result = check_promotion(root)
    if not result["ready"]:
        append_event(
            root,
            {
                "kind": "promote_refused",
                "result": "refused",
                "reason": "chưa đủ điều kiện chuyển sang production",
                "missing": result["missing"],
            },
        )
        raise PermissionError("Chưa đủ điều kiện chuyển sang production. Còn thiếu: "
            + "; ".join(label(PROMOTION_CHECKS, name) for name in result["missing"]))
    write_owner_state(root, "state/mode", "production\n", actor)
    append_event(root, {"kind": "mode_change", "mode": "production", "actor": actor})
    result["mode"] = "production"
    return result


def demote(root: Path, *, actor: str, reason: str) -> None:
    if actor not in {"owner", "sample_review", "gate_error"}:
        raise PermissionError("Tác nhân này không được phép chuyển về development.")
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
        raise PermissionError("Chỉ chủ máy mới được đánh giá tin mẫu.")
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
        demote(root, actor="sample_review", reason="có tin sai trong số tin mẫu hằng ngày")
        return {"demoted": True, "mode": "development"}
    return {"demoted": False, "mode": load_state(root).mode}


def demote_if_gate_error(root: Path) -> bool:
    """Drop to development when a send since the last promotion skipped a gate or an approval."""
    if load_state(root).mode != "production":
        return False
    events = read_events(root)
    promoted = [
        index
        for index, event in enumerate(events)
        if event.get("kind") == "mode_change" and event.get("mode") == "production"
    ]
    for event in _sent(events[promoted[-1] + 1 if promoted else 0 :]):
        if not _gates_ok(event):
            demote(root, actor="gate_error", reason="phát hiện một lần gửi thiếu bước kiểm tra")
            return True
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve":
            demote(root, actor="gate_error", reason="phát hiện một lần gửi khi chủ chưa duyệt")
            return True
    return False
