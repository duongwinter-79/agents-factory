"""Folders and default settings on the owner's machine. Example shop data stays in samples/."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from factory.language import default_style
from factory.paths import REPO_ROOT

LOCAL_DIRS = (
    "knowledge",
    "language",
    "state",
    "connectors",
    "queue",
    "queue/approvals",
    "drafts",
    "logs",
    "reports/daily",
    "reports/ads",
    "ads",
)


def _copy_file_if_missing(src: Path, dest: Path) -> None:
    if dest.exists() or not src.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def _write_if_missing(path: Path, text: str) -> None:
    if not path.is_file():
        path.write_text(text, encoding="utf-8")


def ensure_local_skeleton(root: Path, repo: Path | None = None) -> list[str]:
    """Create what is missing and never touch what is there."""
    samples = (repo or REPO_ROOT) / "samples"
    created: list[str] = []
    for relative in LOCAL_DIRS:
        path = root / relative
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created.append(relative + "/")
    for name in ("mode", "kill_switch", "limits.json", "lane_config.json"):
        _copy_file_if_missing(samples / "state" / name, root / "state" / name)
    for name in ("facebook.json", "ads.json"):
        _copy_file_if_missing(samples / "connectors" / name, root / "connectors" / name)
    _write_if_missing(root / "language" / "style.json", json.dumps(default_style(), ensure_ascii=False, indent=2) + "\n")
    _write_if_missing(root / "language" / "corrections.jsonl", "")
    _write_if_missing(root / "state" / "mode", "development\n")
    _write_if_missing(root / "state" / "kill_switch", "on\n")
    return created
