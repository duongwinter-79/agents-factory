"""The owner's dashboard: a page served only to this machine.

It can start work and turn sending off. It cannot approve an action or turn sending on: those need the
owner in a terminal, because anything running on this machine could call this page too.
"""

from __future__ import annotations

import hmac
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from factory import assistant, connections, tasks
from factory.audit import append_event, read_events
from factory.files import write_whole
from factory.install import machine_kind
from factory.learning import AREAS, FACT_RE, coverage
from factory.paths import GUIDELINES_FILE, KILL_SWITCH_FILE, WORK
from factory.setup import load_profile, steps
from factory.state import load_state, write_owner_state

SERVER_FILE = "state/dashboard.json"
WEB = Path(__file__).parent / "web"
PAGES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    **{f"/fonts/{part}-{weight}.woff2": (f"fonts/{part}-{weight}.woff2", "font/woff2")
       for part in ("latin", "vietnamese") for weight in (400, 500, 600, 700)},
}
PORT = 47615
MAX_BODY = 200_000
ACTIONS = {
    "send_message": "Gửi thư", "reply": "Trả lời thư", "reply_all": "Trả lời tất cả", "forward": "Chuyển tiếp thư",
    "create_draft": "Tạo thư nháp", "trash_thread": "Chuyển thư vào thùng rác", "trash_message": "Chuyển thư vào thùng rác",
}


def _build() -> str:
    """Changes when the program does, so an old server is replaced after an update."""
    return str(max(int(one.stat().st_mtime) for one in Path(__file__).parent.rglob("*.*") if one.suffix in {".py", ".html", ".css", ".js"}))


# --- what the page shows --------------------------------------------------------------------------


def overview(root: Path) -> dict:
    problem = ""
    try:
        sessions = assistant._background(root)
    except assistant.AssistantError as exc:
        sessions, problem = [], str(exc)
    shown = []
    for task in tasks.load_all(root):
        # Without an answer from Claude Code, say so rather than calling every session stopped.
        now = task["state"] if problem else tasks.situation(task, sessions)
        shown.append({**task, "situation": now, "result": tasks.result(root, task["id"]), "files": tasks.files(root, task["id"])})
    return {
        "name": load_profile(root).get("name", ""),
        "sending": not load_state(root).kill_switch_on,
        "known": (root / GUIDELINES_FILE).is_file(),
        "ideas": _ideas(root),
        "tasks": shown,
        "problem": problem,
    }


def _ideas(root: Path) -> list[str]:
    try:
        lines = (root / WORK / "tasks.md").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    return [match.group("text") for line in lines if (match := FACT_RE.match(line.strip()))][:5]


def knowledge(root: Path) -> dict:
    place = root / WORK
    found = coverage(place) if place.is_dir() else None
    areas = []
    for key, area in AREAS.items():
        state = found.areas[key] if found else None
        path = place / f"{key}.md"
        areas.append({
            "key": key, "title": area.title, "ask": area.ask, "enough": bool(state and state.enough(area)),
            "open": state.open if state else [], "text": path.read_text(encoding="utf-8-sig") if path.is_file() else "",
        })
    guide = root / GUIDELINES_FILE
    return {"ready": bool(found and found.ready), "started": bool(found), "areas": areas,
            "guidelines": guide.read_text(encoding="utf-8-sig") if guide.is_file() else ""}


def activity(root: Path) -> list[dict]:
    shown = []
    for one in reversed(read_events(root)):
        kind, done = one.get("kind"), one.get("result")
        if kind == "external_action":
            text = ACTIONS.get(str(one.get("tool")), f"Thay đổi trong dịch vụ đã kết nối ({one.get('tool')})")
        elif kind == "kill_switch":
            text = "Cho phép thao tác thật" if done == "off" else "Dừng mọi thao tác thật"
        elif kind == "knowledge_accepted":
            text = "Lưu hiểu biết mới về công việc của bạn"
        elif kind == "task":
            text = ("Giao việc: " if done == "started" else "Xong việc: ") + str(one.get("title"))
        else:
            continue
        shown.append({"at": one.get("at"), "text": text, "real": kind == "external_action", "kind": kind, "result": done})
        if len(shown) == 100:
            break
    return shown


# --- what the page can do -------------------------------------------------------------------------


def _window(root: Path, *args: str) -> None:
    if machine_kind() != "windows":
        raise tasks.TaskError(f"Hãy mở terminal trong thư mục của Trợ lý rồi chạy {assistant.command(' '.join(args))}.")
    subprocess.Popen(["cmd.exe", "/c", str(root / "tro-ly.cmd"), *args], cwd=root, creationflags=subprocess.CREATE_NEW_CONSOLE)


def _show_folder(path: Path) -> None:
    if machine_kind() == "windows":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if machine_kind() == "macos" else "xdg-open", str(path)])


def act(root: Path, path: str, given: dict) -> dict:
    parts = path.removeprefix("/api/").split("/")
    if parts == ["tasks"]:
        task = tasks.add(root, given.get("request"), str(given.get("due") or ""))
        if given.get("start"):
            try:
                tasks.start(root, task["id"])
            except ValueError as exc:  # keep what the owner wrote
                return {"id": task["id"], "warning": f"Đã lưu việc nhưng chưa giao được. {exc}"}
        return {"id": task["id"]}
    if len(parts) == 3 and parts[0] == "tasks":
        task_id, what = parts[1], parts[2]
        tasks.load(root, task_id)
        if what == "start":
            tasks.start(root, task_id)
        elif what == "tell":
            tasks.tell(root, task_id, given.get("text"))
        elif what in {"done", "review"}:
            tasks.set_state(root, task_id, what)
        elif what == "window":
            _window(root, "--chat", task_id)
        elif what == "folder":
            _show_folder(tasks.folder(root, task_id))
        elif what == "delete":
            tasks.delete(root, task_id)
        else:
            raise tasks.TaskError("Không có thao tác này.")
        return {}
    if parts == ["chat"]:
        _window(root, "--chat")
    elif parts == ["sending-off"]:
        write_owner_state(root, KILL_SWITCH_FILE, "on\n", "owner")
        append_event(root, {"kind": "kill_switch", "result": "on", "actor": "owner"})
    elif parts == ["connect"] and given.get("service") in connections.SERVICES:
        return {"message": connections.connect(str(given["service"]))}
    else:
        raise tasks.TaskError("Không có thao tác này.")
    return {}


