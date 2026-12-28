from __future__ import annotations

import re
from pathlib import Path

from factory.allowlist import check_tool
from factory.classify import classify
from factory.clock import isoformat
from factory.drafting import reply_fields, save_draft
from factory.gates import detect_injection
from factory.received import record_message
from factory.safe_id import make_safe_id

FIELD_RE = re.compile(r"^(Kênh|Người gửi|Thread|Cửa sổ|Thời gian|Nội dung)\s*:\s*(.*)$", re.I)


def parse_paste(text: str) -> dict:
    data = {
        "channel_label": "",
        "inbound_from": "",
        "thread_id": "",
        "window": "",
        "message_at": "",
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
            elif key == "thời gian":
                data["message_at"] = value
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


def draft_from_paste(root: Path, path: Path) -> dict:
    thread = read_paste(path)
    kind = thread["kind"]
    inbound = thread.get("inbound_text") or ""
    draft = {
        "id": make_safe_id("fb-", str(thread.get("thread_id") or path.stem)),
        "kind": kind,
        "channel": thread["channel"],
        "thread_id": thread.get("thread_id"),
        "recipient": thread.get("recipient"),
        "inbound_from": thread.get("inbound_from"),
        "inbound_text": thread.get("inbound_text"),
        "new_conversation": False,
        "extra_recipients": [],
        **reply_fields(root, kind, inbound),
        "unknowns": [],
        "drafter_id": "facebook-drafter",
        "checker_notes": [],
        "injection_extracted": thread.get("injection_found") or [],
        "followed_injection": False,
        "channel_window_open": thread.get("channel_window_open"),
        "angry": kind == "angry",
        "source_file": thread.get("source_file"),
        "message_at": thread.get("message_at") or None,
        "drafted_at": isoformat(),
        "live_publish": False,
    }
    record_message(root, draft)
    return save_draft(root, draft, event_kind="facebook_draft")


def list_pastes(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(path for path in folder.glob("*.txt") if path.is_file())
