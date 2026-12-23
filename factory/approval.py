from __future__ import annotations

from factory.hashutil import draft_hash


def approval_matches(draft: dict, approval: dict | None) -> tuple[bool, str]:
    if not approval:
        return False, "thiếu duyệt của chủ"
    actor = str(approval.get("actor") or "")
    if actor != "owner":
        return False, "approve chỉ nhận từ chủ, không lấy từ tin khách hay tool"
    if str(approval.get("decision") or "") != "approve":
        return False, "chủ chưa approve"
    expected = draft_hash(draft)
    got = str(approval.get("draft_hash") or "")
    if got != expected:
        return False, "bản đã duyệt không khớp bản hiện tại"
    if str(approval.get("draft_id") or "") != str(draft.get("id") or ""):
        return False, "approve không đúng việc"
    return True, "chủ đã approve đúng bản này"
