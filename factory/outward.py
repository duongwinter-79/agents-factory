"""Real actions in connected services: the owner confirms each one, and the kill switch stops them all."""

from __future__ import annotations

import re
from pathlib import Path

from factory.audit import append_event
from factory.state import load_state

# First word of tools that only look things up. Every other tool counts as an action, including unknown ones.
READ_VERBS = frozenset({"get", "list", "search", "read", "fetch", "find", "describe", "view"})
# The app names servers by id, not by name, so these are listed.
BRANDS = frozenset({"notion", "slack", "gmail", "google", "drive", "calendar", "jira", "hubspot", "asana", "meta"})
# Claude's own panels and browsers, which ask for permission themselves. Services that come with a plugin are not here: they act for real.
LOCAL_SERVERS = re.compile(
    r"^(?:ccd_|terminal$|visualize$|mcp-registry$|scheduled-tasks$|Claude_Browser$|claude-in-chrome$|computer-use$"
    r"|claude-code-remote$|remote-devices$)"
)
NAME_RE = re.compile(r"^mcp__(?P<server>.+?)__(?P<tool>.+)$")
TO_KEYS = ("to", "toRecipients", "cc", "ccRecipients", "bcc", "bccRecipients", "recipient", "recipients")


def parse(call: object) -> tuple[str, str] | None:
    match = NAME_RE.match(str(call.get("tool_name") or "")) if isinstance(call, dict) else None
    return (match.group("server"), match.group("tool")) if match else None


def is_action(server: str, tool: str) -> bool:
    if LOCAL_SERVERS.match(server):
        return False
    words = [one.lower() for one in re.split(r"[_\-]|(?<=[a-z])(?=[A-Z])", tool)]
    # Some services put their own name first, as in notion-search.
    if len(words) > 1 and (words[0] in BRANDS or words[0] in re.split(r"[_\-]", server.lower())):
        words = words[1:]
    return words[0] not in READ_VERBS


def _recipients(call: dict) -> str:
    given = call.get("tool_input") if isinstance(call.get("tool_input"), dict) else {}
    found: list[str] = []
    for key in TO_KEYS:
        value = given.get(key)
        found += [str(one) for one in value] if isinstance(value, list) else [str(value)] if value else []
    return ", ".join(dict.fromkeys(found))


def decide(root: Path, call: object) -> dict | None:
    """The answer to Claude Code before a tool runs. None leaves its normal permission rules in charge."""
    parsed = parse(call)
    if parsed is None:
        return {"permissionDecision": "deny", "permissionDecisionReason": "Không đọc được yêu cầu này, nên Trợ lý chặn lại."}
    server, tool = parsed
    if not is_action(server, tool):
        return None
    if load_state(root).kill_switch_on:
        return {
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Công tắc dừng gửi đang bật, nên mọi thao tác gửi hoặc thay đổi đều bị chặn. Chỉ chủ mới tắt được, bằng cách "
                "tự bấm “Cho phép gửi” ở trang Cài đặt của Sổ việc."
            ),
        }
    people = _recipients(call)
    reason = f"Đây là thao tác thật ({tool})" + (f", gửi đến {people}" if people else "") + ". Hãy đọc kỹ nội dung trước khi đồng ý."
    return {"permissionDecision": "ask", "permissionDecisionReason": reason}


def record(root: Path, call: object) -> None:
    parsed = parse(call)
    if parsed and is_action(*parsed):
        append_event(
            root,
            {"kind": "external_action", "source": parsed[0], "tool": parsed[1], "recipient": _recipients(call), "result": "done"},
        )
