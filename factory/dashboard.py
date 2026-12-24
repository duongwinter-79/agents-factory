"""The owner's dashboard: a page served only to this machine, where they talk to Claude and answer it.

Its key lives in this process and in the owner's browser tab, never in a file, because the assistant can read files.
Another program can only ask this server to open the page for the owner. The page can turn sending off, not on.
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
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from factory import connections, tasks
from factory.audit import append_event, read_events
from factory.files import write_whole
from factory.install import machine_kind
from factory.learning import AREAS, FACT_RE, coverage
from factory.paths import GUIDELINES_FILE, KILL_SWITCH_FILE, WORK
from factory.setup import load_profile, steps
from factory.state import load_state, write_owner_state
from factory.talk import ACTIONS, Talk, Talks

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
WAIT_SECONDS = 20
TICKET_SECONDS = 60
TABS = {"work", "chat"}
CLOSED = "Hãy mở lại trang này bằng biểu tượng Trợ lý."


def _build() -> str:
    """Changes when the program does, so an old server is replaced after an update."""
    return str(max(int(one.stat().st_mtime) for one in Path(__file__).parent.rglob("*.*") if one.suffix in {".py", ".html", ".css", ".js"}))


# --- what the page shows --------------------------------------------------------------------------


def overview(root: Path, talks: Talks) -> dict:
    shown = [
        {**task, "situation": tasks.situation(root, task, talks), "result": tasks.result(root, task["id"]),
         "files": tasks.files(root, task["id"]), "talked": bool(tasks.talk(root, task["id"], talks).items)}
        for task in tasks.load_all(root)
    ]
    return {
        "name": load_profile(root).get("name", ""),
        "sending": not load_state(root).kill_switch_on,
        "known": (root / GUIDELINES_FILE).is_file(),
        "ideas": _ideas(root),
        "tasks": shown,
        "chat": talks.get("chat").situation(),
    }


def _ideas(root: Path) -> list[str]:
    try:
        lines = (root / WORK / "tasks.md").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    return [match.group("text") for line in lines if (match := FACT_RE.match(line.strip()))][:5]


def knowledge(root: Path, _talks: Talks) -> dict:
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
        elif kind == "approval":
            text = ("Bạn đồng ý: " if done == "yes" else "Bạn từ chối: ") + str(one.get("title"))
        else:
            continue
        shown.append({"at": one.get("at"), "text": text, "real": kind == "external_action", "kind": kind, "result": done})
        if len(shown) == 100:
            break
    return shown


# --- what the page can do -------------------------------------------------------------------------


def _show_folder(path: Path) -> None:
    if machine_kind() == "windows":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if machine_kind() == "macos" else "xdg-open", str(path)])


def _talk(root: Path, key: str, talks: Talks) -> Talk:
    if key != "chat":
        tasks.load(root, key)
        return tasks.talk(root, key, talks)
    return talks.get("chat")


def act(root: Path, path: str, given: dict, talks: Talks) -> dict:
    parts = path.removeprefix("/api/").split("/")
    if parts == ["tasks"]:
        task = tasks.add(root, given.get("request"), str(given.get("due") or ""))
        if given.get("start"):
            try:
                tasks.start(root, task["id"], talks)
            except ValueError as exc:  # keep what the owner wrote
                return {"id": task["id"], "warning": f"Đã lưu việc nhưng chưa giao được. {exc}"}
        return {"id": task["id"]}
    if len(parts) == 3 and parts[0] == "tasks":
        task_id, what = parts[1], parts[2]
        tasks.load(root, task_id)
        if what == "start":
            tasks.start(root, task_id, talks)
        elif what == "tell":
            tasks.tell(root, task_id, given.get("text"), talks)
        elif what in {"done", "review"}:
            tasks.set_state(root, task_id, what)
        elif what == "folder":
            _show_folder(tasks.folder(root, task_id))
        elif what == "delete":
            tasks.delete(root, task_id, talks)
        else:
            raise tasks.TaskError("Không có thao tác này.")
        return {}
    if len(parts) == 3 and parts[0] == "talk":
        talk = _talk(root, parts[1], talks)
        if parts[2] == "answer":
            note = given.get("note")
            talk.answer(str(given.get("id")), given.get("yes") is True, note if isinstance(note, str) else "", given.get("answers"))
        elif parts[2] == "stop":
            talk.stop()
        elif parts[2] == "send" and parts[1] == "chat":
            talk.send(tasks._text(given.get("text")))
        elif parts[2] == "new" and parts[1] == "chat":
            talks.new_chat()
        else:
            raise tasks.TaskError("Không có thao tác này.")
        return {}
    if parts == ["sending-off"]:
        write_owner_state(root, KILL_SWITCH_FILE, "on\n", "owner")
        append_event(root, {"kind": "kill_switch", "result": "on", "actor": "owner"})
    elif parts == ["connect"] and given.get("service") in connections.SERVICES:
        message = connections.connect(str(given["service"]))
        talks.refresh()
        return {"message": message}
    else:
        raise tasks.TaskError("Không có thao tác này.")
    return {}


def setup_steps(root: Path, talks: Talks) -> dict:
    talks.refresh()  # the owner may just have connected a service
    return {"steps": [vars(one) for one in steps(root)], "services": list(connections.SERVICES)}


VIEWS = {
    "/api/overview": overview,
    "/api/knowledge": knowledge,
    "/api/activity": lambda root, _talks: {"events": activity(root)},
    "/api/setup": setup_steps,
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

    def _local(self) -> bool:
        """Another program on this machine. A web page cannot send this header here without being refused first."""
        return self._here() and self.headers.get("X-Local") == "1"

    def _allowed(self) -> bool:
        return self._here() and hmac.compare_digest((self.headers.get("X-Key") or "").encode(), self.server.key.encode())

    def do_GET(self) -> None:
        if self._here() and self.path in PAGES:
            name, kind = PAGES[self.path]
            return self._send(200, (WEB / name).read_bytes(), kind)
        if self._local() and self.path == "/api/ping":
            return self._json(200, {"build": self.server.build, "root": str(self.server.root), "busy": self.server.talks.busy()})
        if not self._allowed():
            return self._json(403, {"error": CLOSED})
        path, _, query = self.path.partition("?")
        if path == "/api/talk":
            return self._answer(lambda: self._listen(dict(urllib.parse.parse_qsl(query))))
        view = VIEWS.get(path)
        if not view:
            return self._json(404, {"error": "Không có trang này."})
        return self._answer(lambda: view(self.server.root, self.server.talks))

    def _listen(self, given: dict) -> dict:
        """Answers as soon as something new happens in one conversation."""
        talk = _talk(self.server.root, given.get("key", ""), self.server.talks)
        if given.get("log") == talk.log.stem:
            talk.wait(int(given.get("seen", -1)), WAIT_SECONDS)
        return talk.view(given.get("log", ""), int(given.get("from", 0)))

    def do_POST(self) -> None:
        local = self._local() and self.path in {"/api/open", "/api/quit"}
        if not (local or self._allowed() or (self._here() and self.path == "/api/enter")):
            return self._json(403, {"error": CLOSED})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if not 0 <= size <= MAX_BODY:
                return self._json(413, {"error": "Nội dung quá dài."})
            given = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            given = None
        if not isinstance(given, dict):
            return self._json(400, {"error": "Không đọc được yêu cầu."})
        if self.path == "/api/enter":
            key = self.server.enter(str(given.get("ticket") or ""))
            return self._json(200, {"key": key}) if key else self._json(403, {"error": CLOSED})
        if self.path == "/api/open":
            self.server.show(given.get("tab"))
            return self._json(200, {})
        if self.path == "/api/quit":
            self._json(200, {})
            threading.Thread(target=self.server.shutdown).start()
            return None

        def run() -> dict:
            with self.server.lock:  # one change at a time
                return act(self.server.root, self.path, given, self.server.talks)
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

    def __init__(self, root: Path, port: int = PORT) -> None:
        self.root, self.key, self.lock, self.build = root, secrets.token_urlsafe(24), threading.Lock(), _build()
        self.tickets: dict[str, float] = {}
        self.talks = Talks(root)
        try:
            super().__init__(("127.0.0.1", port), Handler)
        except OSError:
            super().__init__(("127.0.0.1", 0), Handler)
        self.talks.protect(self.server_port)

    def show(self, tab: object) -> None:
        """Opens the page for the owner. The address carries a ticket that works once, for a short time."""
        ticket, now = secrets.token_urlsafe(24), time.monotonic()
        self.tickets = {one: until for one, until in self.tickets.items() if until > now} | {ticket: now + TICKET_SECONDS}
        webbrowser.open(f"http://127.0.0.1:{self.server_port}/#{ticket}.{tab if tab in TABS else 'work'}")

    def enter(self, ticket: str) -> str:
        return self.key if self.tickets.pop(ticket, 0) > time.monotonic() else ""


def _port(root: Path) -> int:
    try:
        return int(json.loads((root / SERVER_FILE).read_text(encoding="utf-8"))["port"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def serve(root: Path) -> None:
    server = Server(root, _port(root) or PORT)
    path = root / SERVER_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps({"port": server.server_port}) + "\n")
    try:
        server.serve_forever()
    finally:
        server.talks.close()


def _ask(root: Path, path: str, given: dict | None = None) -> dict | None:
    port = _port(root)
    if not port:
        return None
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", headers={"X-Local": "1"}, data=None if given is None else json.dumps(given).encode(),
    )
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=5) as answer:
            return json.loads(answer.read())
    except (OSError, ValueError):
        return None


def running(root: Path) -> dict | None:
    """What the server of this folder says about itself; None when it is closed."""
    answer = _ask(root, "/api/ping")
    return answer if answer and answer.get("root") == str(root) else None


def quit_server(root: Path) -> bool:
    if not running(root) or _ask(root, "/api/quit", {}) is None:
        return False
    for _ in range(40):
        if not running(root):
            return True
        time.sleep(0.1)
    return True


def ensure_server(root: Path) -> None:
    answer = running(root)
    # After an update the old server is replaced, but never while it is working.
    if answer and answer.get("build") != _build() and not answer.get("busy"):
        quit_server(root)
        answer = None
    if answer:
        return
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
            return
    raise tasks.TaskError(f"Chưa mở được Sổ việc. Hãy xem lý do trong {log}.")


def open_dashboard(root: Path, tab: str = "work") -> None:
    ensure_server(root)
    _ask(root, "/api/open", {"tab": tab})
