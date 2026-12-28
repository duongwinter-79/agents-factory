from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from factory.paths import (
    KILL_SWITCH_FILE,
    LANE_CONFIG_FILE,
    LIMITS_FILE,
    MODE_FILE,
)

DEFAULT_MODE = "development"
DEFAULT_AUTO_REPLY_CAP = 30
AUTO_TYPES = ("faq_hours", "faq_price", "faq_address")
OWNER_ACTORS = frozenset({"owner"})


@dataclass(frozen=True)
class Limits:
    auto_reply_daily_cap: int
    token_cap: int | None
    usage_percent_cap: float | None
    error: str | None = None
    missing: bool = False


@dataclass(frozen=True)
class LaneConfig:
    auto_types: tuple[str, ...]
    public_posts_require_owner: bool
    error: str | None = None


@dataclass(frozen=True)
class FactoryState:
    mode: str
    kill_switch_on: bool
    limits: Limits
    lane_config: LaneConfig
    mode_missing: bool
    kill_switch_missing: bool
    state_dir_missing: bool

    @property
    def config_error(self) -> str | None:
        return self.limits.error or self.lane_config.error


def _read_text(path: Path) -> str | None:
    try:
        # Notepad may add a byte-order mark; PowerShell may write UTF-16, which is refused.
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None


def load_mode(root: Path) -> tuple[str, bool]:
    path = root / MODE_FILE
    raw = _read_text(path)
    if raw is None:
        return DEFAULT_MODE, True
    value = raw.strip().lower()
    if value in {"development", "production"}:
        return value, False
    return DEFAULT_MODE, False


def load_kill_switch(root: Path) -> tuple[bool, bool]:
    """Return (kill_switch_on, missing). Missing or unreadable means on."""
    path = root / KILL_SWITCH_FILE
    raw = _read_text(path)
    if raw is None:
        return True, True
    value = raw.strip().lower()
    if value in {"off", "0", "false", "tat", "tắt"}:
        return False, False
    return True, False


def _read_json(path: Path) -> tuple[dict, str | None]:
    """A missing file is not an error. A file that is there but unusable is."""
    if not path.exists():
        return {}, None
    raw = _read_text(path)
    try:
        parsed = json.loads(raw) if raw is not None else None
    except json.JSONDecodeError:
        parsed = None
    if not isinstance(parsed, dict):
        return {}, f"không đọc được file {path.name}"
    return parsed, None


def limits_note(limits: Limits) -> str | None:
    """A missing file is allowed, but a limit the owner once set there is gone, so say it."""
    if not limits.missing:
        return None
    return (
        f"Không có file {LIMITS_FILE}, nên Trợ lý đang dùng mức mặc định: {DEFAULT_AUTO_REPLY_CAP} câu trả lời tự động mỗi ngày, "
        "không giới hạn token/usage. Nếu bạn từng đặt giới hạn, hãy đặt lại."
    )


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def load_limits(root: Path) -> Limits:
    data, error = _read_json(root / LIMITS_FILE)
    cap = data.get("auto_reply_daily_cap", DEFAULT_AUTO_REPLY_CAP)
    if not isinstance(cap, int) or isinstance(cap, bool) or cap < 0:
        error = error or "limits.json: auto_reply_daily_cap phải là số nguyên, từ 0 trở lên"
    token_cap = data.get("token_cap")
    if token_cap is not None and (not isinstance(token_cap, int) or isinstance(token_cap, bool) or token_cap < 0):
        error = error or "limits.json: token_cap phải là số nguyên từ 0 trở lên, hoặc null"
    usage_cap = data.get("usage_percent_cap")
    if usage_cap is not None and not (_is_number(usage_cap) and 0 <= usage_cap <= 100):
        error = error or "limits.json: usage_percent_cap phải là số từ 0 đến 100, hoặc null"
    if error:
        return Limits(0, None, None, error)
    return Limits(cap, token_cap, usage_cap, missing=not (root / LIMITS_FILE).exists())


def load_lane_config(root: Path) -> LaneConfig:
    """Only what the owner listed may send by itself. Missing or unreadable means nothing may."""
    data, error = _read_json(root / LANE_CONFIG_FILE)
    types = data.get("auto_types", [])
    if not isinstance(types, list):
        types, error = [], error or "lane_config.json: auto_types phải là một danh sách"
    unknown = [str(item) for item in types if item not in AUTO_TYPES]
    if unknown:
        error = error or "lane_config.json: có loại việc không được phép trả lời tự động: " + ", ".join(unknown)
    if error:
        types = []
    return LaneConfig(tuple(types), data.get("public_posts_require_owner") is not False, error)


def load_state(root: Path) -> FactoryState:
    state_dir_missing = not (root / "state").exists()
    mode, mode_missing = load_mode(root)
    kill_on, kill_missing = load_kill_switch(root)
    if state_dir_missing:
        mode = DEFAULT_MODE
        kill_on = True
        mode_missing = True
        kill_missing = True
    return FactoryState(
        mode=mode,
        kill_switch_on=kill_on,
        limits=load_limits(root),
        lane_config=load_lane_config(root),
        mode_missing=mode_missing,
        kill_switch_missing=kill_missing,
        state_dir_missing=state_dir_missing,
    )


def write_owner_state(root: Path, relative: str, content: str, actor: str) -> None:
    if actor not in OWNER_ACTORS:
        raise PermissionError("Chỉ chủ máy mới được sửa các file trong state/.")
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
