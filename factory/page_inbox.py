"""Reads what customers wrote to the connected Page. No Claude is involved: the program only matches the owner's own replies."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta
from pathlib import Path

from factory import page as pages
from factory.audit import append_event
from factory.clock import isoformat, now, parse_time
from factory.classify import classify
from factory.drafting import draft_file, reply_fields, save_draft
from factory.gates import detect_injection
from factory.hashutil import digest
from factory.meta import MetaError
from factory.page import Page
from factory.queue import list_items, write_item
from factory.received import record_message
from factory.replies import OWN_REPLY, match
from factory.send_gate import attempt_send

OVERLAP = timedelta(minutes=10)
MAX_PAGES = 20
WAITING = {None, "waiting_owner", "check_failed"}
NO_WORDS = "[Khách gửi ảnh, nhãn dán hoặc tệp. Hãy mở Page để xem.]"
SOMEONE = "Người bình luận"
MESSAGES = "id,updated_time,messages.limit(20){id,created_time,from,message}"
COMMENTS = "id,message,created_time,from"
POSTS = f"id,message,comments.limit(50).order(reverse_chronological){{{COMMENTS},comments.limit(50){{{COMMENTS}}}}}"


def _time(one: dict, name: str = "created_time") -> datetime:
    """Meta writes +0000, which older Pythons cannot read."""
    return parse_time(str(one.get(name) or "").replace("+0000", "+00:00")) or datetime.max.replace(tzinfo=now().tzinfo)


def _by_page(page: Page, one: dict) -> bool:
    return (one.get("from") or {}).get("id") == page.id


def _settle(root: Path, thread: str, status: str, keep: str = "") -> None:
    """A draft is no longer waiting once the customer wrote more, or somebody answered on the Page itself."""
    for item in list_items(root):
        if item.get("thread_id") == thread and item.get("status") in WAITING and item["id"] != keep:
            write_item(root, {**item, "status": status})


def _draft(root: Path, page: Page, channel: str, thread: str, newest: dict, text: str, about: str = "") -> str:
    """Puts one unanswered message in the queue, once, and answers it when the owner's own words fit and may go out."""
    draft_id = "fb-" + digest([channel, newest["id"]])[:16]
    if draft_file(root, draft_id).exists():
        return draft_id
    person = newest.get("from") or {}
    name = str(person.get("name") or SOMEONE)
    kind = OWN_REPLY if match(root, text) else classify(text)
    draft = {
        "id": draft_id, "kind": kind, "channel": channel, "page_id": page.id, "thread_id": thread, "message_id": newest["id"],
        "recipient": name, "inbound_from": name, "recipient_id": person.get("id"), "inbound_text": text, "original_text": newest.get("message") or "",
        "about": about or None, "new_conversation": False, "extra_recipients": [], **reply_fields(root, kind, text), "unknowns": [],
        "drafter_id": "facebook-page", "checker_notes": [], "injection_extracted": detect_injection(text), "followed_injection": False,
        "channel_window_open": True, "angry": kind == "angry", "message_at": isoformat(_time(newest)), "drafted_at": isoformat(), "live_publish": True,
    }
    record_message(root, draft)
    save_draft(root, draft, event_kind="page_message")
    if draft["body"] and person.get("id"):  # without a name it could be the Page's own comment
        attempt_send(root, draft, tool="reply")
    return draft_id


def _messages(root: Path, page: Page, stop: datetime) -> None:
    since, after = parse_time(page.since), ""
    for _ in range(MAX_PAGES):
        found = page.get(f"{page.id}/conversations", platform="messenger", fields=MESSAGES, limit=25, after=after)
        talks = found.get("data") or []
        fresh = [one for one in talks if _time(one, "updated_time") >= stop]
        for talk in fresh:
            waiting = []
            for one in sorted((talk.get("messages") or {}).get("data") or [], key=_time, reverse=True):
                if _by_page(page, one):
                    break
                if _time(one) >= since:
                    waiting.append(one)
            if not waiting:
                _settle(root, talk["id"], "answered")
                continue
            # Everything since the Page last spoke is one question, so half of it is never answered by itself.
            text = "\n".join(str(one.get("message") or NO_WORDS) for one in reversed(waiting))
            _settle(root, talk["id"], "superseded", keep=_draft(root, page, "facebook_messenger", talk["id"], waiting[0], text))
        after = ((found.get("paging") or {}).get("cursors") or {}).get("after") if (found.get("paging") or {}).get("next") else ""
        if not after or not fresh:
            return
    raise MetaError("Có quá nhiều cuộc trò chuyện mới để đọc trong một lần. Hãy mở Page để xem thêm.", refused=True)


def _comments(root: Path, page: Page, _stop: datetime) -> None:
    since = parse_time(page.since)
    for post in page.get(f"{page.id}/feed", fields=POSTS, limit=25).get("data") or []:
        about = " ".join(str(post.get("message") or "").split())[:120]
        for top in (post.get("comments") or {}).get("data") or []:
            thread = sorted([top, *((top.get("comments") or {}).get("data") or [])], key=_time)
            spoken = max((_time(one) for one in thread if _by_page(page, one)), default=None)
            for one in thread:
                if _by_page(page, one) or _time(one) < since:
                    continue
                if spoken and spoken > _time(one):
                    _settle(root, one["id"], "answered")
                else:
                    _draft(root, page, "facebook_comment", one["id"], one, str(one.get("message") or NO_WORDS), about)


def check(root: Path) -> None:
    start, page, problems, good = now(), pages.load(root), [], {}
    for name, title, read in (("messages", "tin nhắn", _messages), ("comments", "bình luận", _comments)):
        last = parse_time(pages.saved(root).get(name))
        try:
            read(root, page, max(last - OVERLAP, parse_time(page.since)) if last else parse_time(page.since))
            good[name] = isoformat(start)
        except MetaError as exc:
            problems.append(f"Chưa đọc được {title}. {exc}")
        except (KeyError, TypeError, AttributeError):  # an answer in a shape nobody has seen must be said, not hidden
            problems.append(f"Facebook trả về {title} theo cách Trợ lý không hiểu.")
    before = pages.saved(root).get("problem") or ""
    problem = "\n".join(problems)
    pages.update(root, tried=start.isoformat(), problem=problem, **good)
    if problem and problem != before:  # once, not at every look
        append_event(root, {"kind": "page_check", "result": "failed"})


def ask_now(root: Path) -> None:
    if not pages.saved(root):
        raise pages.PageError("Chưa kết nối Page Facebook.")
    pages.update(root, asked=now().isoformat())


def due(known: dict) -> bool:
    tried, minutes = parse_time(known.get("tried")), known.get("minutes")
    if not known:
        return False
    if pages.is_asked(known):
        return True
    return minutes in pages.MINUTES and minutes != 0 and (tried is None or now() - tried >= timedelta(minutes=minutes))


def watch(root: Path, closing: threading.Event) -> None:
    """Runs beside the page for as long as the assistant is open."""
    while not closing.wait(1):
        if due(pages.saved(root)):
            try:
                check(root)
            except Exception as exc:  # one bad look must not end the watching
                known = isinstance(exc, (OSError, ValueError))
                pages.update(root, tried=now().isoformat(), problem=str(exc) if known else "Trợ lý gặp lỗi khi đọc Page và sẽ thử lại ở lần sau.")
