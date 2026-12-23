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
DEFAULT_AUTO_TYPES = ("faq_hours", "faq_price", "faq_address")
OWNER_ACTORS = frozenset({"owner"})


@dataclass(frozen=True)
class Limits:
    auto_reply_daily_cap: int
    token_cap: int | None
    usage_percent_cap: float | None


@dataclass(frozen=True)
class LaneConfig:
    auto_types: tuple[str, ...]
    public_posts_require_owner: bool


@dataclass(frozen=True)
class FactoryState:
    mode: str
    kill_switch_on: bool
    limits: Limits
    lane_config: LaneConfig
    mode_missing: bool
    kill_switch_missing: bool
    state_dir_missing: bool


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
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


def load_limits(root: Path) -> Limits:
    path = root / LIMITS_FILE
    raw = _read_text(path)
    data: dict = {}
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                data = parsed
        except json.JSONDecodeError:
            data = {}
    cap = data.get("auto_reply_daily_cap", DEFAULT_AUTO_REPLY_CAP)
    try:
        auto_cap = int(cap)
    except (TypeError, ValueError):
        auto_cap = DEFAULT_AUTO_REPLY_CAP
    token_cap = data.get("token_cap", None)
    if token_cap is not None:
        try:
            token_cap = int(token_cap)
        except (TypeError, ValueError):
            token_cap = None
    usage_cap = data.get("usage_percent_cap", None)
    if usage_cap is not None:
        try:
            usage_cap = float(usage_cap)
        except (TypeError, ValueError):
            usage_cap = None
    return Limits(
        auto_reply_daily_cap=auto_cap,
        token_cap=token_cap,
        usage_percent_cap=usage_cap,
    )


def load_lane_config(root: Path) -> LaneConfig:
    path = root / LANE_CONFIG_FILE
    raw = _read_text(path)
    data: dict = {}
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                data = parsed
        except json.JSONDecodeError:
            data = {}
    types = data.get("auto_types", list(DEFAULT_AUTO_TYPES))
    if not isinstance(types, list) or not types:
        types = list(DEFAULT_AUTO_TYPES)
    auto_types = tuple(str(item) for item in types)
    public_posts = bool(data.get("public_posts_require_owner", True))
    return LaneConfig(
        auto_types=auto_types,
        public_posts_require_owner=public_posts,
    )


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
        raise PermissionError("Chỉ chủ máy được sửa file state.")
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
