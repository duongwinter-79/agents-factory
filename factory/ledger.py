from __future__ import annotations

import json
from pathlib import Path

from factory.clock import isoformat
from factory.hashutil import digest
from factory.textnorm import norm

SENT_DIR = "logs/sent"


def _create(path: Path, record: dict) -> bool:
    """Create once. The file system decides the winner when two jobs run at the same time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump({"at": isoformat(), **record}, handle, ensure_ascii=False, indent=2)
    except FileExistsError:
        return False
    return True


def draft_record(root: Path, draft_digest: str) -> Path:
    return root / SENT_DIR / f"draft-{draft_digest}.json"


def _inbound_record(root: Path, draft: dict) -> Path:
    message = draft.get("message_id") or norm(draft.get("inbound_text"))
    key = digest([draft.get("channel"), draft.get("thread_id"), draft.get("recipient"), message])
    return root / SENT_DIR / f"inbound-{key}.json"


def already_sent(root: Path, draft_digest: str) -> bool:
    return draft_record(root, draft_digest).exists()


def already_answered(root: Path, draft: dict) -> bool:
    return _inbound_record(root, draft).exists()


def claim_draft(root: Path, draft: dict, draft_digest: str) -> bool:
    record = {key: draft.get(key) for key in ("id", "recipient", "inbound_text", "body")}
    return _create(draft_record(root, draft_digest), record)


def claim_inbound(root: Path, draft: dict) -> bool:
    return _create(_inbound_record(root, draft), {"id": draft.get("id")})


def count_auto_slots(root: Path, day: str) -> int:
    return len(list((root / SENT_DIR).glob(f"auto-{day}-*.json")))


def take_auto_slot(root: Path, draft: dict, day: str, cap: int) -> bool:
    """One file per automatic reply, so parallel jobs cannot pass the daily cap."""
    return any(
        _create(root / SENT_DIR / f"auto-{day}-{number:04d}.json", {"id": draft.get("id")})
        for number in range(count_auto_slots(root, day) + 1, cap + 1)
    )


def claimed_drafts(root: Path) -> dict[str, str]:
    """{draft hash: id} for every send that was started."""
    return {
        path.stem.removeprefix("draft-"): str(sent_content(root, path.stem.removeprefix("draft-")).get("id") or "không rõ mã")
        for path in sorted((root / SENT_DIR).glob("draft-*.json"))
    }


def sent_content(root: Path, draft_digest: str) -> dict:
    try:
        data = json.loads(draft_record(root, draft_digest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
