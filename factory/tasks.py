"""The owner's work, one folder per task, so nobody has to look for it in a conversation.

tasks/<id>/task.json is written by this program, tasks/<id>/result.md by the assistant.
Each task started from the dashboard runs in its own Claude Code background session.
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
from datetime import date
from pathlib import Path

from factory import assistant, connections
from factory.audit import append_event
from factory.clock import isoformat
from factory.files import write_whole

TASKS = "tasks"
RESULT = "result.md"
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


def add(root: Path, request: object, due: str = "", state: str = "todo") -> dict:
    text = _text(request)
    if due:
        try:
            date.fromisoformat(due)
        except ValueError as exc:
            raise TaskError("Ngày hạn không đúng.") from exc
    first = text.splitlines()[0].strip()
    sentence = re.match(r"(.{12,90}?)[.!?](?:\s|$)", first)
    first = sentence.group(1) if sentence else first
    task = {
        "id": secrets.token_hex(4), "title": first if len(first) <= 90 else first[:88].rsplit(" ", 1)[0] + "…", "request": text,
        "due": due, "state": state, "session": None, "messages": [], "created": isoformat(),
    }
    return _save(root, task)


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
    return sorted(one.name for one in place.iterdir() if one.is_file() and one.name not in {"task.json", RESULT}) if place.is_dir() else []


# --- the session that does the work ---------------------------------------------------------------


def session_name(task_id: str) -> str:
    return f"Việc {task_id}"


def session_of(task: dict, sessions: list[dict]) -> dict | None:
    return next((one for one in sessions if task.get("session") and one["id"] == task["session"]), None)


def situation(task: dict, sessions: list[dict]) -> str:
    """What the owner should see: todo, doing, approve, stopped, review or done."""
    if task["state"] != "doing" or not task.get("session"):
        return task["state"]
    session = session_of(task, sessions)
    if session is None or session.get("state") in assistant.FAILED_STATES:
        return "stopped"
    if session.get("state") == "working":
        return "doing"
    # A question asked in words can be answered on the dashboard; a permission prompt only in its window.
    return "approve" if session.get("state") == "blocked" and session.get("waitingFor") else "review"


def _launch(root: Path, task: dict, *args: str) -> None:
    """The owner's words never go on the command line; the session reads them from the task."""
    before = {one["id"] for one in assistant._background(root)}
    done = connections._claude("--bg", *args, timeout=60, cwd=root)
    if done is None:
        raise TaskError("Không chạy được Claude Code.")
    if done.returncode != 0:
        if "trust" in (done.stdout + done.stderr).lower():
            raise TaskError("Claude Code chưa được bạn cho phép làm việc trong thư mục này. Hãy bấm Trò chuyện một lần và chọn đồng ý.")
        raise TaskError("Chưa giao việc được. " + (done.stderr or done.stdout).strip()[:300])
    fresh = [one for one in assistant._background(root) if one["id"] not in before]
    if fresh:
        task["session"] = fresh[0]["id"]
    elif not task.get("session"):
        raise TaskError("Claude Code không mở phiên làm việc cho công việc này. Hãy thử lại.")


def start(root: Path, task_id: str) -> dict:
    task = load(root, task_id)
    if task.get("session"):
        return tell(root, task_id, "Hãy làm tiếp công việc này.")
    _launch(
        root, task, "--name", session_name(task_id),
        f"Làm công việc {task_id} trong Sổ việc của chủ. Chạy `.claude/run-factory task show {task_id}` để đọc yêu cầu, "
        "rồi làm theo phần “Sổ việc” trong CLAUDE.md.",
    )
    task["state"] = "doing"
    append_event(root, {"kind": "task", "result": "started", "task": task_id, "title": task["title"]})
    return _save(root, task)


def tell(root: Path, task_id: str, message: object) -> dict:
    """Send the owner's reply to the session that did the work, so it remembers what came before."""
    text = _text(message)
    task = load(root, task_id)
    session = session_of(task, assistant._background(root))
    if session and session.get("state") == "working":
        raise TaskError("Trợ lý đang làm việc này. Hãy nhắn khi nó làm xong, hoặc mở cửa sổ để nói trực tiếp.")
    if session and session.get("waitingFor"):
        raise TaskError("Trợ lý đang chờ bạn đồng ý một thao tác. Hãy mở cửa sổ để trả lời.")
    task["messages"].append({"at": isoformat(), "text": text})
    _save(root, task)
    prompt = f"Chủ vừa nhắn thêm cho công việc {task_id}. Chạy `.claude/run-factory task show {task_id}` để đọc, rồi cập nhật kết quả."
    if session:
        # Claude Code starts a copy when the session is still open, so close it first.
        connections._claude("stop", str(session["id"]), timeout=30)
        _launch(root, task, "--resume", str(session["sessionId"]), prompt)
    else:
        _launch(root, task, "--name", session_name(task_id), prompt)
    task["state"] = "doing"
    return _save(root, task)


def halt(root: Path, task: dict, sessions: list[dict]) -> bool:
    session = session_of(task, sessions)
    if not session or session.get("state") in assistant.FAILED_STATES:
        return False
    done = connections._claude("stop", str(session["id"]), timeout=30)
    return bool(done and done.returncode == 0)


def delete(root: Path, task_id: str) -> None:
    task = load(root, task_id)
    if task.get("session"):
        sessions = assistant._background(root)
        halt(root, task, sessions)
        session = session_of(task, sessions)
        if session:  # otherwise deleted tasks pile up in Claude Code's own list
            connections._claude("rm", str(session["id"]), timeout=30)
    shutil.rmtree(folder(root, task_id))


def render(root: Path, task_id: str) -> str:
    """What the assistant reads before working on a task."""
    task = load(root, task_id)
    lines = [f"Công việc {task_id}, chủ giao lúc {task['created']}" + (f", hạn {task['due']}" if task["due"] else ""), "", task["request"]]
    for one in task["messages"]:
        lines += ["", f"Chủ nhắn thêm lúc {one['at']}:", one["text"]]
    lines += ["", f"Ghi kết quả vào {TASKS}/{task_id}/{RESULT}."]
    return "\n".join(lines)
