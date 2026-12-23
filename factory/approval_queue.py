from __future__ import annotations

import json
from pathlib import Path

from factory.audit import append_event
from factory.clock import isoformat
from factory.hashutil import draft_hash
from factory.queue import is_overdue, list_items, write_item

APPROVALS = "queue/approvals"


def waiting_items(root: Path) -> list[dict]:
    items = []
    for item in list_items(root):
        if item.get("status") in {None, "waiting_owner", "check_failed"}:
            items.append(item)
    return items


def render_queue(root: Path) -> str:
    items = waiting_items(root)
    lines = ["# Hàng chờ chủ", ""]
    if not items:
        lines.append("- Không có việc chờ.")
        lines.append("")
        return "\n".join(lines)
    for item in items:
        mark = " — quá hạn" if is_overdue(item) else ""
        lines.append(
            f"- {item.get('id')}: {item.get('kind', '')} / {item.get('status', 'waiting_owner')}{mark}"
        )
        draft_path = item.get("draft_path")
        if draft_path:
            lines.append(f"  nháp: {draft_path}")
    lines += [
        "",
        "Ghi quyết định một việc:",
        '`python3 -m factory decide <id> --yes --actor owner`',
        '`python3 -m factory decide <id> --no --actor owner`',
        "",
    ]
    return "\n".join(lines)


def _load_draft_for(root: Path, item: dict) -> dict | None:
    draft_path = item.get("draft_path")
    candidates = []
    if draft_path:
        candidates.append(root / str(draft_path))
    candidates.append(root / "drafts" / f"{item.get('id')}.json")
    for path in candidates:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict):
                return data
    return None


def record_decision(root: Path, item_id: str, *, approve: bool, actor: str) -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy được duyệt hoặc từ chối.")
    items = {str(item.get("id")): item for item in list_items(root)}
    item = items.get(item_id)
    if not item:
        raise FileNotFoundError(f"Không thấy việc {item_id} trong queue.")
    draft = _load_draft_for(root, item)
    decision = "approve" if approve else "reject"
    record = {
        "draft_id": item_id,
        "decision": decision,
        "actor": "owner",
        "at": isoformat(),
    }
    if draft:
        record["draft_hash"] = draft_hash(draft)
    folder = root / APPROVALS
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{item_id}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    item["status"] = "approved" if approve else "rejected"
    item["owner_decision"] = decision
    item["decided_at"] = record["at"]
    write_item(root, item)
    append_event(
        root,
        {
            "kind": "owner_decision",
            "id": item_id,
            "decision": decision,
            "actor": "owner",
            "draft_hash": record.get("draft_hash"),
            "result": decision,
        },
    )
    record["approval_path"] = str(path)
    return record
