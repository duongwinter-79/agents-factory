from __future__ import annotations

import json
from pathlib import Path

from factory.clock import isoformat, today_iso
from factory.paths import USAGE_FILE
from factory.state import Limits

SUGGEST_AFTER_ROUNDS = 3


def usage_path(root: Path) -> Path:
    return root / USAGE_FILE


def load_usage(root: Path) -> dict:
    path = usage_path(root)
    if not path.exists():
        return {"runs": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"runs": []}
    if not isinstance(data, dict):
        return {"runs": []}
    data.setdefault("runs", [])
    return data


def save_usage(root: Path, data: dict) -> None:
    path = usage_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record_run(root: Path, payload: dict | None) -> dict:
    data = load_usage(root)
    run: dict = {"at": isoformat(), "date": today_iso()}
    usage = None
    if isinstance(payload, dict):
        usage = payload.get("usage")
        rate_limits = payload.get("rate_limits") or {}
        if isinstance(rate_limits, dict):
            if "five_hour_percent" in rate_limits:
                run["five_hour_percent"] = rate_limits.get("five_hour_percent")
            if "week_percent" in rate_limits:
                run["week_percent"] = rate_limits.get("week_percent")
            if rate_limits.get("session_limit_hit"):
                run["session_limit_hit"] = True
    tokens = _tokens_from_usage(usage)
    if tokens is None:
        run["usage"] = "usage not read"
    else:
        run["tokens"] = tokens
        run["usage"] = tokens
    data["runs"].append(run)
    save_usage(root, data)
    return run


def _tokens_from_usage(usage: object) -> int | None:
    if not isinstance(usage, dict):
        return None
    total = 0
    found = False
    for key in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
        value = usage.get(key)
        if isinstance(value, (int, float)):
            total += int(value)
            found = True
    if "total_tokens" in usage and isinstance(usage["total_tokens"], (int, float)):
        return int(usage["total_tokens"])
    return total if found else None


def tokens_today(root: Path, day: str | None = None) -> tuple[int | None, bool]:
    """Return (token_sum or None, any_unread)."""
    day = day or today_iso()
    total = 0
    measured = False
    unread = False
    for run in load_usage(root).get("runs", []):
        if run.get("date") != day:
            continue
        if run.get("usage") == "usage not read":
            unread = True
            continue
        tokens = run.get("tokens")
        if isinstance(tokens, int):
            total += tokens
            measured = True
        else:
            unread = True
    if not measured:
        return None, unread or True
    return total, unread


def latest_percents(root: Path) -> dict:
    five = None
    week = None
    session_hit = False
    for run in load_usage(root).get("runs", []):
        if "five_hour_percent" in run:
            five = run.get("five_hour_percent")
        if "week_percent" in run:
            week = run.get("week_percent")
        if run.get("session_limit_hit"):
            session_hit = True
    return {
        "five_hour_percent": five,
        "week_percent": week,
        "session_limit_hit": session_hit,
    }


def measured_rounds(root: Path) -> list[int]:
    values: list[int] = []
    for run in load_usage(root).get("runs", []):
        tokens = run.get("tokens")
        if isinstance(tokens, int):
            values.append(tokens)
    return values


def suggest_cap(root: Path) -> int | None:
    rounds = measured_rounds(root)
    if len(rounds) < SUGGEST_AFTER_ROUNDS:
        return None
    peak = max(rounds)
    # Suggest a little above the highest measured round so the owner can set a cap.
    suggested = int(peak * 1.2)
    if suggested < peak:
        suggested = peak
    return suggested


def cap_blocks_auto(root: Path, limits: Limits) -> tuple[bool, str | None]:
    """Missing token cap never fail-closes the auto lane."""
    if limits.token_cap is None and limits.usage_percent_cap is None:
        return False, None
    tokens, unread = tokens_today(root)
    percents = latest_percents(root)
    if limits.token_cap is not None:
        if tokens is None or unread:
            return True, "usage not read"
        if tokens >= limits.token_cap:
            return True, "token cap đã chạm"
    if limits.usage_percent_cap is not None:
        percent = percents.get("five_hour_percent")
        if percent is None:
            return True, "usage not read"
        if float(percent) >= limits.usage_percent_cap:
            return True, "usage cap đã chạm"
    return False, None
