from __future__ import annotations

import json
import shutil
from pathlib import Path

from factory import replies, reply_edits
from factory.approval_queue import record_decision
from factory.audit import append_event
from factory.clock import isoformat
from factory.hashutil import draft_hash
from factory.paths import REPO_ROOT
from factory.promote import seen_by_owner
from factory.queue import write_item
from factory.received import record_message

SAMPLE_DRAFT = json.loads(
    (REPO_ROOT / "samples" / "drafts" / "faq-hours.json").read_text(encoding="utf-8")
)
SAMPLE_KNOWLEDGE = REPO_ROOT / "samples" / "knowledge"
FACT_NAMES = ("hours.md", "prices.md", "address.md")
SAMPLE_STATE = REPO_ROOT / "samples" / "state"
SAMPLE_CONNECTORS = REPO_ROOT / "samples" / "connectors"


def make_root(tmp: Path, *, mode: str | None = "development", kill: str | None = "on", sample_facts: bool = False) -> Path:
    root = tmp / "factory"
    shutil.copytree(SAMPLE_KNOWLEDGE, root / "knowledge")
    if not sample_facts:
        for name in FACT_NAMES:  # Same facts, but no longer marked as the example shop's.
            path = root / "knowledge" / name
            path.write_text(path.read_text(encoding="utf-8").replace(" (mẫu)", ""), encoding="utf-8")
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
    record_message(root, SAMPLE_DRAFT)
    return root


def draft(**overrides) -> dict:
    item = {**json.loads(json.dumps(SAMPLE_DRAFT)), "drafted_at": isoformat()}
    item.update(overrides)
    return item


def approve(root: Path, item: dict) -> dict:
    """Queue a draft and approve exactly that draft, as the owner does in the terminal."""
    write_item(root, {**item, "status": "waiting_owner"})
    return record_decision(root, item["id"], approve=True, actor="owner", seen_hash=draft_hash(item))


def own_knowledge(root: Path) -> None:
    """Replace the example shop's facts, as an owner must before promotion."""
    for name, text in {
        "hours.md": "# Giờ\n\n- Mỗi ngày: 09:00–18:00\n",
        "prices.md": "# Giá\n\n- Gói một: 300.000 đồng\n",
        "address.md": "# Địa chỉ\n\n- Địa chỉ: 5 Lê Lợi, Huế\n",
    }.items():
        (root / "knowledge" / name).write_text(text, encoding="utf-8")


QUESTION = "Shop có giao hàng tận nơi không?"
ANSWER = "Shop có giao tận nơi, phí 30.000đ trong nội thành nhé bạn."


def saved(root: Path, number: int = 1, received: bool = True, seen: bool = True, **overrides) -> dict:
    """A draft carrying a reply the owner wrote and, unless told otherwise, already approved once."""
    if not replies.load(root)[0]:
        reply_edits.save(root, QUESTION, ANSWER)
    own = replies.load(root)[0][0]
    if seen and not seen_by_owner(root, own.version):
        gates = {f"A{n}": {"passed": True} for n in range(1, 8)}
        append_event(root, {"kind": "send", "id": "seen", "lane": "owner", "owner_decision": "approve", "result": "sent_fake", "template_version": own.version, "gates": gates})
    item = draft(
        id=f"saved-{number}", kind=replies.OWN_REPLY, thread_id=f"thread-saved-{number}", inbound_text=QUESTION,
        body=own.text, claims=[], sources=[replies.OWN_SOURCE], template_id=own.template_id,
    )
    item.update(overrides)
    if received:
        record_message(root, item)
    return item
