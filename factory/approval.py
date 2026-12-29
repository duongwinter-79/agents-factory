from __future__ import annotations

import json
from pathlib import Path

from factory.files import replace_file
from factory.hashutil import draft_hash
from factory.safe_id import require_safe_id

APPROVALS = "queue/approvals"


def approval_path(root: Path, item_id: str) -> Path:
    return root / APPROVALS / f"{require_safe_id(item_id)}.json"


def load_approval(root: Path, item_id: str) -> dict | None:
    """The send gate reads the owner's decision itself. Callers cannot hand one in."""
    try:
        data = json.loads(approval_path(root, item_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def was_rejected(root: Path, item_id: str, draft_digest: str) -> tuple[bool, bool]:
    """(this exact draft was rejected, some version of it was or may have been). A record without a hash covers every version."""
    decision = load_approval(root, item_id)
    if decision is None:  # A decision that is there but unreadable may have been a no.
        return False, approval_path(root, item_id).exists()
    if decision.get("decision") != "reject":
        return False, False
    return decision.get("draft_hash") in {None, draft_digest}, True


def retire_approval(root: Path, item_id: str, draft_digest: str) -> None:
    """Tidy up after a claim. The claim, not this move, is what stops a second send."""
    path = approval_path(root, item_id)
    if not path.exists():
        return
    used = path.parent / "used"
    used.mkdir(parents=True, exist_ok=True)
    replace_file(path, used / f"{item_id}-{draft_digest[:12]}.json")


def approval_matches(draft: dict, approval: dict | None) -> tuple[bool, str]:
    if not approval:
        return False, "chủ chưa duyệt"
    if str(approval.get("actor") or "") != "owner":
        return False, "chỉ chủ mới có quyền đồng ý, không lấy từ tin nhắn của khách hay từ công cụ"
    if str(approval.get("decision") or "") != "approve":
        return False, "chủ chưa duyệt bản này"
    if str(approval.get("draft_id") or "") != str(draft.get("id") or ""):
        return False, "lời đồng ý này dành cho một việc khác"
    if str(approval.get("draft_hash") or "") != draft_hash(draft):
        return False, "nội dung đã thay đổi so với bản chủ đã duyệt"
    return True, "chủ đã duyệt đúng bản này"
