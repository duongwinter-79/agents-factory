"""The owner's dashboard: a page served only to this machine, where they talk to Claude and answer it.

Its key lives in this process and in the owner's browser tab, never in a file, because the assistant can read files.
Another program can only ask this server to open the page for the owner. The page can turn sending off by itself; turning
it on also takes a yes in a window of Windows itself, which no web page can press.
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
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from factory import account, assistant, attachments, connections, customers, dialogs, expenses, learning, mail_templates, mail_watch, messages, page, page_desk, page_inbox, reply_edits, tasks
from factory.audit import SENT as SENT_FOR_REAL
from factory.audit import append_event, audit_path, events_on, read_events
from factory.clock import today_iso
from factory.files import write_whole
from factory.folders import allow_folder, allowed_folders, forbid_folder, usual_folders
from factory.install import machine_kind
from factory.learning import AREAS, FACT_RE, coverage
from factory.paths import GUIDELINES_FILE, KILL_SWITCH_FILE, WORK
from factory.labels import said
from factory.promote import check_promotion, demote, owner_promote
from factory.setup import load_profile, save_profile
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
         "files": tasks.files(root, task["id"]), "talked": bool(tasks.talk(root, task["id"], talks).items),
         **({"kept": mail_templates.kept(root, task["template"], tasks.result(root, task["id"]))} if task.get("template") else {})}
        for task in tasks.load_all(root)
    ]
    return {
        "name": load_profile(root).get("name", ""),
        "sending": not load_state(root).kill_switch_on,
        "known": (root / GUIDELINES_FILE).is_file(),
        "ideas": _ideas(root),
        "tasks": shown,
        "chat": talks.get("chat").situation(),
        "today": today(root),
        "mail": mail_watch.show(root, talks),
        "page": page_desk.overview(root),
        "customers": customers.overview(root),
    }


SENT = frozenset({"send_message", "send_draft", "reply", "reply_all", "forward"})
_counted: dict[Path, tuple] = {}


def today(root: Path) -> dict:
    """The day's status, counted from the log and never from what the assistant says. Read again only when the log has changed."""
    path, day = audit_path(root), today_iso()
    try:
        mark = (day, path.stat().st_mtime_ns, path.stat().st_size)
    except OSError:
        return {"mail": 0, "sent": 0, "refused": 0, "done": 0, "auto": 0, "answered": 0, "posts": 0}
    if _counted.get(root, (None,))[0] != mark:
        events = [(one.get("kind"), one.get("result"), one.get("tool")) for one in events_on(root, day)]
        _counted[root] = (mark, {
            "mail": sum(kind == "mail_task" for kind, _, _ in events),
            "sent": sum(kind == "external_action" and tool in SENT for kind, _, tool in events),
            "refused": sum(kind == "approval" and result == "no" for kind, result, _ in events),
            "done": sum(kind == "task" and result == "done" for kind, result, _ in events),
            **_page_counts(events_on(root, day)),
        })
    return _counted[root][1]


