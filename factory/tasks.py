"""The owner's work, one folder per task, so nobody has to look for it in a conversation.

tasks/<id>/task.json is written by this program, tasks/<id>/result.md by the assistant.
Each task started from the dashboard has its own conversation with Claude Code, kept in log.jsonl.
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
from datetime import date
from pathlib import Path

from factory import attachments, mail_templates, mail_watch
from factory.audit import append_event
from factory.clock import isoformat
from factory.files import write_whole
from factory.paths import TASKS
from factory.talk import Talk, Talks

RESULT = "result.md"
LOG = "log.jsonl"
CHECKED_BOOK = "kiem-tra-hoa-don.xlsx"  # written by factory/accounting.py, and shown to the owner
OWN_FILES = frozenset({"task.json", RESULT, LOG})
STORED_STATES = ("todo", "doing", "review", "done")
ID_RE = re.compile(r"[0-9a-f]{8}")
MAX_TEXT = 20_000
MAX_RESULT = 200_000


class TaskError(ValueError):
    pass


def folder(root: Path, task_id: str) -> Path:
    if not ID_RE.fullmatch(task_id or ""):
        raise TaskError("Mã công việc không đúng.")
    return root / TASKS / task_id


def load(root: Path, task_id: str) -> dict:
    try:
        task = json.loads((folder(root, task_id) / "task.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise TaskError("Không tìm thấy công việc này.") from exc
    return task


def _save(root: Path, task: dict) -> dict:
    task["updated"] = isoformat()
    path = folder(root, task["id"]) / "task.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps(task, ensure_ascii=False, indent=2) + "\n")
    return task


def load_all(root: Path) -> list[dict]:
    found = []
    for path in (root / TASKS).glob("*/task.json"):
        try:
            found.append(load(root, path.parent.name))
        except TaskError:
            continue
    return sorted(found, key=lambda one: one["updated"], reverse=True)


def _text(value: object) -> str:
    text = value.strip() if isinstance(value, str) else ""
    if not text:
        raise TaskError("Hãy viết nội dung trước.")
    if len(text) > MAX_TEXT:
        raise TaskError("Nội dung quá dài. Hãy để phần dài trong một tài liệu rồi nhắc đến tên tài liệu đó.")
    return text


def add(root: Path, request: object, due: str = "", state: str = "todo", files: object = None, mail: str = "", template: str = "") -> dict:
    text, given = _text(request), attachments.find(root, files)
    if due:
        try:
            date.fromisoformat(due)
        except ValueError as exc:
            raise TaskError("Ngày hạn không đúng.") from exc
    if template:
        mail_templates.find(root, template)
    if mail:
        mail_watch.claim(root, mail)
    first = text.splitlines()[0].strip()
    sentence = re.match(r"(.{12,90}?)[.!?](?:\s|$)", first)
    first = sentence.group(1) if sentence else first
    task = {
        "id": secrets.token_hex(4), "title": first if len(first) <= 90 else first[:88].rsplit(" ", 1)[0] + "…", "request": text,
        "due": due, "state": state, "messages": [], "created": isoformat(), **({"mail": mail} if mail else {}), **({"template": template} if template else {}),
    }
    _save(root, task)
    if mail:
        append_event(root, {"kind": "mail_task", "result": "added", "task": task["id"], "title": task["title"]})
    if given:
        task["files"] = _take(root, task["id"], given)
        _save(root, task)
    return task


def _take(root: Path, task_id: str, given: list[Path]) -> list[str]:
    return [f"{TASKS}/{task_id}/{one}" for one in attachments.move(given, folder(root, task_id), OWN_FILES | {CHECKED_BOOK})]


def set_state(root: Path, task_id: str, state: str) -> dict:
    if state not in STORED_STATES:
        raise TaskError("Trạng thái không đúng.")
    task = load(root, task_id)
    task["state"] = state
    if state == "done":
        append_event(root, {"kind": "task", "result": "done", "task": task_id, "title": task["title"]})
    return _save(root, task)


def result(root: Path, task_id: str) -> str:
    try:
        return (folder(root, task_id) / RESULT).read_text(encoding="utf-8-sig", errors="replace")[:MAX_RESULT]
    except OSError:
        return ""


def files(root: Path, task_id: str) -> list[str]:
    place = folder(root, task_id)
    return sorted(one.name for one in place.iterdir() if one.is_file() and one.name not in OWN_FILES) if place.is_dir() else []


# --- the conversation that does the work ----------------------------------------------------------


def talk(root: Path, task_id: str, talks: Talks) -> Talk:
    return talks.get(task_id, folder(root, task_id) / LOG)


def situation(root: Path, task: dict, talks: Talks) -> str:
    """What the owner should see: todo, doing, approve, ask, stopped, review or done."""
    if task["state"] != "doing":
        return task["state"]
    found = talk(root, task["id"], talks)
    if found.items:
        return found.situation()
    # Work the assistant took on in the chat has no conversation of its own.
    return "doing" if talks.get("chat").working or talks.working(mail_watch.KEY) else "review" if result(root, task["id"]) else "stopped"


def start(root: Path, task_id: str, talks: Talks) -> dict:
    task = load(root, task_id)
    found = talk(root, task_id, talks)
    if found.items:
        return tell(root, task_id, "Hãy làm tiếp công việc này.", talks)
    found.send(f"{render(root, task_id)}\n\nHãy làm công việc này theo hướng dẫn “Sổ việc” bạn đã có.", shown=task["request"], files=task.get("files"))
    task["state"] = "doing"
    append_event(root, {"kind": "task", "result": "started", "task": task_id, "title": task["title"]})
    return _save(root, task)


def tell(root: Path, task_id: str, message: object, talks: Talks, files: object = None) -> dict:
    """The owner's reply goes to the conversation that did the work, so it remembers what came before."""
    text, given = _text(message), attachments.find(root, files)
    task = load(root, task_id)
    found = talk(root, task_id, talks)
    if found.working:
        raise TaskError("Trợ lý đang làm việc này. Hãy nhắn khi nó làm xong.")
    names = _take(root, task_id, given) if given else []
    words = f"Chủ nhắn thêm cho công việc {task_id}:\n\n{text}{attachments.explain(names)}\n\nLàm theo lời nhắn, rồi viết lại {TASKS}/{task_id}/{RESULT} thành bản mới nhất."
    found.send(words if found.items else f"{render(root, task_id)}\n\n{words}", shown=text, files=names)
    task["messages"].append({"at": isoformat(), "text": text, **({"files": names} if names else {})})
    task["state"] = "doing"
    return _save(root, task)


def delete(root: Path, task_id: str, talks: Talks) -> None:
    load(root, task_id)
    talks.forget(task_id)
    shutil.rmtree(folder(root, task_id))


def render(root: Path, task_id: str) -> str:
    """What the assistant reads before working on a task."""
    task = load(root, task_id)
    lines = [f"Công việc {task_id}, chủ giao lúc {task['created']}" + (f", hạn {task['due']}" if task["due"] else ""), "", task["request"] + attachments.explain(task.get("files") or [])]
    if task.get("mail"):
        lines += ["", f"Việc này đến từ thư có mã tin nhắn {task['mail']} trong Gmail của chủ. Đọc lại chuỗi thư đó và {TASKS}/{task_id}/{RESULT} trước khi làm. Khi trả lời, trả lời trong đúng chuỗi thư đó."]
    for one in task["messages"]:
        lines += ["", f"Chủ nhắn thêm lúc {one['at']}:", one["text"] + attachments.explain(one.get("files") or [])]
    lines += ["", f"Ghi kết quả vào {TASKS}/{task_id}/{RESULT}."]
    return "\n".join(lines)
