from __future__ import annotations

import hashlib
import json

# Everything else in a draft is part of what the owner approves, including fields added later.
NOT_CONTENT = frozenset(
    {
        "_path", "angry", "channel_window_open", "checker_id", "checker_notes", "checker_pass",
        "decided_at", "draft_path", "drafted_at", "drafter_id", "failed_gates", "gates",
        "gates_passed", "lane", "live_publish", "owner_decision", "queued_at", "send_problem", "source_file", "status",
    }
)


def digest(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def draft_hash(draft: dict) -> str:
    return digest(
        {key: value for key, value in draft.items() if key not in NOT_CONTENT and value is not None}
    )
