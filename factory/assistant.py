"""The assistant as something installed on this machine: open, status, stop, icons, start with Windows.

It is one named Claude Code background session, so closing its window does not end it.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from factory import connections, shortcut
from factory.install import machine_kind

NAME = "Trợ lý"
ASSISTANT_FILE = "state/assistant.json"
FAILED_STATES = {"failed", "stopped"}
# Where each icon goes, as Windows names the folder.
PLACES = {"icon": ("Desktop", "Programs"), "startup": ("Startup",)}


class AssistantError(ValueError):
    pass


def command(option: str = "") -> str:
    launcher = "tro-ly.cmd" if machine_kind() == "windows" else "./tro-ly"
    return f"{launcher} {option}".strip()


# --- the running session -------------------------------------------------------------------------


def _remembered(root: Path) -> str | None:
    try:
        return str(json.loads((root / ASSISTANT_FILE).read_text(encoding="utf-8"))["session"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _background(root: Path) -> list[dict]:
    done = connections._claude("agents", "--json", "--all", "--cwd", str(root), timeout=30)
    try:
        listed = json.loads(done.stdout) if done and done.returncode == 0 else None
    except ValueError:
        listed = None
    if not isinstance(listed, list):
        raise AssistantError("Không hỏi được Claude Code về Trợ lý. Hãy cập nhật bằng lệnh `claude update` rồi thử lại.")
    return [one for one in listed if isinstance(one, dict) and one.get("kind") == "background" and one.get("id")]


def current(root: Path) -> dict | None:
    """The assistant's own session. Other background sessions in this folder are left alone."""
    session = _remembered(root)
    return next((one for one in _background(root) if session and one["id"] == session), None)


def _start(root: Path, run, prompt: str) -> dict | None:
    before = {one["id"] for one in _background(root)}
    # Not captured: Claude Code may need to ask here whether the owner trusts this folder.
    run(shutil.which("claude") or "claude", "--bg", "--name", NAME, *([prompt] if prompt else []), cwd=root)
    started = [one for one in _background(root) if one["id"] not in before]
    if not started:
        return None
    path = root / ASSISTANT_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"session": started[0]["id"]}) + "\n", encoding="utf-8")
    return started[0]


def open_window(root: Path, term, prompt: str = "", new: bool = False) -> int:
    """Show the assistant in this window: the same conversation as last time, or a new one."""
    program = shutil.which("claude")
    if not program:
        term.say("Máy chưa có Claude Code. Hãy chạy lại lệnh cài đặt.")
        return 2
    session = current(root)
    if session and new:
        stop(root)
        session = None
    elif session and prompt:
        term.say(f"Trợ lý sẽ mở lại cuộc trò chuyện đang có. Gõ {prompt} để làm tiếp.")
    session = session or _start(root, term.run, prompt)
    if not session:
        term.say("Chưa khởi động được Trợ lý. Hãy đọc thông báo ở trên rồi thử lại.")
        return 2
    code = term.run(program, "attach", str(session["id"]), cwd=root)
    term.say(f"\nCửa sổ đã đóng, còn cuộc trò chuyện vẫn được giữ. Mở lại bằng {command('--chat')}. Để giao việc và xem kết quả, hãy mở Sổ việc bằng {command()}.")
    return code


def attach(root: Path, term, session: str) -> int:
    """Show the session that works on one task."""
    if session not in {one["id"] for one in _background(root)}:
        raise AssistantError("Phiên làm việc này không còn nữa. Hãy nhắn thêm trong Sổ việc để làm lại.")
    return term.run(shutil.which("claude") or "claude", "attach", session, cwd=root)


def stop(root: Path) -> bool:
    session = current(root)
    if not session or session.get("state") in FAILED_STATES:
        return False
    done = connections._claude("stop", str(session["id"]), timeout=30)
    if not done or done.returncode != 0:
        raise AssistantError("Chưa dừng được Trợ lý. Hãy thử lại, hoặc gõ `claude agents` để xem các phiên đang chạy.")
    return True


# --- icons and starting with Windows -------------------------------------------------------------


def _links(kind: str) -> list[Path]:
    if machine_kind() != "windows":
        raise AssistantError(f"Phần này hiện chỉ có trên Windows. Trên máy này, hãy mở Trợ lý bằng {command()}.")
    return [shortcut.special_folder(one) / f"{NAME}.lnk" for one in PLACES[kind]]


def set_links(root: Path, kind: str, on: bool) -> list[Path]:
    links = _links(kind)
    program = shutil.which("claude") or ""
    for link in links:
        if on:
            shortcut.make_shortcut(link, root / "tro-ly.cmd", program if program.lower().endswith(".exe") else "")
        else:
            link.unlink(missing_ok=True)
    return links


def has_links(kind: str) -> bool:
    return all(one.exists() for one in _links(kind))


def status(root: Path) -> str:
    session = current(root)
    if not session:
        state = "chưa mở lần nào"
    elif session.get("state") == "working":
        state = "đang làm việc"
    elif session.get("state") == "blocked":
        state = "đang chờ bạn"
    elif session.get("state") in FAILED_STATES:
        state = "đã dừng, mở lại sẽ tiếp tục cuộc trò chuyện cũ"
    else:
        state = "sẵn sàng, đang chờ việc mới"
    lines = [f"- Trợ lý: {state}"]
    if machine_kind() == "windows":
        lines.append(f"- Biểu tượng ngoài màn hình: {'có' if has_links('icon') else 'chưa có'}")
        lines.append(f"- Tự mở khi đăng nhập Windows: {'có' if has_links('startup') else 'không'}")
    return "\n".join(lines)
