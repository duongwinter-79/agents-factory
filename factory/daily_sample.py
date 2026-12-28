from __future__ import annotations

import json
from pathlib import Path

from factory.audit import events_on
from factory.clock import report_day, today_iso
from factory.ledger import sent_content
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
        # The log is masked. The owner needs the real question and answer to judge a sample.
        full = sent_content(root, str(event.get("draft_hash") or ""))
        sample.append(
            {
                "id": event.get("id"),
                "draft_hash": event.get("draft_hash"),
                "vendor_id": event.get("vendor_id"),
                "source": event.get("source"),
                "auto_reason": event.get("auto_reason"),
                "recipient": full.get("recipient") or event.get("recipient"),
                "inbound_text": full.get("inbound_text") or event.get("inbound_text"),
                "body": full.get("body") or event.get("body"),
            }
        )
    return sample


def sample_path(root: Path, day: str) -> Path:
    return root / REPORTS / f"{report_day(day)}-sample.json"


def write_daily_sample(root: Path, day: str | None = None) -> Path:
    day = report_day(day)
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    path = sample_path(root, day)
    payload = {
        "date": day,
        "size": SAMPLE_SIZE,
        "items": pick_daily_sample(root, day),
        "note": "Hãy đọc lại các tin mẫu này. Nếu có một tin sai sự thật hoặc gửi sai người, Trợ lý sẽ quay về development.",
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
