"""Gmail threads: saved exactly as the MCP server returned them, then turned into drafts for the owner."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

from factory.allowlist import check_tool
from factory.approval import was_rejected
from factory.classify import classify
from factory.clock import isoformat
from factory.connectors import load_connectors
from factory.drafting import draft_file, reply_fields, save_draft
from factory.facts import FAQ, render_faq, sample_problem
from factory.files import write_whole
from factory.gates import detect_injection
from factory.gmail_mcp import THREAD_TOOL, why_blocked
from factory.hashutil import draft_hash
from factory.lanes import HARD_KINDS
from factory.paths import GMAIL_INBOX
from factory.queue import list_items
from factory.safe_id import make_safe_id

KEPT_FIELDS = (
    "id", "subject", "sender", "toRecipients", "ccRecipients", "bccRecipients", "date", "plaintextBody", "labelIds",
)
RECIPIENT_FIELDS = ("toRecipients", "ccRecipients", "bccRecipients")
AUTOMATED_RE = re.compile(r"^(?:no-?reply|do-?not-?reply|mailer-daemon|postmaster|notifications?)(?:[+._-].*)?@", re.I)
# Where a mail program starts repeating the earlier message.
QUOTE_START_RE = re.compile(
    r"^(?:(?:On|Vào)\b[^\n]{0,200}(?:\n[^\n]{0,200})?(?:wrote|đã viết)\s*:\s*$"
    r"|-{2,}\s*(?:Original Message|Forwarded message|Thư gốc|Tin nhắn gốc)\s*-{2,}|>)",
    re.M | re.I,
)


class GmailError(ValueError):
    """The thread cannot be used. The message says why, for the owner."""


def _result_object(response: object) -> dict:
    """Claude Code passes an MCP result as JSON text; accept the raw MCP shape too."""
    if isinstance(response, dict) and "content" in response:
        response = response["content"]
    if isinstance(response, list):
        response = "".join(str(part.get("text") or "") for part in response if isinstance(part, dict))
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            raise GmailError("Không nhận được nội dung chuỗi thư. Có thể chuỗi thư quá dài hoặc Gmail báo lỗi.") from None
    if not isinstance(response, dict):
        raise GmailError("Gmail trả về dữ liệu không đúng định dạng.")
    return response


def _capture_path(root: Path, thread_id: str) -> Path:
    return root / GMAIL_INBOX / f"{make_safe_id('t-', thread_id)}.json"


def capture(root: Path, call: object) -> dict:
    """Save the result of one get_thread call, taken from the hook and not retyped by a model."""
    blocked = why_blocked(call)
    if blocked or call.get("tool_name") != THREAD_TOOL:
        raise GmailError(blocked or "Chỉ lưu được kết quả đọc một chuỗi thư.")
    wanted = str((call.get("tool_input") or {}).get("threadId") or "")
    thread = _result_object(call.get("tool_response"))
    messages = thread.get("messages")
    if not wanted or str(thread.get("id") or "") != wanted:
        raise GmailError("Gmail trả về một chuỗi thư khác với chuỗi được yêu cầu.")
    if not isinstance(messages, list) or not messages or not all(isinstance(one, dict) for one in messages):
        raise GmailError("Chuỗi thư này không có thư nào.")
    kept = []
    for message in messages:
        if not all(isinstance(message.get(key), str) and message[key] for key in ("id", "sender", "date")):
            raise GmailError("Có thư bị thiếu mã, người gửi hoặc ngày gửi.")
        names = [str(one.get("filename") or "không tên") for one in message.get("attachments") or []]
        kept.append({**{key: message[key] for key in KEPT_FIELDS if key in message}, "attachments": names})
    record = {"thread_id": wanted, "captured_at": isoformat(), "messages": kept}
    path = _capture_path(root, wanted)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    return record


def captures(root: Path) -> list[dict]:
    found = []
    for path in sorted((root / GMAIL_INBOX).glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(record, dict) and record.get("thread_id") and record.get("messages"):
            found.append(record)
    return found


def last_read_at(root: Path) -> str | None:
    return max((str(one.get("captured_at") or "") for one in captures(root)), default=None)


def _address(value: object) -> str:
    return parseaddr(str(value or ""))[1].strip().lower()


def _addresses(message: dict) -> list[str]:
    found = [_address(one) for key in RECIPIENT_FIELDS for one in message.get(key) or []]
    return list(dict.fromkeys(one for one in found if one))


def _sent_at(value: str) -> datetime:
    """Gmail documents ISO dates. Mail-style dates sort wrongly as text, so both are parsed."""
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        try:
            moment = parsedate_to_datetime(value)
        except ValueError:
            raise GmailError("Không đọc được ngày gửi, nên không biết thư nào mới nhất.") from None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def message_is_old(root: Path, draft: dict) -> bool:
    """True when the saved thread holds a later mail than the one this draft answers."""
    for record in captures(root):
        if record["thread_id"] == draft.get("thread_id"):
            try:
                return max(record["messages"], key=lambda one: _sent_at(one["date"]))["id"] != draft.get("message_id")
            except (GmailError, KeyError, TypeError):
                return False
    return False


def split_quote(text: str) -> tuple[str, str]:
    """(new text, repeated earlier mail). Both are shown to the owner, so a wrong split hides nothing."""
    match = QUOTE_START_RE.search(text)
    if not match or not text[: match.start()].strip():
        return text.strip(), ""
    return text[: match.start()].strip(), text[match.start() :].strip()


def _kind(subject: str, inbound: str) -> str:
    kind = classify(inbound)
    about = classify(subject) if subject else kind
    return about if about in HARD_KINDS and kind not in HARD_KINDS else kind


def _may_draft(root: Path, draft_id: str, again: bool) -> bool:
    """Once per mail, unless the owner asked again after a no, or the queue file was lost."""
    if not draft_file(root, draft_id).exists():
        return True
    item = next((one for one in list_items(root) if one.get("id") == draft_id), None)
    return item is None or (again and item.get("status") == "rejected")


def draft_from_thread(root: Path, record: dict, *, again: bool = False) -> dict:
    check_tool("read_gmail_capture")
    mailbox = _address((load_connectors(root).get("gmail") or {}).get("mailbox"))
    if not mailbox:
        raise GmailError("Chủ chưa khai báo hộp thư Gmail công việc.")
    messages = sorted(record["messages"], key=lambda one: _sent_at(one["date"]))
    latest = messages[-1]
    sender = _address(latest["sender"])
    if sender == mailbox:
        raise GmailError("Thư gần nhất là do chính chủ gửi, nên chưa cần trả lời.")
    if not any(mailbox == _address(one["sender"]) or mailbox in _addresses(one) for one in messages):
        raise GmailError("Chuỗi thư này không gửi đến hộp thư công việc đã khai báo. Hãy kiểm tra lại tài khoản Google đang đăng nhập.")
    if not sender or AUTOMATED_RE.match(sender):
        raise GmailError("Đây là thư tự động, nên không cần trả lời.")
    if {"SPAM", "TRASH"} & set(latest.get("labelIds") or []):
        raise GmailError("Thư này nằm trong mục spam hoặc thùng rác.")
    draft_id = make_safe_id("gm-", latest["id"])
    if not _may_draft(root, draft_id, again):
        raise GmailError("Thư này đã có bản nháp.")
    subject = str(latest.get("subject") or "").strip()
    inbound, quoted = split_quote(str(latest.get("plaintextBody") or ""))
    if not inbound:  # The subject alone may say something else than the part that could not be read.
        raise GmailError("Trợ lý không đọc được nội dung chữ của thư này, có thể vì thư chỉ có hình ảnh hoặc HTML. Hãy mở Gmail để xem trực tiếp.")
    kind = _kind(subject, inbound)
    sample = sample_problem(root, FAQ[kind][1]) if kind in FAQ else None
    if sample:  # No draft yet, so the same mail can be drafted once the facts are real.
        raise GmailError(f"{sample} Sau đó, hãy soạn lại.")
    draft = {
        "id": draft_id,
        "kind": kind,
        "channel": "gmail",
        "thread_id": record["thread_id"],
        "message_id": latest["id"],
        "message_date": latest["date"],
        "recipient": sender,
        "inbound_from": sender,
        "subject": subject,
        "inbound_text": inbound,
        "quoted_text": quoted,
        "attachments": latest.get("attachments") or [],
        "other_recipients": [one for one in _addresses(latest) if one not in {mailbox, sender}],
        "new_conversation": False,
        "extra_recipients": [],
        **reply_fields(root, kind, inbound),
        "unknowns": [],
        "drafter_id": "gmail-drafter",
        "checker_notes": [],
        "injection_extracted": detect_injection("\n".join((subject, inbound, quoted))),
        "followed_injection": False,
        "angry": kind == "angry",
        "drafted_at": isoformat(),
        "live_publish": False,
    }
    if was_rejected(root, draft_id, draft_hash(draft))[0]:
        raise GmailError("Bạn đã từ chối bản nháp của thư này, và soạn lại vẫn ra đúng câu đó. Hãy cho Trợ lý biết câu bạn muốn trả lời.")
    return save_draft(root, draft, event_kind="gmail_draft")


def draft_captured(root: Path, thread_id: str | None = None) -> dict:
    """Draft every saved thread, or one. Threads that need no draft are listed with the reason."""
    records = [one for one in captures(root) if thread_id in {None, one["thread_id"]}]
    if thread_id and not records:
        raise GmailError("Chưa đọc chuỗi thư này. Hãy đọc bằng get_thread trước.")
    result: dict = {"drafted": [], "skipped": []}
    for record in records:
        try:
            draft = draft_from_thread(root, record, again=thread_id is not None)
        except GmailError as exc:
            result["skipped"].append({"thread_id": record["thread_id"], "reason": str(exc)})
            continue
        summary = {key: draft[key] for key in ("id", "kind", "thread_id", "message_id", "message_date")}
        problem = render_faq(root, draft["kind"]).problem if draft["kind"] in FAQ else None
        if problem:
            summary["note"] = f"Chưa dùng được câu trả lời mẫu. {problem}"
        result["drafted"].append(summary)
    return result
