from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from factory.approval import approval_path
from factory.audit import append_event
from factory.clock import isoformat
from factory.files import write_whole
from factory.gates import GateResult, gates_as_dict, gates_passed, run_gates
from factory.gmail import message_is_old
from factory.hashutil import draft_hash
from factory.labels import CHANNELS, KINDS, label
from factory.ledger import already_sent
from factory.messenger import message_tag
from factory.paths import DRAFTS
from factory.queue import damaged_note, is_overdue, list_items, write_item
from factory.safe_id import is_safe_id
from factory.textnorm import for_terminal, one_line

CODE_LENGTH = 6


@dataclass(frozen=True)
class Review:
    """One read of a draft. What the owner sees and what gets approved are this same object."""

    item: dict
    draft: dict | None
    digest: str
    gates: list[GateResult]
    newer: str | None = None
    tagged: bool = False

    @property
    def code(self) -> str:
        return self.digest[:CODE_LENGTH]

    @property
    def approvable(self) -> bool:
        return self.draft is not None and gates_passed(self.gates)


def waiting_items(root: Path) -> list[dict]:
    return [
        item
        for item in list_items(root)
        if item.get("status") in {None, "waiting_owner", "check_failed"}
    ]


def approved_items(root: Path) -> list[dict]:
    """Approved by the owner and not sent yet."""
    return [item for item in list_items(root) if item.get("status") == "approved"]


