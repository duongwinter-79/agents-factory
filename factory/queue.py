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


def _read(root: Path) -> tuple[list[dict], list[str]]:
    items: list[dict] = []
    damaged: list[str] = []
    for path in sorted(queue_dir(root).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            data = None
        if not isinstance(data, dict):
            damaged.append(f"{QUEUE}/{path.name}")
            continue
        data.setdefault("id", path.stem)
        data["_path"] = str(path)
        items.append(data)
    items.sort(key=lambda item: str(item.get("queued_at") or ""))
    return items, damaged


def list_items(root: Path) -> list[dict]:
    return _read(root)[0]


def damaged_note(root: Path) -> str | None:
    """A customer may be waiting behind a file that cannot be read, so it must not just disappear."""
    damaged = _read(root)[1]
    if not damaged:
        return None
    return (
        "Không đọc được các file sau trong hàng chờ, nên có thể có khách đang chờ mà bạn chưa thấy: "
        + ", ".join(damaged)
        + ". Hãy xóa các file này rồi soạn lại bản nháp."
    )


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
