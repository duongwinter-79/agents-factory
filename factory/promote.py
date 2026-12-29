from __future__ import annotations

from pathlib import Path

from factory.audit import SENT, append_event, damaged_lines, read_events, was_sent
from factory.facts import FACT_FILES
from factory.knowledge import still_sample
from factory.labels import OLD_SENDING_STOPPED, PROMOTION_CHECKS, SENDING_STOPPED, label
from factory.page import saved as connected_page
from factory.replies import OWN_REPLY
from factory.replies import load as load_replies
from factory.state import load_state, write_owner_state

# Different replies the owner has approved and seen sent before anything may send by itself.
MIN_SUPERVISED_SENDS = 5


def _sent(root: Path, events: list[dict]) -> list[dict]:
    """With a Page connected, practice proves nothing: only what customers really received counts."""
    real = bool(connected_page(root))
    return [event for event in events if was_sent(event) and (event.get("result") == SENT or not real)]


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
        for event in _sent(root, _since_last_failure(read_events(root)))
    )


def check_promotion(root: Path) -> dict:
    state = load_state(root)
    events = _since_last_failure(read_events(root))
    sent = _sent(root, events)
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
        event.get("kind") == "send_refused" and event.get("reason") in {SENDING_STOPPED, OLD_SENDING_STOPPED}
        for event in events
    )
    unapproved_refused = any(
        event.get("kind") == "send_refused" and "duyệt" in str(event.get("reason") or "")
        for event in events
    )
    own = {one.version for one in load_replies(root)[0] if one.on}
    sample_knowledge = [relative for relative in FACT_FILES if still_sample(root, relative)]
    # A saved reply counts only if the owner saw it in the wording that would be sent now.
    evidence = [
        event
        for event in development_owner_sends
        if event.get("draft_kind") != OWN_REPLY or event.get("template_version") in own
    ]
    supervised = {event.get("draft_hash") for event in evidence if event.get("draft_hash")}
    checks = {
        "supervised_development_send": len(supervised) >= MIN_SUPERVISED_SENDS and not missing_approve,
        "gates_on_every_send": bool(sent) and not missing_gates,
        "log_readable": not damaged_lines(root),
        "kill_switch_tested": kill_refused,
        "unapproved_send_refused": unapproved_refused,
        "knowledge_is_yours": not sample_knowledge,
        "config_valid": state.config_error is None,
        "own_reply_ready": bool(own),
        "auto_reply_cap_set": state.limits.auto_reply_daily_cap > 0,
        "token_cap_optional": True,
    }
    ready = all(checks.values())
    reasons = [name for name, passed in checks.items() if not passed]
    return {
        "ready": ready,
        "checks": checks,
        "missing": reasons,
        "sample_knowledge": sample_knowledge,
        "config_error": state.config_error,
        "supervised_sends": len(supervised),
        "mode": state.mode,
        "token_cap": state.limits.token_cap,
    }


def render_promotion_report(result: dict) -> str:
    lines = ["# Kiểm tra điều kiện chuyển sang chế độ chính thức", ""]
    lines.append("- Kết quả: " + ("đã đủ điều kiện" if result.get("ready") else "chưa đủ điều kiện"))
    for name, passed in (result.get("checks") or {}).items():
        lines.append(f"- {label(PROMOTION_CHECKS, name)}: {'đạt' if passed else 'chưa đạt'}")
    lines.append(
        f"- Số bản khác nhau đã duyệt và gửi: {result.get('supervised_sends', 0)}/{MIN_SUPERVISED_SENDS}"
    )
    if result.get("sample_knowledge"):
        lines.append("- Các file vẫn là dữ liệu mẫu, bạn cần thay bằng thông tin thật: " + ", ".join(result["sample_knowledge"]))
    if result.get("config_error"):
        lines.append(f"- File cấu hình bị lỗi: {result['config_error']}")
    lines.append("- Không bắt buộc phải đặt giới hạn mức sử dụng.")
    lines.append("- Trợ lý không tự chuyển sang chế độ chính thức. Chỉ chủ máy mới làm được việc này.")
    lines.append("")
    return "\n".join(lines)


def owner_promote(root: Path, actor: str = "owner") -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được chuyển sang chế độ chính thức.")
    result = check_promotion(root)
    if not result["ready"]:
        append_event(
            root,
            {
                "kind": "promote_refused",
                "result": "refused",
                "reason": "chưa đủ điều kiện chuyển sang chế độ chính thức",
                "missing": result["missing"],
            },
        )
        raise PermissionError("Chưa đủ điều kiện chuyển sang chế độ chính thức. Còn thiếu: "
            + "; ".join(label(PROMOTION_CHECKS, name) for name in result["missing"]))
    write_owner_state(root, "state/mode", "production\n", actor)
    append_event(root, {"kind": "mode_change", "mode": "production", "actor": actor})
    result["mode"] = "production"
    return result


def demote(root: Path, *, actor: str, reason: str) -> None:
    if actor not in {"owner", "sample_review", "gate_error"}:
        raise PermissionError("Tác nhân này không được phép chuyển về chế độ thử nghiệm.")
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
    for event in _sent(root, events[promoted[-1] + 1 if promoted else 0 :]):
        if not _gates_ok(event):
            demote(root, actor="gate_error", reason="phát hiện một lần gửi thiếu bước kiểm tra")
            return True
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve":
            demote(root, actor="gate_error", reason="phát hiện một lần gửi khi chủ chưa duyệt")
            return True
    return False
