"""Emails the owner wrote for cases they named. Only the owner's page changes them: there is no command for the assistant."""

from __future__ import annotations

import json
import secrets
import threading
from pathlib import Path

from factory.audit import append_event
from factory.files import write_whole
from factory.paths import MAIL_TEMPLATES_FILE
from factory.textnorm import for_terminal, norm, one_line

MAX_TEMPLATES = 50
MAX_CASE = 200
MAX_TEXT = 5000
LOCK = threading.Lock()


def load(root: Path) -> list[dict]:
    path = root / MAIL_TEMPLATES_FILE
    if not path.is_file():
        return []
    try:
        found = json.loads(path.read_text(encoding="utf-8"))["templates"]
        if all(isinstance(one[key], str) and one[key] for one in found for key in ("id", "case", "text")):
            return found
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise ValueError("Không đọc được các mẫu thư. Nội dung cũ vẫn còn trong state/mail_templates.json.")  # saving now would erase them


def find(root: Path, template_id: str) -> dict:
    found = next((one for one in load(root) if one["id"] == template_id), None)
    if not found:
        raise ValueError("Không còn mẫu thư này.")
    return found


def _write(root: Path, all_: list[dict], result: str, case: str) -> None:
    path = root / MAIL_TEMPLATES_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps({"templates": all_}, ensure_ascii=False, indent=2) + "\n")
    append_event(root, {"kind": "mail_template_changed", "result": result, "title": case, "actor": "owner"})


def save(root: Path, case: str, text: str, template_id: str = "") -> None:
    case, text = one_line(case), for_terminal(text).strip()
    if not case:
        raise ValueError("Hãy viết trường hợp nào thì dùng mẫu này.")
    if not text:
        raise ValueError("Hãy viết nội dung thư.")
    if len(case) > MAX_CASE or len(text) > MAX_TEXT:
        raise ValueError(f"Phần trường hợp tối đa {MAX_CASE} ký tự, nội dung thư tối đa {MAX_TEXT} ký tự.")
    if "{{" in text:
        raise ValueError("Hãy viết đủ nội dung thư. Trợ lý không tự điền vào chỗ {{…}}.")
    with LOCK:
        all_ = load(root)
        if template_id:
            find(root, template_id)
        elif len(all_) >= MAX_TEMPLATES:
            raise ValueError(f"Bạn đã có {MAX_TEMPLATES} mẫu thư, là mức tối đa.")
        if any(norm(one["case"]) == norm(case) and one["id"] != template_id for one in all_):
            raise ValueError("Đã có một mẫu thư cho trường hợp này.")
        new = {"id": template_id or secrets.token_hex(4), "case": case, "text": text}
        _write(root, [new if one["id"] == template_id else one for one in all_] if template_id else [*all_, new], "changed" if template_id else "added", case)


def remove(root: Path, template_id: str) -> None:
    with LOCK:
        old = find(root, template_id)
        _write(root, [one for one in load(root) if one["id"] != template_id], "removed", old["case"])


def _plain(text: str) -> str:
    """The same words whatever Markdown quoting or line breaks surround them."""
    return " ".join(" ".join(line.lstrip("> ") for line in text.splitlines()).split())


def kept(root: Path, template_id: str, written: str) -> dict:
    """Whether a draft still has the owner's words, checked by the program and not taken from the assistant."""
    try:
        template = find(root, template_id)
    except ValueError:
        return {"case": "", "same": False}
    return {"case": template["case"], "same": _plain(template["text"]) in _plain(written)}
