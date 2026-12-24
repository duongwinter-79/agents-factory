from __future__ import annotations

import json
import shutil
from pathlib import Path

from factory.ads import analyze_and_write
from factory.clock import today_iso
from factory.paths import SAMPLES
from factory.queue import write_item
from factory.usage import save_usage


def samples_dir(root: Path) -> Path:
    return root / SAMPLES


def load_sample_draft(root: Path, name: str) -> dict:
    path = samples_dir(root) / "drafts" / name
    return json.loads(path.read_text(encoding="utf-8"))


def sample_run_root(root: Path) -> Path:
    return root / "reports" / "sample-run"


def seed_from_samples(root: Path) -> Path:
    """Build a separate root for the sample report. The owner's own logs and queue are never touched."""
    src = samples_dir(root)
    root = sample_run_root(root)
    queue_src = src / "queue"
    if queue_src.exists():
        for path in queue_src.glob("*.json"):
            item = json.loads(path.read_text(encoding="utf-8"))
            write_item(root, item)
    audit_src = src / "audit.jsonl"
    if audit_src.is_file():
        dest = root / "logs" / "audit.jsonl"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(audit_src, dest)
    usage_src = src / "usage.json"
    if usage_src.is_file():
        data = json.loads(usage_src.read_text(encoding="utf-8"))
        day = today_iso()
        for run in data.get("runs", []):
            run["date"] = day
        save_usage(root, data)
    ads_csv = src / "ads" / "meta-ads-manager.csv"
    if ads_csv.is_file():
        analyze_and_write(root, ads_csv)
    return root
