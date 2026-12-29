from __future__ import annotations

import json
from pathlib import Path

from factory.clock import isoformat, today_iso
from factory.files import read_json_lines
from factory.paths import AUDIT_LOG
from factory.redact import redact_record


# What left this machine, and what was only practice.
SENT = "sent"
PRACTICE = "sent_fake"


def was_sent(event: dict) -> bool:
    return event.get("kind") == "send" and event.get("result") in {SENT, PRACTICE}


def audit_path(root: Path) -> Path:
    return root / AUDIT_LOG


def append_event(root: Path, event: dict) -> dict:
    path = audit_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"at": isoformat(), "date": today_iso(), **event}
    safe = redact_record(record)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(safe, ensure_ascii=False) + "\n")
    return safe


def read_events(root: Path) -> list[dict]:
    return read_json_lines(audit_path(root))[0]


def damaged_lines(root: Path) -> int:
    return read_json_lines(audit_path(root))[1]


def events_on(root: Path, day: str) -> list[dict]:
    return [event for event in read_events(root) if event.get("date") == day]


def count_auto_sends(root: Path, day: str) -> int:
    count = 0
    for event in events_on(root, day):
        if (
            was_sent(event)
            and event.get("lane") == "auto"
        ):
            count += 1
    return count
