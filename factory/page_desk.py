"""What the owner sees and decides about the Facebook Page in Sổ việc. The assistant can add a post to look at, nothing more."""

from __future__ import annotations

import secrets
from pathlib import Path

from factory import mail_templates, tasks
from factory import page as pages
from factory.approval import retire_approval
from factory.approval_queue import Review, record_decision, review_item, revise_draft, waiting_items
from factory.audit import SENT, read_events
from factory.clock import isoformat
from factory.drafting import save_draft
from factory.gates import detect_injection
from factory.labels import CHANNELS, KINDS, PROMOTION_CHECKS, label, said
from factory.lanes import is_public_post
from factory.ledger import sent_content
from factory.page import PageError
from factory.promote import MIN_SUPERVISED_SENDS, check_promotion, review_sample_item
from factory.queue import damaged_note, is_overdue, list_items, write_item
from factory.send_gate import attempt_send
from factory.state import load_state

MAX_REPLY = 2000  # Messenger refuses longer messages
MAX_POST = 10000
POST_FILE = "post.md"
STOPPED = "Bạn đang chặn gửi. Hãy bấm Cho phép gửi ở trang Cài đặt trước."


def _mine(root: Path, page_id: str) -> list[dict]:
    return [review for item in waiting_items(root) if (review := review_item(root, str(item["id"]))).draft and review.draft.get("page_id") == page_id]


def _shown(review: Review) -> dict:
    draft, body = review.draft, str(review.draft.get("body") or "").strip()
    notes = [review.item.get("send_problem"), review.newer]
    if review.tagged:
        notes.append("Đã quá 24 giờ từ tin nhắn của khách. Chỉ bạn được trả lời, đúng điều khách hỏi và không quảng cáo.")
    notes += [f"Tin nhắn có câu giống mệnh lệnh dành cho Trợ lý: {found}" for found in draft.get("injection_extracted") or []]
    notes += [gate.reason for gate in review.gates if not gate.passed and (body or gate.gate == "A7")]
    return {
        "id": draft["id"], "post": is_public_post(draft), "seen": review.digest, "channel": label(CHANNELS, draft.get("channel")), "kind": label(KINDS, draft.get("kind")),
        "person": draft.get("recipient") or "", "text": draft.get("inbound_text") or "", "about": draft.get("about") or "", "at": draft.get("message_at") or draft.get("drafted_at"),
        "body": body, "link": draft.get("link") or "", "notes": [one for one in dict.fromkeys(notes) if one], "late": is_overdue(review.item),
    }


def _recent(root: Path, page_id: str) -> list[dict]:
    events = read_events(root)
    judged = {one.get("id") for one in events if one.get("kind") == "sample_review"}
    found = []
    for one in reversed(events):
        if one.get("kind") != "send" or one.get("result") != SENT:
            continue
        full = sent_content(root, str(one.get("draft_hash") or ""))
        found.append({"id": one["id"], "at": one.get("at"), "auto": one.get("lane") == "auto", "judged": one["id"] in judged, "channel": label(CHANNELS, one.get("source")),
                      "person": full.get("recipient") or "", "text": full.get("inbound_text") or "", "body": full.get("body") or ""})
        if len(found) == 20:
            break
    return found


def show(root: Path) -> dict:
    known = pages.saved(root)
    templates = {"templates": [], "templates_problem": ""}
    try:
        templates["templates"] = mail_templates.load(root, "post")
    except ValueError as exc:
        templates["templates_problem"] = said(exc)
    if not known:
        return {"connected": False, **templates}
    ready = check_promotion(root)
    return {
        "connected": True, "name": known["name"], "minutes": known.get("minutes", 0), "choices": pages.MINUTES, "missing": known.get("missing") or [],
        "waiting": [_shown(one) for one in _mine(root, known["id"])], "damaged": damaged_note(root) or "",
        "uncertain": [str(one.get("recipient") or "bài đăng") for one in list_items(root) if one.get("status") == "uncertain"],
        "recent": _recent(root, known["id"]), **templates,
        "live": ready["mode"] == "production", "ready": ready["ready"], "supervised": min(ready["supervised_sends"], MIN_SUPERVISED_SENDS), "needed": MIN_SUPERVISED_SENDS,
        "checks": [{"text": label(PROMOTION_CHECKS, name), "ok": ok} for name, ok in ready["checks"].items() if name != "token_cap_optional"],
        "cap": load_state(root).limits.auto_reply_daily_cap,
    }


def overview(root: Path) -> dict:
    known = pages.saved(root)
    if not known:
        return {"connected": False, "waiting": 0}
    return {"connected": True, "name": known["name"], "waiting": sum(one.get("page_id") == known["id"] or str(one["id"]).startswith("fb-") for one in waiting_items(root)),
            "problem": known.get("problem") or "", "checked": known.get("messages") or known.get("comments") or "", "tried": known.get("tried") or "",
            "minutes": known.get("minutes", 0), "working": pages.is_asked(known), "live": load_state(root).mode == "production"}


