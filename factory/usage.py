from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path

from factory.clock import isoformat, now, today_iso
from factory.paths import USAGE_FILE
from factory.state import Limits

SUGGEST_AFTER_ROUNDS = 3
# Nothing feeds record_run() yet: Claude Code sends the status line percentages, not tokens per run.
TOKENS_NOT_MEASURED = (
    "Trợ lý chưa đo được số token, nên khi đặt token_cap, mọi câu trả lời đều phải chờ bạn duyệt. "
    "Hãy dùng usage_percent_cap thay cho token_cap"
)
LOCK = threading.Lock()


def usage_path(root: Path) -> Path:
    return root / USAGE_FILE


def load_usage(root: Path) -> dict:
    path = usage_path(root)
    if not path.exists():
        return {"runs": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"runs": []}
    if not isinstance(data, dict):
        return {"runs": []}
    runs = data.get("runs")
    data["runs"] = [run for run in runs if isinstance(run, dict)] if isinstance(runs, list) else []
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
            run.update(_windows(rate_limits))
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


def _windows(rate_limits: dict) -> dict:
    """Read the shape Claude Code documents: rate_limits.five_hour.used_percentage, 0 to 100."""
    found: dict = {}
    for source, target in (("five_hour", "five_hour"), ("seven_day", "week")):
        window = rate_limits.get(source)
        if not isinstance(window, dict):
            continue
        percent = window.get("used_percentage")
        if isinstance(percent, (int, float)) and not isinstance(percent, bool):
            found[f"{target}_percent"] = percent
            if isinstance(window.get("resets_at"), (int, float)):
                found[f"{target}_resets_at"] = window["resets_at"]
    return found


def windows_from_event(info: object) -> dict:
    """The shape a running conversation reports: unifiedWindows.five_hour.utilization, 0 to 1."""
    given = info.get("unifiedWindows") if isinstance(info, dict) else None
    return {
        name: {"used_percentage": round(one["utilization"] * 100, 1), "resets_at": one.get("resetsAt")}
        for name, one in (given if isinstance(given, dict) else {}).items()
        if isinstance(one, dict) and isinstance(one.get("utilization"), (int, float))
    }


def windows_from_answer(limits: object) -> dict:
    """The shape Claude Code answers with when asked: five_hour.utilization, 0 to 100, and a date as text."""
    found = {}
    for name in ("five_hour", "seven_day"):
        one = limits.get(name) if isinstance(limits, dict) else None
        if not isinstance(one, dict) or not isinstance(one.get("utilization"), (int, float)):
            continue
        try:
            resets_at = datetime.fromisoformat(str(one.get("resets_at"))).timestamp()
        except ValueError:
            resets_at = None
        found[name] = {"used_percentage": one["utilization"], "resets_at": resets_at}
    return found


def record_windows(root: Path, payload: object) -> dict:
    """Keep only the latest reading. A status line reports often and has no token count per run."""
    rate_limits = payload.get("rate_limits") if isinstance(payload, dict) else None
    found = _windows(rate_limits) if isinstance(rate_limits, dict) else {}
    if found:
        with LOCK:  # several conversations may report at once
            data = load_usage(root)
            data["latest_windows"] = {"at": isoformat(), **found}
            save_usage(root, data)
    return found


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


def _current(reading: dict, window: str) -> float | None:
    """A window that has already reset says nothing about usage now."""
    resets_at = reading.get(f"{window}_resets_at")
    if resets_at is not None and resets_at <= now().timestamp():
        return None
    return reading.get(f"{window}_percent")


def latest_percents(root: Path) -> dict:
    data = load_usage(root)
    today = today_iso()
    readings = [run for run in data["runs"] if isinstance(run, dict)]
    latest = data.get("latest_windows")
    if isinstance(latest, dict):
        readings.append(latest)
    readings.sort(key=lambda reading: str(reading.get("at") or ""))
    result: dict = {"five_hour_percent": None, "week_percent": None}
    for reading in readings:
        for window in ("five_hour", "week"):
            if f"{window}_percent" in reading:
                result[f"{window}_percent"] = _current(reading, window)
    result["session_limit_hit"] = any(
        run.get("session_limit_hit") and run.get("date") == today for run in readings
    )
    return result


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
    if limits.token_cap is not None and not measured_rounds(root):
        return True, f"không đọc được mức sử dụng (usage not read). {TOKENS_NOT_MEASURED}"
    if limits.token_cap is not None:
        if tokens is None or unread:
            return True, "không đọc được mức sử dụng (usage not read)"
        if tokens >= limits.token_cap:
            return True, "đã chạm giới hạn token do chủ đặt"
    if limits.usage_percent_cap is not None:
        percent = percents.get("five_hour_percent")
        if percent is None:
            return True, "không đọc được mức sử dụng (usage not read)"
        if float(percent) >= limits.usage_percent_cap:
            return True, "đã chạm giới hạn mức sử dụng do chủ đặt"
    return False, None
