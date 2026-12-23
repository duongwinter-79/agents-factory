from __future__ import annotations

import hashlib
import json


SEND_FIELDS = (
    "id",
    "kind",
    "channel",
    "thread_id",
    "recipient",
    "inbound_from",
    "body",
    "template_id",
)


def draft_hash(draft: dict) -> str:
    payload = {key: draft.get(key) for key in SEND_FIELDS}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