def _page_counts(events: list[dict]) -> dict:
    sent = [one for one in events if one.get("kind") == "send" and one.get("result") == SENT_FOR_REAL]
    posts = sum(one.get("source") == "facebook_post" for one in sent)
    auto = sum(one.get("lane") == "auto" for one in sent)
    return {"posts": posts, "auto": auto, "answered": len(sent) - posts - auto}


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
        areas.append({
            "key": key, "title": area.title, "ask": area.ask, "enough": bool(state and state.enough(area)), "optional": not area.needed,
            "lines": learning.read_lines(place / f"{key}.md"),
        })
    guide = root / GUIDELINES_FILE
    return {"ready": bool(found and found.ready), "started": bool(found), "areas": areas, "draft": learning.draft(root),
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
        elif kind == "knowledge_changed":
            text = {"added": "Bạn thêm vào hiểu biết: ", "removed": "Bạn xóa bớt hiểu biết: "}.get(str(done), "Bạn sửa hiểu biết: ") + str(one.get("area"))
        elif kind == "reply_changed":
            said = {"added": "Bạn thêm", "removed": "Bạn xóa", "on": "Bạn bật", "off": "Bạn tắt"}.get(str(done), "Bạn sửa")
            text = f"{said} câu trả lời tự động: {one.get('title')}"
        elif kind in {"mail_template_changed", "post_template_changed"}:
            text = {"added": "Bạn thêm", "removed": "Bạn xóa"}.get(str(done), "Bạn sửa") + (" mẫu thư: " if kind.startswith("mail") else " mẫu bài đăng: ") + str(one.get("title"))
        elif kind == "send" and done == SENT_FOR_REAL:
            what = {"facebook_post": "Đăng một bài lên Page", "facebook_comment": "Trả lời một bình luận trên Page"}.get(str(one.get("source")), "Trả lời một khách trên Messenger")
            text = what + (", tự động bằng lời của bạn" if one.get("lane") == "auto" else ", sau khi bạn đồng ý")
        elif kind == "send_failed":
            text = f"Chưa gửi được lên Facebook: {one.get('reason')}"
        elif kind == "page_message":
            text = "Có tin nhắn hoặc bình luận mới trên Page"
        elif kind == "page_post":
            text = "Có bài đăng chờ bạn xem"
        elif kind == "page_connected":
            text = ("Bạn ngắt kết nối Page " if done == "removed" else "Bạn kết nối Page ") + str(one.get("title"))
        elif kind == "page_watch":
            text = "Bạn tắt việc tự kiểm tra Page" if done == "0" else f"Bạn cho Trợ lý kiểm tra Page mỗi {done} phút"
        elif kind == "page_check":
            text = "Trợ lý chưa đọc được hết tin trên Page"
        elif kind == "mode_change":
            text = "Bạn cho Trợ lý tự trả lời khách bằng lời của bạn" if one.get("mode") == "production" else "Trợ lý thôi tự trả lời khách, mọi câu trả lời lại chờ bạn"
        elif kind == "mail_watch":
            text = "Bạn tắt việc tự kiểm tra thư" if done == "0" else f"Bạn cho Trợ lý tự kiểm tra thư mỗi {done} phút"
        elif kind == "mail_task":
            text = f"Trợ lý thấy thư cần bạn: {one.get('title')}"
        elif kind == "mail_check" and done == "failed":
            text = "Trợ lý chưa kiểm tra được thư"
        elif kind == "task":
            text = ("Giao việc: " if done == "started" else "Xong việc: ") + str(one.get("title"))
        elif kind == "approval":
            text = ("Bạn đồng ý: " if done == "yes" else "Bạn từ chối: ") + str(one.get("title"))
        else:
            continue
        shown.append({"at": one.get("at"), "text": text, "real": kind == "external_action" or kind == "send", "kind": kind, "result": done})
        if len(shown) == 100:
            break
    return shown


def settings(root: Path, _talks: Talks) -> dict:
    profile, folders = load_profile(root), allowed_folders(root)
    here = machine_kind() == "windows"
    return {
        "name": profile.get("name", ""), "work": profile.get("work", ""), "model": account.load_model(root), "windows": here,
        "folders": [str(one) for one in folders], "usual": [str(one) for one in usual_folders() if one.resolve() not in folders],
        "watch": {"minutes": mail_watch.load(root)["minutes"], "choices": mail_watch.MINUTES},
        "links": {kind: assistant.has_links(kind) for kind in assistant.PLACES} if here else {},
    }


def _templates(root: Path) -> dict:
    try:
        return {"templates": mail_templates.load(root), "templates_problem": ""}
    except ValueError as exc:
        return {"templates": [], "templates_problem": said(exc)}


def claude(root: Path, _talks: Talks) -> dict:
    with ThreadPoolExecutor() as pool:  # each question starts Claude Code, which takes seconds
        version, signed_in, more = pool.submit(connections.claude_version), pool.submit(connections.signed_in), pool.submit(account.ask, root)
        return {"version": ".".join(str(one) for one in version.result() or ()), "signed_in": signed_in.result(), **more.result()}


def services(_root: Path, talks: Talks) -> dict:
    talks.refresh()  # the owner may just have connected one
    found = connections.list_connections()
    known = [
        {"key": key, "title": one.title, "use": one.use, "state": connections.service_state(key, found)}
        for key, one in connections.SERVICES.items()
    ]
    return {"asked": found is not None, "services": known, "others": connections.others(found or [])}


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
        task = tasks.add(root, given.get("request"), str(given.get("due") or ""), files=given.get("files"))
        if given.get("start"):
            try:
                tasks.start(root, task["id"], talks)
            except ValueError as exc:  # keep what the owner wrote
                return {"id": task["id"], "warning": f"Đã lưu việc nhưng chưa giao được. {said(exc)}"}
        return {"id": task["id"]}
    if len(parts) == 3 and parts[0] == "tasks":
        task_id, what = parts[1], parts[2]
        tasks.load(root, task_id)
        if what == "start":
            tasks.start(root, task_id, talks)
        elif what == "tell":
            tasks.tell(root, task_id, given.get("text"), talks, given.get("files"))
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
            files = [one.relative_to(root).as_posix() for one in attachments.find(root, given.get("files"))]
            text = tasks._text(given.get("text") or ("Bạn xem giúp tôi tài liệu gửi kèm." if files else ""))
            talk.send(text + attachments.explain(files), shown=text, files=files)
        elif parts[2] == "new" and parts[1] == "chat":
            talks.new_chat()
        elif parts[2] == "open" and parts[1] == "chat":
            talks.open_chat(given.get("id"))
        elif parts[2] == "delete" and parts[1] == "chat":
            talks.delete_chat(given.get("id"))
        else:
            raise tasks.TaskError("Không có thao tác này.")
        return {}
    if parts == ["sending-off"]:
        write_owner_state(root, KILL_SWITCH_FILE, "on\n", "owner")
        append_event(root, {"kind": "kill_switch", "result": "on", "actor": "owner"})
    elif parts == ["connect"]:
        message = connections.connect(_words(given, "service"), _words(given, "url") or None)
        talks.refresh()
        return {"message": message}
    elif parts == ["connections-page"]:
        webbrowser.open(connections.CONNECTORS_PAGE)
    elif parts == ["files", "remove"]:
        attachments.forget(root, _words(given, "ref"))
    elif parts[0] == "knowledge":
        _change_knowledge(root, parts[1:], given, talks)
    elif parts[0] == "replies":
        return _change_reply(root, parts[1:], given)
    elif parts == ["mail-check"]:
        mail_watch.ask_now(root, talks)
    elif parts[0] == "page":
        return _change_page(root, parts[1:], given)
    elif parts[0] == "customers":
        _change_customer(root, parts[1:], given)
    elif parts == ["expenses", "folder"]:
        expenses.load(root, _words(given, "id"))
        _show_folder(expenses.folder(root, _words(given, "id")))
    elif parts == ["mail-templates", "save"]:
        mail_templates.save(root, _words(given, "case"), _words(given, "text"), _words(given, "id"))
    elif parts == ["mail-templates", "delete"]:
        mail_templates.remove(root, _words(given, "id"))
    elif parts[0] == "settings":
        _change_setting(root, parts[1:], given, talks)
    else:
        raise tasks.TaskError("Không có thao tác này.")
    return {}


def _words(given: dict, key: str) -> str:
    value = given.get(key)
    return value.strip() if isinstance(value, str) else ""


def _change_knowledge(root: Path, parts: list[str], given: dict, talks: Talks) -> None:
    if parts == ["guidelines"]:
        learning.save_guidelines(root, _words(given, "text"))
    elif parts in (["accept"], ["discard"]):
        if talks.get("chat").working:
            raise tasks.TaskError("Trợ lý còn đang làm trong cuộc trò chuyện. Hãy đợi nó xong rồi quyết định.")
        learning.accept(root) if parts == ["accept"] else learning.discard(root)
    elif len(parts) == 2 and parts[1] == "add":
        learning.add_facts(root, parts[0], _words(given, "text"))
    elif len(parts) == 2 and parts[1] == "change":
        learning.change_line(root, parts[0], _words(given, "line"), _words(given, "text"))
    else:
        raise tasks.TaskError("Không có thao tác này.")
    talks.refresh()  # Claude reads what it knows when it starts


def _change_reply(root: Path, parts: list[str], given: dict) -> dict:
    if parts == ["save"]:
        reply_edits.save(root, _words(given, "questions"), _words(given, "text"), _words(given, "id"))
    elif parts == ["switch"]:
        reply_edits.switch(root, _words(given, "id"), given.get("on") is True)
    elif parts == ["delete"]:
        reply_edits.remove(root, _words(given, "id"))
    elif parts == ["try"]:
        return reply_edits.try_out(root, _words(given, "text"))
    else:
        raise tasks.TaskError("Không có thao tác này.")
    return {}


def _change_customer(root: Path, parts: list[str], given: dict) -> None:
    one = _words(given, "id")
    if parts == ["sent"]:
        messages.sent(root, one, _words(given, "draft"), _words(given, "text"))
    elif parts == ["drop"]:
        messages.drop(root, one, _words(given, "draft"))
    elif parts == ["next"]:
        customers.follow_up(root, one, _words(given, "date"), _words(given, "what"))
    elif parts == ["delete"]:
        customers.remove(root, one)
    else:
        raise tasks.TaskError("Không có thao tác này.")


def _change_page(root: Path, parts: list[str], given: dict) -> dict:
    if parts == ["check"]:
        page_inbox.ask_now(root)
    elif parts == ["connect"]:
        return page.connect(root, _words(given, "key"), _words(given, "app"), _words(given, "secret"), _words(given, "page"))
    elif parts == ["disconnect"]:
        page.disconnect(root)
    elif parts == ["watch"]:
        page.set_minutes(root, given.get("minutes"))
    elif parts == ["answer"]:
        page_desk.answer(root, _words(given, "id"), _words(given, "seen"), _words(given, "text"))
    elif parts == ["dismiss"]:
        page_desk.dismiss(root, _words(given, "id"))
    elif parts == ["publish"]:
        page_desk.publish(root, _words(given, "text"), _words(given, "link"))
    elif parts == ["wrong"]:
        page_desk.judge_wrong(root, _words(given, "id"))
    elif parts == ["live-off"]:
        demote(root, actor="owner", reason="chủ chuyển về thử nghiệm")
    elif parts == ["template-save"]:
        mail_templates.save(root, _words(given, "case"), _words(given, "text"), _words(given, "id"), kind="post")
    elif parts == ["template-delete"]:
        mail_templates.remove(root, _words(given, "id"), kind="post")
    else:
        raise tasks.TaskError("Không có thao tác này.")
    return {}


def _change_setting(root: Path, parts: list[str], given: dict, talks: Talks) -> None:
    if parts == ["profile"]:
        save_profile(root, name=_words(given, "name"), work=_words(given, "work"))
    elif parts == ["model"]:
        account.save_model(root, given.get("value"))
        talks.refresh()
    elif parts == ["mail-watch"]:
        mail_watch.set_minutes(root, given.get("minutes"))
    elif parts == ["allow-folder"]:
        allow_folder(root, _words(given, "folder"))
    elif parts == ["forbid-folder"]:
        forbid_folder(root, _words(given, "folder"))
    elif len(parts) == 1 and parts[0] in assistant.PLACES:
        assistant.set_links(root, parts[0], given.get("on") is True)
    else:
        raise tasks.TaskError("Không có thao tác này.")


# --- what a person has to confirm in a window outside the page ------------------------------------


def allow_sending(root: Path) -> dict:
    if machine_kind() != "windows":
        raise tasks.TaskError("Trên máy này, bạn hãy tự chạy ./kill-switch --off trong terminal để cho phép gửi.")
    more = "\n\nBạn đang ở chế độ chính thức, nên Trợ lý còn tự gửi những câu trả lời tự động bạn đã duyệt mà không hỏi lại." if load_state(root).mode == "production" else ""
    if not dialogs.confirm_box("Trợ lý: cho phép gửi", (
        "Cho phép Trợ lý gửi thư và thay đổi dữ liệu trong các dịch vụ đã kết nối?\n\n"
        f"Trước mỗi lần gửi hoặc thay đổi, Trợ lý vẫn dừng lại để hỏi bạn.{more}\n\n"
        "Bấm Yes (Có) để cho phép. Nếu bạn không vừa bấm nút này trong Sổ việc, hãy bấm No (Không)."
    )):
        return {"warning": "Chưa thay đổi gì. Trợ lý vẫn chỉ đọc và soạn."}
    write_owner_state(root, KILL_SWITCH_FILE, "off\n", "owner")
    append_event(root, {"kind": "kill_switch", "result": "off", "actor": "owner"})
    return {"message": "Đã cho phép gửi. Trợ lý vẫn hỏi bạn trước mỗi lần."}


def go_live(root: Path) -> dict:
    if not check_promotion(root)["ready"]:
        raise tasks.TaskError("Chưa đủ điều kiện. Hãy xem các mục còn thiếu ở trang Facebook.")
    if not dialogs.confirm_box("Trợ lý: tự trả lời khách", (
        f"Cho phép Trợ lý tự trả lời khách trên Page {page.saved(root).get('name', '')}?\n\n"
        "Trợ lý chỉ tự gửi những câu trả lời chính bạn đã viết và đã duyệt. Tin khác vẫn chờ bạn.\n\n"
        "Bấm Yes (Có) để cho phép. Nếu bạn không vừa bấm nút này trong Sổ việc, hãy bấm No (Không)."
    )):
        return {"warning": "Chưa thay đổi gì. Mọi câu trả lời vẫn chờ bạn."}
    owner_promote(root)
    return {"message": "Từ giờ, Trợ lý tự trả lời những câu khớp với lời bạn đã viết."}


def pick_folder(_root: Path) -> dict:
    """Only which folder: the page asks the owner before the assistant may read it."""
    return {"folder": dialogs.pick_folder("Chọn thư mục tài liệu cho Trợ lý xem")}


WINDOWS = {"/api/sending-on": allow_sending, "/api/page/live-on": go_live, "/api/settings/pick-folder": pick_folder}


VIEWS = {
    "/api/overview": overview,
    "/api/knowledge": knowledge,
    "/api/replies": lambda root, _talks: {**reply_edits.show(root), **_templates(root)},
    "/api/page": lambda root, _talks: page_desk.show(root),
    "/api/customers": lambda root, _talks: customers.view(root),
    "/api/expenses": lambda root, _talks: expenses.view(root),
    "/api/activity": lambda root, _talks: {"events": activity(root)},
    "/api/connections": services,
    "/api/settings": settings,
    "/api/claude": claude,
    "/api/chats": lambda _root, talks: {"chats": talks.chats()},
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
            self._skip()
            return self._json(403, {"error": CLOSED})
        path, _, query = self.path.partition("?")
        if path == "/api/files":
            return self._answer(lambda: self._receive(dict(urllib.parse.parse_qsl(query)).get("name", "")))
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

        if self.path in WINDOWS:
            return self._answer(lambda: self._in_a_window(WINDOWS[self.path]))

        def run() -> dict:
            with self.server.lock:  # one change at a time
                return act(self.server.root, self.path, given, self.server.talks)
        return self._answer(run)

    def _skip(self) -> None:
        """Windows may cut the connection before the answer arrives when a request was not read to its end."""
        size = self.headers.get("Content-Length") or "0"
        if size.isdigit() and int(size) <= MAX_BODY:
            self.rfile.read(int(size))

    def _receive(self, name: str) -> dict:
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = 0
        if size > attachments.MAX_BYTES:
            self.close_connection = True
            raise attachments.AttachmentError(f"File {name} lớn hơn {attachments.MAX_BYTES // 1024 // 1024} MB.")
        return attachments.save(self.server.root, name, self.rfile.read(max(size, 0)))

    def _in_a_window(self, run) -> dict:
        """Waits for a person, so it must not hold up the rest of the page. One window at a time."""
        if not self.server.window.acquire(blocking=False):
            raise tasks.TaskError("Một hộp xác nhận đang mở trên màn hình. Hãy trả lời hộp đó trước.")
        try:
            return run(self.server.root)
        finally:
            self.server.window.release()

    def _answer(self, make) -> None:
        try:
            self._json(200, make())
        except ValueError as exc:
            self._json(400, {"error": said(exc)})
        except OSError as exc:
            self._json(500, {"error": said(exc)})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows, reuse would let a second program share the port.
    allow_reuse_address = os.name != "nt"

    def __init__(self, root: Path, port: int = PORT) -> None:
        self.root, self.key, self.lock, self.build = root, secrets.token_urlsafe(24), threading.Lock(), _build()
        self.window = threading.Lock()
        self.tickets: dict[str, float] = {}
        self.talks = Talks(root)
        try:
            super().__init__(("127.0.0.1", port), Handler)
        except OSError:
            super().__init__(("127.0.0.1", 0), Handler)
        self.talks.protect(self.server_port)
        mail_watch.Watch(root, self.talks)
        threading.Thread(target=page_inbox.watch, args=(root, self.talks.closing), daemon=True).start()

    def show(self, tab: object) -> None:
        webbrowser.open(self.address(tab))

    def address(self, tab: object = "work") -> str:
        """Where the owner's page is. The address carries a ticket that works once, for a short time."""
        ticket, now = secrets.token_urlsafe(24), time.monotonic()
        self.tickets = {one: until for one, until in self.tickets.items() if until > now} | {ticket: now + TICKET_SECONDS}
        return f"http://127.0.0.1:{self.server_port}/#{ticket}.{tab if tab in TABS else 'work'}"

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
