"""The only place that writes to Facebook. The send gate calls it, after its checks and the owner's approval."""

from __future__ import annotations

from factory.lanes import is_public_post
from factory.messenger import CHANNELS
from factory.meta import MetaError
from factory.page import Page
from factory.textnorm import norm


def why_not_now(page: Page, draft: dict) -> str | None:
    """Looks once more at the conversation itself: minutes may have passed since the owner or the program read it."""
    if is_public_post(draft):
        return None
    if draft.get("channel") in CHANNELS:
        found = page.get(str(draft["thread_id"]), fields="messages.limit(5){id,created_time,from}")
        messages = (found.get("messages") or {}).get("data") or []
        newest = max(messages, key=lambda one: str(one.get("created_time")), default=None)
        if not newest:
            return "Không đọc lại được cuộc trò chuyện này trên Facebook."
        if (newest.get("from") or {}).get("id") == page.id:
            return "Page đã trả lời khách này rồi."
        return None if newest.get("id") == draft["message_id"] else "Khách vừa nhắn thêm. Hãy kiểm tra Page để đọc tin mới rồi trả lời."
    found = page.get(str(draft["message_id"]), fields="id,message,comments.limit(50){from}")
    if any((one.get("from") or {}).get("id") == page.id for one in (found.get("comments") or {}).get("data") or []):
        return "Page đã trả lời bình luận này rồi."
    return None if norm(found.get("message") or "") == norm(draft.get("original_text")) else "Khách vừa sửa bình luận này. Hãy kiểm tra Page để đọc lại."


def publish(page: Page, draft: dict, tag: str | None) -> str:
    """Sends exactly what was approved and returns Facebook's own id for it."""
    text = str(draft["body"])
    if is_public_post(draft):
        done = page.post(f"{page.id}/feed", message=text, link=draft.get("link"))
    elif draft.get("channel") in CHANNELS:
        kind = {"messaging_type": "MESSAGE_TAG", "tag": tag} if tag else {"messaging_type": "RESPONSE"}
        done = page.post(f"{page.id}/messages", recipient={"id": draft["recipient_id"]}, message={"text": text}, **kind)
    else:
        done = page.post(f"{draft['message_id']}/comments", message=text)
    sent = done.get("message_id") or done.get("id")
    if not sent:
        raise MetaError("Facebook không xác nhận đã nhận nội dung này.", refused=False)
    return str(sent)
