from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from factory.clock import OWNER_TZ, now
from factory.files import write_whole
from factory.paths import QUEUE
from factory.safe_id import require_safe_id

OVERDUE_HOURS = 4


def queue_dir(root: Path) -> Path:
    return root / QUEUE


def list_items(root: Path) -> list[dict]:
    folder = queue_dir(root)
    if not folder.exists():
        return []
    items: list[dict] = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            data.setdefault("id", path.stem)
            data["_path"] = str(path)
            items.append(data)
    items.sort(key=lambda item: str(item.get("queued_at") or ""))
    return items


def write_item(root: Path, item: dict) -> Path:
    folder = queue_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{require_safe_id(item.get('id'))}.json"
    payload = {key: value for key, value in item.items() if key != "_path"}
    write_whole(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return path


def is_overdue(item: dict, moment: datetime | None = None) -> bool:
    queued = item.get("queued_at")
    if not queued:
        return False
    try:
        stamp = datetime.fromisoformat(str(queued))
    except ValueError:
        return False
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=OWNER_TZ)
    current = moment or now()
    return current - stamp > timedelta(hours=OVERDUE_HOURS)
