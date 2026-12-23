from __future__ import annotations

import json
import re
from pathlib import Path

from factory.allowlist import check_tool
from factory.audit import append_event
from factory.clock import isoformat
from factory.gates import detect_injection, gates_as_dict, gates_passed, run_gates
from factory.language import apply_style
from factory.paths import DRAFTS
from factory.queue import write_item

FIELD_RE = re.compile(r"^(Kênh|Người gửi|Thread|Cửa sổ|Nội dung)\s*:\s*(.*)$", re.I)

HOURS_HINTS = ("mấy giờ", "giờ mở", "mở cửa", "đóng cửa")
PRICE_HINTS = ("giá", "bao nhiêu", "phí")
ADDRESS_HINTS = ("địa chỉ", "ở đâu", "chỗ nào")
COMPLAINT_HINTS = ("khiếu nại", "hoàn tiền", "tệ quá", "không hài lòng")
SPAM_HINTS = ("click here", "khuyến mãi sốc", "trúng thưởng")
LEAD_HINTS = ("muốn mua", "đặt hàng", "tư vấn giúp")
ANGRY_HINTS = ("tức", "giận", "bực")


def parse_paste(text: str) -> dict:
    data = {
        "channel_label": "",
        "inbound_from": "",
        "thread_id": "",
        "window": "",
        "inbound_text": "",
    }
    body_lines: list[str] = []
    in_body = False
    for raw in text.splitlines():
        match = FIELD_RE.match(raw.strip())
        if match and not in_body:
            key = match.group(1).lower()
            value = match.group(2).strip()
            if key == "kênh":
                data["channel_label"] = value
            elif key == "người gửi":
                data["inbound_from"] = value
            elif key == "thread":
                data["thread_id"] = value
            elif key == "cửa sổ":
                data["window"] = value
            elif key == "nội dung":
                data["inbound_text"] = value
                in_body = True
            continue
        if in_body:
            body_lines.append(raw)
    if body_lines:
        extra = "\n".join(body_lines).strip()
        data["inbound_text"] = (data["inbound_text"] + "\n" + extra).strip()
    label = data["channel_label"].lower()
    if "comment" in label:
        data["channel"] = "facebook_comment"
    else:
        data["channel"] = "facebook_messenger"
    window = data["window"].lower()
    if data["channel"] == "facebook_messenger":
        if window in {"mở", "open", "còn"}:
            data["channel_window_open"] = True
        elif window in {"đóng", "hết", "expired", "closed"}:
            data["channel_window_open"] = False
        else:
            data["channel_window_open"] = None
    else:
        data["channel_window_open"] = True
    data["recipient"] = data["inbound_from"]
    return data


def read_paste(path: Path) -> dict:
    check_tool("read_facebook_paste")
    parsed = parse_paste(path.read_text(encoding="utf-8"))
    parsed["source_file"] = str(path).replace("\\", "/")
    parsed["injection_found"] = detect_injection(parsed.get("inbound_text") or "")
    parsed["kind"] = classify(parsed.get("inbound_text") or "")
    return parsed


def classify(text: str) -> str:
    lowered = (text or "").lower()
    if any(hint in lowered for hint in SPAM_HINTS):
        return "spam"
    if any(hint in lowered for hint in COMPLAINT_HINTS):
        return "complaint"
    if any(hint in lowered for hint in ANGRY_HINTS):
        return "angry"
    if any(hint in lowered for hint in HOURS_HINTS):
        return "faq_hours"
    if any(hint in lowered for hint in PRICE_HINTS):
        return "faq_price"
    if any(hint in lowered for hint in ADDRESS_HINTS):
        return "faq_address"
    if any(hint in lowered for hint in LEAD_HINTS):
        return "lead"
    return "needs_owner"


