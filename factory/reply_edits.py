"""Adding, editing and removing automatic replies. Only the owner's page calls this: there is no command for the assistant."""

from __future__ import annotations

import json
import secrets
import threading
from dataclasses import asdict, replace
from pathlib import Path

from factory import replies
from factory.audit import append_event
from factory.classify import MAX_FAQ_WORDS
from factory.clock import isoformat
from factory.files import write_whole
from factory.gates import check_a4
from factory.knowledge import facts_blob
from factory.paths import REPLIES_FILE
from factory.promote import seen_by_owner
from factory.replies import Reply
from factory.state import load_state
from factory.textnorm import for_terminal, one_line, words

MAX_REPLIES = 200
MAX_QUESTIONS = 20
MAX_TEXT = 1000  # Messenger refuses a message over 2000 characters.
LOCK = threading.Lock()


def _load(root: Path) -> list[Reply]:
    found, problem = replies.load(root)
    if problem:  # Saving now would erase what the owner wrote.
        raise ValueError(problem)
    return found


def _save(root: Path, all_: list[Reply], reply: Reply, result: str) -> None:
    path = root / REPLIES_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps({"replies": [asdict(one) for one in all_]}, ensure_ascii=False, indent=2) + "\n")
    append_event(root, {"kind": "reply_changed", "result": result, "id": reply.id, "title": reply.questions[0], "actor": "owner"})


def _questions(given: str, others: list[Reply]) -> tuple[str, ...]:
    kept: list[str] = []
    for question in filter(None, (one_line(line) for line in given.splitlines())):
        if len(replies.core(question)) < 2:
            raise ValueError(f"Câu hỏi “{question}” quá ngắn, dễ nhầm với ý khác. Hãy viết cả câu như khách hay nhắn.")
        if len(words(question)) > MAX_FAQ_WORDS:
            raise ValueError(f"Câu hỏi “{question[:60]}…” quá dài. Mỗi câu chỉ được tối đa {MAX_FAQ_WORDS} từ.")
        if replies.owner_only(question):
            raise ValueError(f"Câu hỏi “{question}” thuộc nhóm luôn phải chờ bạn trả lời, như thanh toán, hoàn tiền, khiếu nại, sức khỏe hay pháp lý.")
        for other in others:
            if any(replies.matches(one, question) or replies.matches(question, one) for one in other.questions):
                raise ValueError(f"Câu hỏi “{question}” đã có trong câu trả lời cho “{other.questions[0]}”.")
        if question not in kept:
            kept.append(question)
    if not kept:
        raise ValueError("Hãy viết ít nhất một câu khách hay hỏi.")
    if len(kept) > MAX_QUESTIONS:
        raise ValueError(f"Mỗi câu trả lời chỉ gắn được tối đa {MAX_QUESTIONS} câu hỏi.")
    return tuple(kept)


def _text(root: Path, given: str) -> str:
    text = for_terminal(given).strip()
    if not text:
        raise ValueError("Hãy viết câu trả lời.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"Câu trả lời dài {len(text)} ký tự. Tối đa là {MAX_TEXT}.")
    if "{{" in text:
        raise ValueError("Hãy viết đủ câu trả lời. Trợ lý không tự điền vào chỗ {{…}}.")
    gate = check_a4(root, {"body": text, "language": "vi"})
    if not gate.passed:
        raise ValueError(gate.reason)
    return text


def save(root: Path, questions: str, text: str, reply_id: str = "") -> Reply:
    with LOCK:
        all_ = _load(root)
        old = _find(all_, reply_id) if reply_id else None
        others = [one for one in all_ if one is not old]
        if not old and len(all_) >= MAX_REPLIES:
            raise ValueError(f"Bạn đã có {MAX_REPLIES} câu trả lời, là mức tối đa.")
        written = _text(root, text)
        known = tuple(sorted(replies.amounts(written) & replies.amounts(facts_blob(root))))
        new = Reply(old.id if old else secrets.token_hex(4), _questions(questions, others), written, old.on if old else True, known, isoformat())
        _save(root, [new if one is old else one for one in all_] if old else [*all_, new], new, "changed" if old else "added")
        return new


def _find(all_: list[Reply], reply_id: str) -> Reply:
    found = next((one for one in all_ if one.id == reply_id), None)
    if not found:
        raise ValueError("Không còn câu trả lời này. Hãy tải lại trang.")
    return found


def switch(root: Path, reply_id: str, on: bool) -> None:
    with LOCK:
        all_ = _load(root)
        old = _find(all_, reply_id)
        new = replace(old, on=on)
        _save(root, [new if one is old else one for one in all_], new, "on" if on else "off")


def remove(root: Path, reply_id: str) -> None:
    with LOCK:
        all_ = _load(root)
        old = _find(all_, reply_id)
        _save(root, [one for one in all_ if one is not old], old, "removed")


def show(root: Path) -> dict:
    found, problem = replies.load(root)
    return {
        "problem": problem or "",
        "production": load_state(root).mode == "production",
        "replies": [
            {"id": one.id, "questions": list(one.questions), "text": one.text, "on": one.on,
             "seen": seen_by_owner(root, one.version), "problem": replies.outdated_problem(root, one) or ""}
            for one in found
        ],
    }


def try_out(root: Path, message: str) -> dict:
    """Which saved reply a customer would get. Nothing is sent or kept."""
    if not message.strip():
        raise ValueError("Hãy viết thử một câu khách có thể nhắn.")
    if replies.owner_only(message):
        return {"id": "", "why": "Tin này thuộc nhóm luôn phải chờ bạn trả lời, như thanh toán, khiếu nại hay sức khỏe."}
    found = replies.match(root, message)
    if found:
        return {"id": found.id, "text": found.text}
    return {"id": "", "why": "Không khớp câu hỏi nào đang bật, nên tin này sẽ chờ bạn. Nếu khách hay hỏi như vậy, hãy thêm câu này vào một câu trả lời."}
