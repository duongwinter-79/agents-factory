from __future__ import annotations

import hashlib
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
    for key in ("body", "message"):
        if key in redacted and isinstance(redacted[key], str):
            redacted[key] = redact_text(redacted[key])
    # Names and addresses have no pattern to mask, so customer fields keep only a label.
    for key in ("recipient", "inbound_from"):
        if isinstance(redacted.get(key), str) and redacted[key]:
            redacted[key] = "khách#" + hashlib.sha256(redacted[key].encode("utf-8")).hexdigest()[:8]
    # Reasons can quote the draft or the customer. The queue shows them in full; the log keeps only the outcome.
    if isinstance(redacted.get("gates"), dict):
        redacted["gates"] = {
            name: {"passed": bool(gate.get("passed"))} if isinstance(gate, dict) else gate
            for name, gate in redacted["gates"].items()
        }
    if isinstance(redacted.get("reason"), str):
        redacted["reason"] = PHONE_RE.sub("[phone]", EMAIL_RE.sub("[email]", redacted["reason"]))
    if isinstance(redacted.get("injection_extracted"), list):
        redacted["injection_extracted"] = f"[{len(redacted['injection_extracted'])} đoạn]"
    if isinstance(redacted.get("inbound_text"), str):
        redacted["inbound_text"] = f"[{len(redacted['inbound_text'])} ký tự]"
    return redacted
