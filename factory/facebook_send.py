from __future__ import annotations

from pathlib import Path

from factory.send_gate import SendResult, attempt_send
from factory.state import load_state


def supervised_reply(
    root: Path,
    draft: dict,
    *,
    approval: dict | None = None,
) -> SendResult:
    """Development Facebook reply: fake send only, owner approval required."""
    state = load_state(root)
    result = attempt_send(
        root,
        draft,
        approval=approval,
        tool="reply",
    )
    if state.mode == "development" and result.allowed and result.lane != "owner":
        return SendResult(
            False,
            "refused",
            "development không có lane auto",
            "owner",
            gates=result.gates,
        )
    return result


def supervised_post(
    root: Path,
    draft: dict,
    *,
    approval: dict | None = None,
) -> SendResult:
    """Public Facebook post stays on the owner lane. Fake publish only."""
    return attempt_send(
        root,
        draft,
        approval=approval,
        tool="publish_post",
    )