VIEWS = {
    "/api/overview": overview,
    "/api/knowledge": knowledge,
    "/api/activity": lambda root: {"events": activity(root)},
    "/api/setup": lambda root: {"steps": [vars(one) for one in steps(root)], "services": list(connections.SERVICES)},
}


# --- the server -----------------------------------------------------------------------------------


class Handler(BaseHTTPRequestHandler):
    server: "Server"
    timeout = 30

    def log_message(self, *_args) -> None:
        pass

    def _send(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=604800" if kind == "font/woff2" else "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data: dict) -> None:
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _here(self) -> bool:
        """Refuses other sites whose name was pointed at this machine."""
        return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}

    def _allowed(self) -> bool:
        return self._here() and hmac.compare_digest((self.headers.get("X-Key") or "").encode(), self.server.key.encode())

    def do_GET(self) -> None:
        if self._here() and self.path in PAGES:
            name, kind = PAGES[self.path]
            return self._send(200, (WEB / name).read_bytes(), kind)
        if not self._allowed():
            return self._json(403, {"error": "Hãy mở trang này bằng biểu tượng Trợ lý."})
        if self.path == "/api/ping":
            return self._json(200, {"build": self.server.build})
        view = VIEWS.get(self.path)
        if not view:
            return self._json(404, {"error": "Không có trang này."})
        return self._answer(lambda: view(self.server.root))

    def do_POST(self) -> None:
        if not self._allowed():
            return self._json(403, {"error": "Hãy mở trang này bằng biểu tượng Trợ lý."})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if not 0 <= size <= MAX_BODY:
                return self._json(413, {"error": "Nội dung quá dài."})
            given = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            given = None
        if not isinstance(given, dict):
            return self._json(400, {"error": "Không đọc được yêu cầu."})
        if self.path == "/api/quit":
            self._json(200, {})
            threading.Thread(target=self.server.shutdown).start()
            return None

        def run() -> dict:
            with self.server.lock:  # one change at a time
                return act(self.server.root, self.path, given)
        return self._answer(run)

    def _answer(self, make) -> None:
        try:
            self._json(200, make())
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
        except OSError as exc:
            self._json(500, {"error": f"Máy không cho làm thao tác này: {exc.strerror or exc}"})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows, reuse would let a second program share the port.
    allow_reuse_address = os.name != "nt"

    def __init__(self, root: Path, key: str, port: int = PORT) -> None:
        self.root, self.key, self.lock, self.build = root, key, threading.Lock(), _build()
        try:
            super().__init__(("127.0.0.1", port), Handler)
        except OSError:
            super().__init__(("127.0.0.1", 0), Handler)


def _saved(root: Path) -> dict:
    try:
        saved = json.loads((root / SERVER_FILE).read_text(encoding="utf-8"))
        return {"port": int(saved["port"]), "key": str(saved["key"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def serve(root: Path) -> None:
    saved = _saved(root)
    # The same key and port as last time, so a tab left open keeps working.
    server = Server(root, saved.get("key") or secrets.token_urlsafe(24), saved.get("port") or PORT)
    path = root / SERVER_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps({"port": server.server_port, "key": server.key}) + "\n")
    server.serve_forever()


def _ask(saved: dict, path: str, post: bool = False) -> dict | None:
    if not saved:
        return None
    request = urllib.request.Request(
        f"http://127.0.0.1:{saved['port']}{path}", headers={"X-Key": saved["key"]}, data=b"{}" if post else None,
    )
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=3) as answer:
            return json.loads(answer.read())
    except (OSError, ValueError):
        return None


def running(root: Path) -> bool:
    return _ask(_saved(root), "/api/ping") is not None


def quit_server(root: Path) -> bool:
    return _ask(_saved(root), "/api/quit", post=True) is not None


def ensure_server(root: Path) -> str:
    """The dashboard's address, starting its server when needed."""
    answer = _ask(_saved(root), "/api/ping")
    if answer and answer.get("build") != _build():
        quit_server(root)
        time.sleep(0.7)
        answer = None
    if not answer:
        log = root / "logs" / "dashboard.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        # A hidden console, not none: otherwise every claude command it runs would flash a window.
        options = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        with log.open("ab") as out:
            subprocess.Popen(
                [sys.executable, "-m", "factory", "--root", str(root), "assistant", "--serve"],
                cwd=Path(__file__).parent.parent, stdin=subprocess.DEVNULL, stdout=out, stderr=out, **options,
            )
        for _ in range(50):
            time.sleep(0.2)
            if running(root):
                break
        else:
            raise tasks.TaskError(f"Chưa mở được Sổ việc. Hãy xem lý do trong {log}.")
    saved = _saved(root)
    return f"http://127.0.0.1:{saved['port']}/#{saved['key']}"


def open_dashboard(root: Path) -> str:
    address = ensure_server(root)
    webbrowser.open(address)
    return address.split("#")[0]
