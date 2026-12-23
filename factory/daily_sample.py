from __future__ import annotations

import json
from pathlib import Path

from factory.audit import events_on
from factory.clock import today_iso
from factory.paths import REPORTS

SAMPLE_SIZE = 5


def auto_sends_for_day(root: Path, day: str) -> list[dict]:
    return [
        event
        for event in events_on(root, day)
        if event.get("kind") == "send"
        and event.get("lane") == "auto"
        and event.get("result") == "sent_fake"
    ]


def pick_daily_sample(root: Path, day: str | None = None, size: int = SAMPLE_SIZE) -> list[dict]:
    day = day or today_iso()
    chosen = auto_sends_for_day(root, day)[:size]
    sample = []
    for event in chosen:
        sample.append(
            {
                "id": event.get("id"),
                "draft_hash": event.get("draft_hash"),
                "vendor_id": event.get("vendor_id"),
                "source": event.get("source"),
                "auto_reason": event.get("auto_reason"),
                "recipient": event.get("recipient"),
                "body": event.get("body"),
            }
        )
    return sample


def sample_path(root: Path, day: str) -> Path:
    return root / REPORTS / f"{day}-sample.json"


def write_daily_sample(root: Path, day: str | None = None) -> Path:
    day = day or today_iso()
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    path = sample_path(root, day)
    payload = {
        "date": day,
        "size": SAMPLE_SIZE,
        "items": pick_daily_sample(root, day),
        "note": "Chủ đọc mẫu. Một tin sai sự thật hoặc sai người nhận thì hạ development.",
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_daily_sample(root: Path, day: str | None = None) -> dict | None:
    day = day or today_iso()
    path = sample_path(root, day)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None
