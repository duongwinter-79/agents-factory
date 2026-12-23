from __future__ import annotations

from pathlib import Path

from factory.send_gate import SendResult, attempt_send


def supervised_reply(root: Path, draft: dict) -> SendResult:
    """Facebook reply. Fake send only; development has no auto lane, so it needs the owner's approval."""
    return attempt_send(root, draft, tool="reply")


def supervised_post(root: Path, draft: dict) -> SendResult:
    """Public Facebook post stays on the owner lane. Fake publish only."""
    return attempt_send(root, draft, tool="publish_post")