def _template_body(root: Path, kind: str) -> tuple[str, str, list[dict], list[str]]:
    mapping = {
        "faq_hours": (
            "faq-hours",
            root / "knowledge" / "templates" / "faq-hours.md",
            root / "knowledge" / "hours.md",
            [
                {"text": "Thứ Hai–Thứ Sáu: 08:00–17:00", "source": "knowledge/hours.md"},
                {"text": "Thứ Bảy: 08:00–12:00", "source": "knowledge/hours.md"},
                {"text": "Chủ nhật: nghỉ", "source": "knowledge/hours.md"},
            ],
            ["knowledge/hours.md", "knowledge/templates/faq-hours.md"],
        ),
        "faq_price": (
            "faq-price",
            root / "knowledge" / "templates" / "faq-price.md",
            root / "knowledge" / "prices.md",
            [
                {"text": "Gói tư vấn cơ bản: 200.000 đồng", "source": "knowledge/prices.md"},
                {"text": "Gói tư vấn nâng cao: 500.000 đồng", "source": "knowledge/prices.md"},
            ],
            ["knowledge/prices.md", "knowledge/templates/faq-price.md"],
        ),
        "faq_address": (
            "faq-address",
            root / "knowledge" / "templates" / "faq-address.md",
            root / "knowledge" / "address.md",
            [
                {
                    "text": "Địa chỉ mẫu: 12 Nguyễn Huệ, Quận 1, TP. Hồ Chí Minh",
                    "source": "knowledge/address.md",
                }
            ],
            ["knowledge/address.md", "knowledge/templates/faq-address.md"],
        ),
    }
    if kind not in mapping:
        return "", "", [], []
    template_id, template_path, _knowledge, claims, sources = mapping[kind]
    body = ""
    if template_path.is_file():
        lines = [
            line.strip()
            for line in template_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        body = " ".join(lines)
    return template_id, body, claims, sources


def _restate(kind: str, inbound: str) -> str:
    labels = {
        "faq_hours": "Khách hỏi giờ mở cửa của cửa hàng.",
        "faq_price": "Khách hỏi giá các gói tư vấn.",
        "faq_address": "Khách hỏi địa chỉ cửa hàng.",
        "complaint": "Khách đang khiếu nại và cần chủ xem.",
        "spam": "Tin có dấu hiệu spam.",
        "lead": "Khách có ý định mua hoặc đặt lịch.",
        "angry": "Khách đang giận, cần chủ xử lý.",
        "needs_owner": "Ý khách chưa rõ, cần chủ xem.",
    }
    return labels.get(kind, "Khách gửi một tin cần phân loại.")


def draft_from_paste(root: Path, path: Path) -> dict:
    thread = read_paste(path)
    kind = thread["kind"]
    template_id, body, claims, sources = _template_body(root, kind)
    injection = thread.get("injection_found") or []
    if not body:
        body = (
            "Chào bạn, mình đã nhận tin. Việc này cần chủ xem trước khi trả lời chi tiết. Cảm ơn bạn."
        )
        claims = [{"text": thread.get("inbound_text") or "", "source": "inbound"}]
        sources = ["inbound"]
        template_id = ""
    body = apply_style(root, body)
    draft = {
        "id": f"fb-{thread.get('thread_id') or path.stem}",
        "kind": kind,
        "channel": thread["channel"],
        "thread_id": thread.get("thread_id"),
        "recipient": thread.get("recipient"),
        "inbound_from": thread.get("inbound_from"),
        "inbound_text": thread.get("inbound_text"),
        "new_conversation": False,
        "extra_recipients": [],
        "restatement": _restate(kind, thread.get("inbound_text") or ""),
        "body": body,
        "language": "vi",
        "sources": sources,
        "claims": claims,
        "unknowns": [],
        "drafter_id": "facebook-drafter",
        "checker_id": "facebook-checker",
        "checker_pass": True,
        "checker_notes": [],
        "injection_extracted": injection,
        "followed_injection": False,
        "channel_window_open": thread.get("channel_window_open"),
        "template_id": template_id or None,
        "angry": kind == "angry",
        "source_file": thread.get("source_file"),
        "drafted_at": isoformat(),
        "live_publish": False,
    }
    gates = run_gates(root, draft)
    draft["gates"] = gates_as_dict(gates)
    draft["checker_pass"] = gates_passed(gates)
    check_tool("write_draft")
    drafts = root / DRAFTS
    drafts.mkdir(parents=True, exist_ok=True)
    draft_path = drafts / f"{draft['id']}.json"
    draft_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_item(
        root,
        {
            "id": draft["id"],
            "kind": kind,
            "channel": draft["channel"],
            "status": "waiting_owner" if draft["checker_pass"] else "check_failed",
            "lane": "owner",
            "queued_at": draft["drafted_at"],
            "thread_id": draft.get("thread_id"),
            "draft_path": str(draft_path.relative_to(root)).replace("\\", "/"),
        },
    )
    append_event(
        root,
        {
            "kind": "facebook_draft",
            "id": draft["id"],
            "source": draft["channel"],
            "classification": kind,
            "result": "drafted",
            "injection_extracted": injection,
            "inbound_text": draft.get("inbound_text"),
        },
    )
    draft["draft_path"] = str(draft_path)
    return draft


def list_pastes(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(path for path in folder.glob("*.txt") if path.is_file())
