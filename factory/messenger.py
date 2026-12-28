"""How long a Page may answer on Messenger.

Meta: 24 hours after the customer's last message for any reply, then up to 7 days for a reply a person sends,
marked with the Human Agent tag. Meta must approve the app for that tag, and forbids it for automatic messages.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from factory.clock import now, parse_time
from factory.connectors import load_connectors

CHANNELS = frozenset({"facebook_messenger", "messenger"})
STANDARD_WINDOW = timedelta(hours=24)
HUMAN_AGENT_WINDOW = timedelta(days=7)
HUMAN_AGENT = "HUMAN_AGENT"
CLOCK_SLACK = timedelta(minutes=5)


def human_agent_approved(root: Path) -> bool:
    return (load_connectors(root).get("facebook") or {}).get("human_agent_approved") is True


def reply_window(root: Path, draft: dict) -> tuple[bool, str | None, str]:
    """(may reply now, tag the reply needs, reason). Measured when asked: a note made while drafting goes stale."""
    noted = draft.get("channel_window_open")
    if noted not in {True, False}:
        return False, None, "Chưa rõ còn thời hạn trả lời trên Messenger hay không."
    sent = parse_time(draft.get("message_at"))
    # Without the customer's own time, drafting time is the best guess. It is too late a time to stretch to 7 days.
    since = sent if draft.get("message_at") else parse_time(draft.get("drafted_at"))
    if since is None or since > now() + CLOCK_SLACK:
        return False, None, "Chưa rõ khách nhắn lúc nào, nên không biết còn thời hạn trả lời trên Messenger hay không."
    age = now() - since
    if noted and age <= STANDARD_WINDOW:
        return True, None, "Vẫn còn thời hạn trả lời trên Messenger."
    closed = "Đã quá 24 giờ, hết thời hạn trả lời thông thường trên Messenger"
    if not human_agent_approved(root):
        return False, None, f"{closed}. Muốn trả lời đến hết 7 ngày, ứng dụng của bạn cần được Meta duyệt quyền Human Agent."
    if sent is None:
        return False, None, f"{closed}. Để trả lời đến hết 7 ngày, hãy ghi rõ khách nhắn lúc nào ở dòng “Thời gian”."
    if age > HUMAN_AGENT_WINDOW:
        return False, None, "Đã quá 7 ngày từ tin nhắn cuối của khách, nên không trả lời được trên Messenger nữa."
    return True, HUMAN_AGENT, f"{closed}, nhưng bạn vẫn tự duyệt và trả lời được đến hết 7 ngày (Human Agent)."


def message_tag(root: Path, draft: dict) -> str | None:
    return reply_window(root, draft)[1] if draft.get("channel") in CHANNELS else None
