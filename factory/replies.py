"""Automatic replies the owner wrote. The program only recognises the question and sends the owner's words unchanged."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from factory.amounts import money, percents, times
from factory.classify import HARD_HINTS, classify
from factory.hashutil import digest
from factory.knowledge import facts_blob
from factory.paths import REPLIES_FILE
from factory.textnorm import fold, norm, words

OWN_REPLY = "own_reply"
OWN_SOURCE = "câu trả lời do chủ tự viết"
ID_RE = re.compile(r"[0-9a-f]{8}")
MAX_WORDS = 20

# May surround a question without changing it. Everything else must be the same words in the same order.
ASIDE = frozenset(
    """shop quán tiệm bên mình em anh chị bạn ad admin ơi ạ à vậy thế nhé nha nhỉ với cho giúp hỏi xin chào hello hi
    dạ""".split()
)
ASIDE_PHRASES = ("cửa hàng", "muốn hỏi", "muốn biết", "cho biết", "cảm ơn")
SHORT_NO = frozenset("ko k hông hok khum".split())
REMARKS = frozenset("à vậy thế".split())
# "Giao hàng thế à" is a remark, so a topic without one of these does not answer it.
ASKING = frozenset("không gì nào đâu mấy sao nhiêu chưa ai".split())


@dataclass(frozen=True)
class Reply:
    id: str
    questions: tuple[str, ...]
    text: str
    on: bool
    known: tuple[str, ...]  # prices, percents and times that knowledge/ also held when the owner saved this
    changed_at: str = ""

    @property
    def template_id(self) -> str:
        return f"reply-{self.id}"

    @property
    def version(self) -> str:
        return digest([self.id, self.text])


def load(root: Path) -> tuple[list[Reply], str | None]:
    """(replies, problem). One damaged entry stops them all: a reply must never be half of what the owner wrote."""
    path = root / REPLIES_FILE
    if not path.exists():
        return [], None
    try:
        found = [_read(one) for one in json.loads(path.read_text(encoding="utf-8-sig"))["replies"]]
        if len({one.id for one in found}) != len(found):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return [], f"Không đọc được file {REPLIES_FILE}, nên Trợ lý không dùng câu trả lời tự động nào của bạn."
    return found, None


def _read(one: dict) -> Reply:
    questions, known = one["questions"], one["known"]
    fine = (
        isinstance(one["id"], str) and ID_RE.fullmatch(one["id"]) and isinstance(one["on"], bool)
        and isinstance(one["text"], str) and one["text"].strip()
        and isinstance(questions, list) and questions and isinstance(known, list)
        and all(isinstance(item, str) for item in [*questions, *known])
    )
    if not fine:
        raise ValueError
    return Reply(one["id"], tuple(questions), one["text"], one["on"], tuple(known), str(one.get("changed_at") or ""))


def _asked(text: str, same=norm) -> list[str]:
    left = " ".join(words(same(text)))
    for phrase in ASIDE_PHRASES:
        left = re.sub(rf"\b{same(phrase)}\b", " ", left)
    return left.split()


def core(question: str) -> list[str]:
    """What the owner's question asks, without greetings and forms of address."""
    return ["không" if word in SHORT_NO else word for word in _asked(question) if word not in ASIDE]


def matches(question: str, message: str) -> bool:
    """The customer's words are the question's words in the same order, with nothing between them but words set aside."""
    same = fold if norm(message) == fold(message) else norm  # Compare without accents only when the customer typed none.
    wanted, given = [same(word) for word in core(question)], _asked(message, same)
    aside, no = {same(word) for word in ASIDE}, {same(word) for word in SHORT_NO}
    if not wanted or len(words(message)) > MAX_WORDS:
        return False
    at, extra = 0, set()
    for word in given:
        # The question's own words come first: without accents "cháo" looks like the greeting "chào".
        if at < len(wanted) and (word == wanted[at] or word in no and wanted[at] == same("không")):
            at += 1
        elif word in aside:
            extra.add(word)
        else:
            return False
    remark = {same(word) for word in REMARKS} & extra
    return at == len(wanted) and (not remark or bool({same(word) for word in ASKING} & set(wanted)))


def owner_only(text: str) -> bool:
    """Money, health, complaints and the like are never answered by a saved reply, even when the owner wrote one."""
    kind = classify(text)
    return kind in HARD_HINTS or kind == "spam"


def match(root: Path, message: str) -> Reply | None:
    """The one saved reply for this message. Two that fit mean the program cannot tell, so the owner decides."""
    if owner_only(message):
        return None
    found = [one for one in load(root)[0] if one.on and any(matches(question, message) for question in one.questions)]
    return found[0] if len(found) == 1 else None


def current(root: Path, draft: dict) -> Reply | None:
    """The saved reply this draft carries, word for word, as it is now."""
    if draft.get("kind") != OWN_REPLY:
        return None
    return next((one for one in load(root)[0] if one.on and (one.template_id, one.text) == (draft.get("template_id"), draft.get("body"))), None)


def amounts(text: str) -> set[str]:
    return money(text) | percents(text) | times(text)


def outdated(root: Path, reply: Reply) -> list[str]:
    """Numbers the owner has since changed in knowledge/, so this reply may still say the old price."""
    return sorted(set(reply.known) - amounts(facts_blob(root))) if reply.known else []


def outdated_problem(root: Path, reply: Reply) -> str | None:
    old = outdated(root, reply)
    if not old:
        return None
    return f"Câu trả lời ghi {', '.join(old)}, nhưng phần Hiểu biết không còn số này. Hãy sửa hoặc lưu lại câu trả lời ở trang Trả lời."
