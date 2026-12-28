from __future__ import annotations

import re
import unicodedata

INVISIBLE_RE = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")


def norm(text: str | None) -> str:
    """Compare text the same way whatever keyboard produced it (composed or decomposed accents)."""
    value = unicodedata.normalize("NFKC", INVISIBLE_RE.sub("", str(text or "")))
    return " ".join(value.casefold().split())


def fold(text: str | None) -> str:
    """norm() without Vietnamese accents, for customers who type without them."""
    value = unicodedata.normalize("NFD", norm(text).replace("đ", "d"))
    return "".join(char for char in value if not unicodedata.combining(char))


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text)


def has_phrase(text: str, phrase: str) -> bool:
    """Whole-word match. Accent-free matching needs two words, since "đau" and "đâu" both fold to "dau"."""
    if f" {phrase} " in f" {' '.join(words(norm(text)))} ":
        return True
    return " " in phrase and f" {fold(phrase)} " in f" {' '.join(words(fold(text)))} "


def for_terminal(text: str | None) -> str:
    """Drop control and hidden characters so a message cannot redraw what the owner is approving."""
    lines = INVISIBLE_RE.sub("", str(text or "")).splitlines()
    return "\n".join("".join(char for char in line if char.isprintable()) for line in lines)


def one_line(text: str | None) -> str:
    """for_terminal() for a header field: a line break inside it could pass for the next header."""
    return " ".join(for_terminal(text).split())