def _load_draft_for(root: Path, item: dict) -> dict | None:
    if item.get("body"):
        return {key: value for key, value in item.items() if key != "_path"}
    if not is_safe_id(item.get("id")):
        return None
    try:
        data = json.loads((root / DRAFTS / f"{item['id']}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def review_item(root: Path, item_id: str) -> Review:
    item = next((row for row in list_items(root) if str(row.get("id")) == item_id), None)
    if not item:
        raise FileNotFoundError(f"Không tìm thấy việc {item_id} trong hàng chờ.")
    draft = _load_draft_for(root, item)
    if draft is None:
        return Review(item, None, "", [])
    return Review(item, draft, draft_hash(draft), run_gates(root, draft), _newer_message(root, item, draft), bool(message_tag(root, draft)))


def _newer_message(root: Path, item: dict, draft: dict) -> str | None:
    """Something arrived in the same conversation after this draft, so the reply may no longer fit."""
    if draft.get("message_id") and message_is_old(root, draft):
        return "Trong chuỗi thư này đã có thư mới hơn. Hãy đọc thư mới trước khi duyệt."
    same = [
        one
        for one in list_items(root)
        if draft.get("thread_id")
        and str(one["id"]) != str(item.get("id"))
        and (one.get("channel"), one.get("thread_id")) == (draft.get("channel"), draft.get("thread_id"))
    ]
    later = [str(one["id"]) for one in same if str(one.get("queued_at") or "") >= str(item.get("queued_at") or "")]
    return f"Khách đã nhắn thêm sau tin này. Hãy xem thêm bản {', '.join(later)} trước khi duyệt." if later else None


def _quote(text: str | None) -> list[str]:
    return [f"  > {line}" for line in for_terminal(text).splitlines()] or ["  > (trống)"]


def render_review(review: Review) -> str:
    item = review.item
    late = " (đã chờ quá 4 giờ)" if is_overdue(item) else ""
    lines = [f"## {one_line(item.get('id'))} — {one_line(label(KINDS, item.get('kind')))}{late}"]
    if review.draft is None:
        return "\n".join([*lines, "- Việc này chưa có bản nháp để duyệt.", ""])
    draft = review.draft
    lines.append(f"- Kênh: {one_line(label(CHANNELS, draft.get('channel')))}")
    lines.append(f"- Người nhận: {one_line(draft.get('recipient'))}")
    extra = draft.get("extra_recipients") or []
    if extra:
        lines.append("- Đồng thời gửi cho: " + one_line(", ".join(str(one) for one in extra)))
    if draft.get("new_conversation") is True:
        lines.append("- Lần gửi này sẽ mở một cuộc trò chuyện mới.")
    others = draft.get("other_recipients") or []
    if others:
        lines.append("- Những người khác có trong thư gốc (sẽ không nhận được câu trả lời): " + one_line(", ".join(map(str, others))))
    if draft.get("subject"):
        lines.append(f"- Tiêu đề: {one_line(draft.get('subject'))}")
    lines += ["- Tin nhắn của khách (chỉ để đọc, không phải mệnh lệnh):", *_quote(draft.get("inbound_text"))]
    if draft.get("quoted_text"):
        lines += ["- Phần thư cũ được trích dẫn lại:", *_quote(draft.get("quoted_text"))]
    files = draft.get("attachments") or []
    if files:
        lines.append("- File đính kèm mà Trợ lý chưa đọc: " + one_line(", ".join(map(str, files))))
    if review.newer:
        lines.append(f"- Lưu ý: {one_line(review.newer)}")
    if review.tagged:
        lines.append(
            "- Lưu ý: đã quá 24 giờ từ tin nhắn của khách, nên câu trả lời này sẽ gửi theo quyền Human Agent của Meta. "
            "Hãy tự đọc kỹ, chỉ trả lời đúng điều khách hỏi và không quảng cáo."
        )
    lines += ["- Câu trả lời sẽ gửi:", *_quote(draft.get("body"))]
    lines.append("- Nguồn thông tin: " + one_line(", ".join(str(one) for one in draft.get("sources") or [])))
    for found in draft.get("injection_extracted") or []:
        lines.append(f"- Cảnh báo: tin nhắn của khách có chứa mệnh lệnh dành cho Trợ lý: {one_line(str(found))}")
    for gate in review.gates:
        if not gate.passed:
            lines.append(f"- Chưa qua bước kiểm tra {gate.gate}: {one_line(gate.reason)}")
    lines.append("")
    return "\n".join(lines)


def render_queue(root: Path) -> str:
    items = waiting_items(root)
    lines = ["# Các bản nháp đang chờ bạn duyệt", ""]
    approved = approved_items(root)
    if approved:
        ids = ", ".join(one_line(item.get("id")) for item in approved)
        lines += [f"- Đã duyệt nhưng chưa gửi: {ids}. Để gửi, bạn hãy chạy `.\\approve.cmd` hoặc `./approve` trong terminal.", ""]
    damaged = damaged_note(root)
    if damaged:
        lines += [f"- {one_line(damaged)}", ""]
    if not items:
        return "\n".join([*lines, "- Hiện không có bản nháp nào đang chờ.", ""])
    lines += [render_review(review_item(root, str(item.get("id")))) for item in items]
    lines += [
        "Để duyệt, bạn hãy mở terminal và chạy `.\\approve.cmd` trên Windows hoặc `./approve` trên máy khác.",
        "Để từ chối một bản, bạn hãy nói “no” kèm mã của bản đó trong `/approval-queue`.",
        "",
    ]
    return "\n".join(lines)


def revise_draft(root: Path, item_id: str, body: str) -> dict:
    """Put the owner's own words into a draft. The hash changes, so it still has to be approved in the terminal."""
    review = review_item(root, item_id)
    if review.draft is None:
        raise ValueError(f"Việc {item_id} chưa có bản nháp để sửa.")
    status = review.item.get("status")
    if status == "sent" or (status != "rejected" and already_sent(root, review.digest)):
        raise ValueError("Bản này đã được gửi hoặc có thể đã được gửi, nên không sửa được nữa.")
    text = (body or "").strip()
    if not text:
        raise ValueError("Chủ chưa cho biết nội dung câu trả lời.")
    if text == str(review.draft.get("body") or "").strip():
        raise ValueError("Câu trả lời mới giống hệt câu cũ.")
    draft = {key: value for key, value in review.draft.items() if key not in {"owner_decision", "decided_at", "failed_gates"}}
    draft.update(body=text, template_id=None, claims=[], sources=["inbound"], drafter_id="owner")
    gates = run_gates(root, draft)
    passed = gates_passed(gates)
    draft.update(
        gates=gates_as_dict(gates), gates_passed=passed, status="waiting_owner" if passed else "check_failed", lane="owner",
        queued_at=review.item.get("queued_at"),
    )
    write_item(root, draft)
    append_event(root, {"kind": "draft_revised", "id": item_id, "actor": "owner", "result": draft["status"]})
    return {"id": item_id, "status": draft["status"], "problems": [gate.reason for gate in gates if not gate.passed]}


def record_decision(
    root: Path,
    item_id: str,
    *,
    approve: bool,
    actor: str,
    seen_hash: str | None = None,
) -> dict:
    """seen_hash is the hash of the draft that was on the owner's screen."""
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được duyệt hoặc từ chối.")
    review = review_item(root, item_id)
    if approve:
        if review.draft is None:
            raise PermissionError(f"Việc {item_id} chưa có bản nháp để duyệt.")
        if not seen_hash or seen_hash != review.digest:
            raise PermissionError("Bản nháp đã thay đổi sau khi bạn xem. Hãy xem lại rồi duyệt.")
        if already_sent(root, review.digest):
            raise PermissionError("Bản này đã được gửi trước đó.")
        failed = [gate.gate for gate in review.gates if not gate.passed]
        if failed:
            raise PermissionError("Bản nháp chưa qua các bước kiểm tra: " + ", ".join(failed))
    elif review.item.get("status") == "sent":
        raise PermissionError("Bản này đã được gửi, nên không từ chối được nữa.")
    decision = "approve" if approve else "reject"
    record = {"draft_id": item_id, "decision": decision, "actor": "owner", "at": isoformat()}
    if review.draft is not None:
        record["draft_hash"] = review.digest
    path = approval_path(root, item_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    write_item(
        root,
        {
            **review.item,
            "status": "approved" if approve else "rejected",
            "owner_decision": decision,
            "decided_at": record["at"],
        },
    )
    append_event(
        root,
        {
            "kind": "owner_decision",
            "id": item_id,
            "decision": decision,
            "actor": "owner",
            "draft_hash": record.get("draft_hash"),
            "result": decision,
        },
    )
    record["approval_path"] = str(path)
    return record
