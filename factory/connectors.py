from __future__ import annotations

import json
from pathlib import Path

from factory.paths import CONNECTORS


def load_connectors(root: Path) -> dict:
    folder = root / CONNECTORS
    result = {
        "gmail": {"status": "unconfirmed", "mailbox": None},
        "facebook": {"status": "not_connected"},
        "ads": {"status": "not_connected", "platform": "meta"},
    }
    if not folder.exists():
        return result
    for name in ("gmail", "facebook", "ads"):
        path = folder / f"{name}.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            result[name] = {"status": "error"}
            continue
        if isinstance(data, dict):
            data.pop("token", None)
            data.pop("access_token", None)
            result[name] = data
    return result
