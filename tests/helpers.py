from __future__ import annotations

import json
import shutil
from pathlib import Path

from factory.hashutil import draft_hash
from factory.paths import REPO_ROOT

SAMPLE_DRAFT = json.loads(
    (REPO_ROOT / "samples" / "drafts" / "faq-hours.json").read_text(encoding="utf-8")
)
SAMPLE_KNOWLEDGE = REPO_ROOT / "samples" / "knowledge"
SAMPLE_STATE = REPO_ROOT / "samples" / "state"
SAMPLE_CONNECTORS = REPO_ROOT / "samples" / "connectors"


def make_root(tmp: Path, *, mode: str | None = "development", kill: str | None = "on") -> Path:
    root = tmp / "factory"
    shutil.copytree(SAMPLE_KNOWLEDGE, root / "knowledge")
    (root / "drafts").mkdir(parents=True)
    (root / "queue").mkdir()
    (root / "logs").mkdir()
    (root / "reports" / "daily").mkdir(parents=True)
    (root / "connectors").mkdir()
    shutil.copytree(SAMPLE_CONNECTORS, root / "connectors", dirs_exist_ok=True)
    if mode is not None or kill is not None:
        (root / "state").mkdir()
    if mode is not None:
        (root / "state" / "mode").write_text(mode + "\n", encoding="utf-8")
    if kill is not None:
        (root / "state" / "kill_switch").write_text(kill + "\n", encoding="utf-8")
    shutil.copy(SAMPLE_STATE / "limits.json", root / "state" / "limits.json") if (
        root / "state"
    ).exists() else None
    if (root / "state").exists():
        shutil.copy(SAMPLE_STATE / "lane_config.json", root / "state" / "lane_config.json")
    return root


def draft(**overrides) -> dict:
    item = json.loads(json.dumps(SAMPLE_DRAFT))
    item.update(overrides)
    return item


def owner_approval(item: dict) -> dict:
    return {
        "draft_id": item["id"],
        "draft_hash": draft_hash(item),
        "decision": "approve",
        "actor": "owner",
    }
