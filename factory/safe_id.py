from __future__ import annotations

import hashlib
import re

_SAFE_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,99}")
_WINDOWS_DEVICES = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)", re.I)


def is_safe_id(value: object) -> bool:
    text = str(value or "")
    return bool(_SAFE_RE.fullmatch(text)) and not _WINDOWS_DEVICES.fullmatch(text)


def require_safe_id(value: object) -> str:
    """Ids become file names, and thread ids come from outside."""
    if not is_safe_id(value):
        raise ValueError(f"Mã của việc này không hợp lệ: {value!r}")
    return str(value)


def make_safe_id(prefix: str, value: str) -> str:
    candidate = f"{prefix}{value}"
    if is_safe_id(candidate):
        return candidate
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-")[:40]
    return f"{prefix}{slug}-{hashlib.sha256(value.encode('utf-8')).hexdigest()[:8]}"