def answer(root: Path, item_id: str, seen: str, text: str) -> None:
    """The owner read this message and these exact words in the popup, and pressed the button."""
    review = review_item(root, item_id)
    if review.draft is None or review.item.get("status") not in {None, "waiting_owner", "check_failed"}:
        raise PageError("Mục này không còn chờ bạn nữa.")
    if review.digest != seen:
        raise PageError("Nội dung vừa thay đổi. Hãy đọc lại rồi gửi.")
    if load_state(root).kill_switch_on:
        raise PageError(STOPPED)
    text, post = text.strip(), is_public_post(review.draft)
    if not text:
        raise PageError("Hãy viết nội dung trước khi gửi.")
    if len(text) > (MAX_POST if post else MAX_REPLY):
        raise PageError(f"Nội dung dài quá {MAX_POST if post else MAX_REPLY} ký tự.")
    if text != str(review.draft.get("body") or "").strip() or not review.approvable:
        problems = revise_draft(root, item_id, text, own_words=True)["problems"]
        if problems:
            raise PageError(" ".join(problems))
        review = review_item(root, item_id)
    _send(root, review)


def _send(root: Path, review: Review) -> None:
    item_id = review.draft["id"]
    record_decision(root, item_id, approve=True, actor="owner", seen_hash=review.digest)
    result = attempt_send(root, review.draft, tool="publish_post" if is_public_post(review.draft) else "reply")
    if result.allowed:
        return
    # The yes was for this moment only: it must not send anything later.
    retire_approval(root, item_id, review.digest)
    item = review_item(root, item_id).item
    if item.get("status") == "approved":
        write_item(root, {**item, "status": "waiting_owner", "send_problem": result.reason})
    raise PageError(f"Chưa gửi. {result.reason[:1].upper()}{result.reason[1:]}")


def dismiss(root: Path, item_id: str) -> None:
    record_decision(root, item_id, approve=False, actor="owner")


def _post(root: Path, text: str, request: str, link: str = "", template: str = "", **more: object) -> dict:
    page = pages.load(root)
    if not text.strip():
        raise PageError("Bài đăng chưa có nội dung.")
    if len(text) > MAX_POST:
        raise PageError(f"Bài đăng dài quá {MAX_POST} ký tự.")
    if link and not link.startswith(("https://", "http://")):
        raise PageError("Đường link phải bắt đầu bằng https://.")
    return save_draft(root, {
        "id": f"post-{secrets.token_hex(6)}", "kind": "facebook_post", "channel": "facebook_post", "page_id": page.id, "recipient": page.name, "inbound_text": request,
        "body": text.strip(), "link": link or None, "post_template": template or None, "restatement": "Đăng một bài lên Page theo việc chủ giao.", "language": "vi", "sources": ["inbound"],
        "claims": [], "unknowns": [], "drafter_id": "facebook-post", "checker_notes": [], "injection_extracted": detect_injection(request), "drafted_at": isoformat(), "live_publish": True, **more,
    }, event_kind="page_post")


def publish(root: Path, text: str, link: str) -> None:
    """A post the owner typed. When it does not go out, their words stay in the form, not in a second place."""
    if load_state(root).kill_switch_on:
        raise PageError(STOPPED)
    draft = _post(root, text, "Chủ tự viết bài đăng này.", link, own_words=True)
    review = review_item(root, draft["id"])
    try:
        if not review.approvable:
            raise PageError(" ".join(gate.reason for gate in review.gates if not gate.passed))
        _send(root, review)
    except ValueError:
        item = review_item(root, draft["id"]).item
        if item.get("status") != "uncertain":
            write_item(root, {**item, "status": "rejected"})
        raise


def suggest(root: Path, task_id: str, template: str = "") -> str:
    """The assistant puts a post in front of the owner, from a task's own folder or in the owner's template words."""
    task = tasks.load(root, task_id)
    if template:
        text = mail_templates.find(root, template, "post")["text"]
    else:
        path = tasks.folder(root, task_id) / POST_FILE
        if not path.is_file():
            raise PageError(f"Hãy ghi nội dung bài vào {tasks.TASKS}/{task_id}/{POST_FILE} trước.")
        text = path.read_text(encoding="utf-8-sig")
    draft = _post(root, text, task["request"], template=template)
    failed = [gate.reason for gate in review_item(root, draft["id"]).gates if not gate.passed]
    return f"Đã đưa bài vào trang Facebook của Sổ việc để chủ xem. Bài chưa được đăng. {' '.join(failed)}".strip()


def judge_wrong(root: Path, item_id: str) -> None:
    review_sample_item(root, item_id, wrong=True)
