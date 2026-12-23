from __future__ import annotations

import json
from pathlib import Path

from factory.clock import isoformat, today_iso
from factory.paths import AUDIT_LOG
from factory.redact import redact_record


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
    path = audit_path(root)
    if not path.exists():
        return []
    events: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events


def events_on(root: Path, day: str) -> list[dict]:
    return [event for event in read_events(root) if event.get("date") == day]


def count_auto_sends(root: Path, day: str) -> int:
    count = 0
    for event in events_on(root, day):
        if (
            event.get("kind") == "send"
            and event.get("lane") == "auto"
            and event.get("result") == "sent_fake"
        ):
            count += 1
    return count
