"""What customers really sent, written when a message is read. The automatic lane checks drafts against it."""

from __future__ import annotations

import json
from pathlib import Path

from factory.clock import isoformat
from factory.files import write_whole
from factory.hashutil import digest
from factory.paths import FACEBOOK_INBOX
from factory.textnorm import norm

FIELDS = ("channel", "thread_id", "inbound_from")


def _path(root: Path, message: dict) -> Path:
    key = digest([*(message.get(name) for name in FIELDS), norm(message.get("inbound_text"))])
    return root / FACEBOOK_INBOX / f"{key}.json"


def record_message(root: Path, message: dict) -> None:
    path = _path(root, message)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {name: message.get(name) for name in (*FIELDS, "inbound_text", "message_at")}
    write_whole(path, json.dumps({"read_at": isoformat(), **record}, ensure_ascii=False, indent=2) + "\n")


def was_received(root: Path, draft: dict) -> bool:
    """The same words, from the same person, in the same conversation."""
    return _path(root, draft).is_file()
