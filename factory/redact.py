from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,10}(?!\d)")


def redact_text(value: str | None, *, keep: int = 24) -> str:
    if not value:
        return ""
    text = EMAIL_RE.sub("[email]", value)
    text = PHONE_RE.sub("[phone]", text)
    compact = " ".join(text.split())
    if len(compact) <= keep:
        return compact
    return compact[:keep] + "…"


def redact_record(record: dict) -> dict:
    redacted = dict(record)
    for key in ("inbound_text", "body", "recipient", "inbound_from", "message"):
        if key in redacted and isinstance(redacted[key], str):
            redacted[key] = redact_text(redacted[key])
    return redacted
