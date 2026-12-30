"""Conversations with Claude Code that the dashboard shows, in place of a terminal.

Each conversation is one `claude -p` process that takes messages and sends back events as JSON lines. When Claude
needs a yes, a no or an answer, it asks here and waits. What the owner sees is kept in one .jsonl file per
conversation, so it survives closing the page, and Claude Code itself remembers the rest under its session id.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from factory import attachments
from factory.account import load_model
from factory.audit import append_event
from factory.clock import OWNER_TZ, isoformat
from factory.labels import VIETNAMESE, said
from factory.outward import is_action, parse
from factory.paths import REPO_ROOT
from factory.state import load_state
from factory.usage import record_windows, windows_from_event

SETTINGS_FILE = "state/claude-settings.json"
MAIL_SETTINGS_FILE = "state/claude-mail-settings.json"
# While nobody is there, Claude may not change what the assistant knows or open web pages, whatever a message says.
NOT_ALONE = ("profile", "setup", "init", "learn", "allow-folder", "connect", "post", "expense", "customer")
CHATS = "state/chats"
CHAT_RE = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
MAX_CHATS = 200
RECALLED = 30_000  # characters of an old conversation given back to a Claude Code that forgot it
IDLE_SECONDS = {"chat": 900, "task": 120, "mail": 120}
STOP_SECONDS = 10
MAX_TEXT = 20_000
# Tools that only organise Claude's own work.
QUIET = frozenset({"ToolSearch", "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TaskOutput", "AskUserQuestion", "ExitPlanMode"})
# Tools that could press the owner's buttons on this very page.
SCREEN_TOOLS = ("mcp__claude-in-chrome", "mcp__computer-use", "mcp__Claude_Browser")
ACTIONS = {
    "send_message": "Gửi thư", "send_draft": "Gửi thư nháp", "reply": "Trả lời thư", "reply_all": "Trả lời tất cả",
    "forward": "Chuyển tiếp thư", "create_draft": "Tạo thư nháp", "update_draft": "Sửa thư nháp",
    "trash_thread": "Chuyển thư vào thùng rác", "trash_message": "Chuyển thư vào thùng rác",
}
FIELDS = {
    "to": "Người nhận", "toRecipients": "Người nhận", "cc": "Đồng gửi", "ccRecipients": "Đồng gửi", "bcc": "Gửi ẩn",
    "bccRecipients": "Gửi ẩn", "subject": "Tiêu đề", "body": "Nội dung", "htmlBody": "Nội dung (HTML)", "attachments": "File đính kèm",
    "command": "Lệnh", "description": "Mục đích", "file_path": "File", "content": "Nội dung", "old_string": "Đoạn cũ",
    "new_string": "Đoạn mới", "url": "Địa chỉ", "plan": "Kế hoạch",
}
LOCAL_ACTIONS = {
    "Bash": "Chạy một lệnh trên máy", "PowerShell": "Chạy một lệnh trên máy", "Write": "Ghi một file", "Edit": "Sửa một file",
    "WebFetch": "Mở một trang web", "ExitPlanMode": "Bắt đầu làm theo kế hoạch",
}


class TalkError(ValueError):
    pass


def service_name(server: str) -> str:
    if server.startswith("plugin_"):  # plugin_slack_slack: the plugin, then its server
        return " ".join(dict.fromkeys(server.split("_")[1:]))
    return server.removeprefix("claude_ai_").replace("_", " ")


def step(tool: str, given: dict) -> dict | None:
    """One line telling the owner what Claude is doing."""
    if tool in QUIET:
        return None
    name = Path(str(given.get("file_path") or "")).name
    if parsed := parse({"tool_name": tool}):
        text, detail = f"Dùng {service_name(parsed[0])}", ACTIONS.get(parsed[1], parsed[1].replace("_", " "))
    elif tool in {"Bash", "PowerShell"}:
        text, detail = "Chạy lệnh trên máy", given.get("command")
    elif tool in {"Glob", "Grep"}:
        text, detail = "Tìm trong tài liệu", given.get("pattern")
    else:
        text, detail = {
            "Read": ("Đọc tài liệu", name), "Write": ("Ghi tài liệu", name), "Edit": ("Sửa tài liệu", name),
            "WebSearch": ("Tìm trên Internet", given.get("query")), "WebFetch": ("Đọc trang web", given.get("url")),
            "Skill": ("Dùng kỹ năng", given.get("skill")), "Agent": ("Chia việc cho trợ lý phụ", given.get("description")),
        }.get(tool, ("Dùng công cụ", tool))
    return {"kind": "step", "text": text, "detail": str(detail or "")[:300]}


def ask_view(request_id: str, tool: str, given: dict, reason: str) -> dict:
    """What the owner reads before answering. Every value is shown: nothing may be agreed to unseen."""
    if tool == "AskUserQuestion":
        return {"id": request_id, "kind": "question", "title": "Trợ lý hỏi bạn", "questions": given.get("questions") or []}
    parsed = parse({"tool_name": tool})
    if parsed:
        title = ACTIONS.get(parsed[1]) or f"{service_name(parsed[0])}: {parsed[1].replace('_', ' ')}"
    else:
        title = LOCAL_ACTIONS.get(tool, f"Dùng công cụ {tool}")
    fields = [
        {"name": FIELDS.get(key, key), "value": value if isinstance(value, str) else ", ".join(value)
         if isinstance(value, list) and all(isinstance(one, str) for one in value) else json.dumps(value, ensure_ascii=False, indent=1)}
        for key, value in given.items() if value not in (None, "", [], {})
    ]
    return {"id": request_id, "kind": "approve", "title": title, "where": service_name(parsed[0]) if parsed else "", "reason": reason if parsed and VIETNAMESE.search(reason) else "", "fields": fields}


def command(root: Path, session: str, settings: str = SETTINGS_FILE) -> list[str]:
    """Nothing the owner writes is ever part of this command; it all goes through standard input."""
    model = load_model(root)
    program = shutil.which("claude")
    if not program:
        raise TalkError("Máy chưa có Claude Code. Hãy chạy lại lệnh cài đặt.")
    return [
        program, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
        "--permission-prompt-tool", "stdio", "--settings", str(root / settings), *(["--model", model] if model else []), *(["--resume", session] if session else []),
    ]


class Talk:
    def __init__(self, root: Path, log: Path, kind: str) -> None:
        self.root, self.log, self.kind = root, log, kind
        self.changed = threading.Condition(threading.RLock())
        self.items: list[dict] = []
        self.asks: dict[str, dict] = {}
        self.version, self.live, self.working, self.last = 0, "", False, time.monotonic()
        self.process: subprocess.Popen | None = None
        self.session, self.errors, self.stale, self.halting = "", "", False, False
        self.sent: list[str] = []
        if log.is_file():
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    self._keep(json.loads(line))
                except (ValueError, TypeError, AttributeError):
                    continue

    # --- what happened --------------------------------------------------------------------------

    def _keep(self, item: dict) -> None:
        if item["kind"] == "session":
            self.session = str(item["id"])
        else:
            self.items.append(item)

    def _add(self, kind: str, **more: object) -> None:
        item = {"kind": kind, "at": isoformat(), **more}
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
        self._keep(item)
        self._touch()

    def _touch(self) -> None:
        self.version += 1
        self.last = time.monotonic()
        self.changed.notify_all()

    @property
    def finished(self) -> bool:
        """The last thing asked was carried through, rather than stopped or cut short."""
        last = next((one for one in reversed(self.items) if one["kind"] in {"user", "end"}), None)
        return bool(last and last["kind"] == "end" and last.get("ok"))

    def situation(self) -> str:
        with self.changed:
            if self.asks:
                return "approve" if any(one["view"]["kind"] == "approve" for one in self.asks.values()) else "ask"
            return "doing" if self.working else "review" if self.finished else "stopped"

    def view(self, log: str = "", start: int = 0) -> dict:
        """Only what is new to a page that already shows this conversation up to an item."""
        with self.changed:
            start = start if log == self.log.stem and 0 <= start <= len(self.items) else 0
            return {
                "id": self.log.stem, "version": self.version, "start": start, "items": self.items[start:], "live": self.live,
                "working": self.working, "asks": [one["view"] for one in self.asks.values()],
            }

    def wait(self, seen: int, seconds: float) -> None:
        """Returns when something new happened, or after a while."""
        with self.changed:
            self.changed.wait_for(lambda: self.version != seen, timeout=seconds)
        time.sleep(0.06)  # a burst of words arrives as one update

    # --- what the owner does --------------------------------------------------------------------

    def send(self, text: str, shown: str = "", files: list[str] | None = None) -> None:
        """The files are only shown with the message; the text has to say where they are."""
        with self.changed:
            if self.asks:
                raise TalkError("Trợ lý đang chờ bạn trả lời ở trên. Hãy trả lời trước rồi nhắn tiếp.")
            if self.stale and not self.working:
                self.close()
            if not self.process or self.process.poll() is not None:
                self._launch()
            self.working, self.sent = True, [*self.sent, text]
            self._add("user", text=shown or text, **({"files": files} if files else {}))
            self._write({"type": "user", "message": {"role": "user", "content": text}})

    def answer(self, request_id: str, yes: bool, note: str = "", answers: object = None) -> None:
        with self.changed:
            ask = self.asks.get(request_id)
            if not ask:
                raise TalkError("Yêu cầu này không còn chờ bạn nữa.")
            view, given = ask["view"], ask["input"]
            if view["kind"] == "question" and yes:
                known = [str(one.get("question")) for one in view["questions"]]
                chosen = {one: str(answers.get(one) or "").strip()[:MAX_TEXT] for one in known} if isinstance(answers, dict) else {}
                if not known or not all(chosen.get(one) for one in known):
                    raise TalkError("Hãy trả lời hết các câu hỏi trước.")
                reply = {"behavior": "allow", "updatedInput": {**given, "answers": chosen}}
                self._add("decided", yes=True, asked=True, text="\n".join(f"{one}\n{chosen[one]}" for one in known))
            elif view["kind"] == "question":
                reply = {"behavior": "deny", "message": "Chủ không muốn trả lời câu này."}
                self._add("decided", yes=False, text="Bạn bỏ qua câu hỏi")
            else:
                parsed = parse({"tool_name": ask["tool"]})
                if yes and parsed and is_action(*parsed) and load_state(self.root).kill_switch_on:
                    raise TalkError("Bạn vừa dừng mọi thao tác gửi, nên không đồng ý được nữa. Hãy chọn Từ chối.")
                # The input Claude Code sent, never one the page sends back.
                reply = {"behavior": "allow", "updatedInput": given} if yes else {
                    "behavior": "deny", "message": "Chủ không đồng ý thao tác này." + (f" Chủ nói: {note.strip()[:MAX_TEXT]}" if note.strip() else ""),
                }
                self._add("decided", yes=yes, text=view["title"] + (f"\n{note.strip()}" if note.strip() and not yes else ""))
                append_event(self.root, {"kind": "approval", "result": "yes" if yes else "no", "tool": ask["tool"], "title": view["title"]})
            del self.asks[request_id]
            self._write({"type": "control_response", "response": {"subtype": "success", "request_id": request_id, "response": reply}})
            self._touch()

    def stop(self) -> None:
        """Ask Claude to stop, and close it if it does not."""
        with self.changed:
            if not self.working:
                return
            process, self.halting = self.process, True
            self._write({"type": "control_request", "request_id": f"stop-{self.version}", "request": {"subtype": "interrupt"}})

        def insist() -> None:
            with self.changed:
                still = self.working and self.process is process
            if still:
                process.kill()
        timer = threading.Timer(STOP_SECONDS, insist)
        timer.daemon = True
        timer.start()

    def rest(self) -> None:
        with self.changed:
            if self.process and not self.working and time.monotonic() - self.last > IDLE_SECONDS[self.kind]:
                self.close()

    def close(self) -> None:
        """End the process. The conversation continues from its session when the owner writes again."""
        with self.changed:
            process, self.process, self.stale = self.process, None, False
            if self.working:
                self._ended(False, "")
        if process and process.poll() is None:
            try:
                process.stdin.close()
                process.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                process.kill()

    # --- the process ----------------------------------------------------------------------------

    def _launch(self) -> None:
        self.errors, self.stale, self.sent = "", False, []
        options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        try:
            process = subprocess.Popen(
                command(self.root, self.session, *([MAIL_SETTINGS_FILE] if self.kind == "mail" else [])), cwd=self.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                encoding="utf-8", errors="replace", **options,
            )
        except OSError as exc:
            raise TalkError("Không chạy được Claude Code. Hãy chạy lại .\\setup.cmd để kiểm tra.") from exc
        self.process = process
        threading.Thread(target=self._listen, args=(process,), daemon=True).start()
        threading.Thread(target=self._collect_errors, args=(process,), daemon=True).start()

    def _write(self, message: dict) -> None:
        try:
            self.process.stdin.write(json.dumps(message) + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError, AttributeError) as exc:
            raise TalkError("Phiên làm việc vừa đóng. Hãy thử lại.") from exc

    def _collect_errors(self, process: subprocess.Popen) -> None:
        with process.stderr:
            for line in process.stderr:
                if process is self.process:
                    self.errors = (self.errors + line)[-2000:]

    def _listen(self, process: subprocess.Popen) -> None:
        with process.stdout:
            for line in process.stdout:  # read to the end, even when closed, so the process can finish writing
                try:
                    message = json.loads(line)
                except ValueError:
                    continue
                with self.changed:
                    if process is not self.process:
                        continue
                    try:
                        self._hear(message)
                    except (TalkError, AttributeError, KeyError, TypeError) as exc:
                        self.errors = f"{self.errors}{type(exc).__name__}: {exc}\n"[-2000:]
        process.wait()
        with contextlib.suppress(OSError):
            process.stdin.close()
        with self.changed:
            if process is self.process:
                self.process = None
                if self.working:
                    self._ended(False, "" if self.halting else self.errors.strip() or "Claude Code dừng đột ngột.")

    def _hear(self, message: dict) -> None:
        kind, inner = message.get("type"), message.get("parent_tool_use_id")
        if kind == "system" and message.get("subtype") == "init":
            if message.get("session_id") and message["session_id"] != self.session:
                self._add("session", id=message["session_id"])
        elif kind == "stream_event" and not inner:
            event = message.get("event") or {}
            if event.get("type") == "message_start":
                self.working, self.live = True, ""
            elif event.get("type") == "content_block_delta" and event["delta"].get("type") == "text_delta":
                self.live += event["delta"]["text"]
                self._touch()
        elif kind == "assistant":
            for block in message["message"].get("content") or []:
                if block.get("type") == "text" and not inner and block["text"].strip():
                    self.live = ""
                    self._add("said", text=block["text"])
                elif block.get("type") == "tool_use":
                    given = block.get("input") or {}
                    if one := step(block["name"], given):
                        self._add(**one)
                    # Services connected just now are only seen by a fresh process.
                    self.stale |= bool(re.search(r"run-factory\S*\s+connect\s", str(given.get("command") or "")))
        elif kind == "control_request":
            self._asked(message["request_id"], message.get("request") or {})
        elif kind == "control_cancel_request":
            self.asks.pop(message.get("request_id"), None)
            self._touch()
        elif kind == "rate_limit_event":
            record_windows(self.root, {"rate_limits": windows_from_event(message.get("rate_limit_info"))})
        elif kind == "result":
            self._result(message)

    def _asked(self, request_id: str, request: dict) -> None:
        if request.get("subtype") != "can_use_tool":
            self._write({"type": "control_response", "response": {"subtype": "error", "request_id": request_id, "error": "Not supported here."}})
            return
        tool, given = str(request.get("tool_name")), request.get("input") or {}
        if self.kind == "mail":  # nobody is there to answer: reading mail goes on, everything else is refused
            parsed = parse({"tool_name": tool})
            reads = bool(parsed) and "gmail" in parsed[0].lower() and not is_action(*parsed)
            reply = {"behavior": "allow", "updatedInput": given} if reads else {"behavior": "deny", "message": "Lần kiểm tra theo lịch chỉ được đọc thư. Hãy ghi lại cho chủ thay vì tự làm."}
            self._write({"type": "control_response", "response": {"subtype": "success", "request_id": request_id, "response": reply}})
            return
        self.asks[request_id] = {"tool": tool, "input": given, "view": ask_view(request_id, tool, given, str(request.get("decision_reason") or ""))}
        self._touch()

    def _result(self, message: dict) -> None:
        text = str(message.get("result") or "").strip() or "\n".join(str(one) for one in message.get("errors") or [])
        failed = bool(message.get("is_error")) or message.get("subtype") != "success"
        if failed and self.session and self.sent and "No conversation found" in text + self.errors:
            self._add("session", id="")  # Claude Code no longer has it: start again with the same words and what was said
            words, self.process = self.sent[-1], None
            self._launch()
            self.sent = [words]
            self._write({"type": "user", "message": {"role": "user", "content": self._recall(words)}})
            return
        turn = next((index for index in range(len(self.items) - 1, -1, -1) if self.items[index]["kind"] == "user"), 0)
        if text and not failed and not any(one["kind"] == "said" for one in self.items[turn:]):
            self._add("said", text=text)  # built-in commands answer only here
        self._ended(not failed, text if failed and not self.halting else "")

    def _recall(self, words: str) -> str:
        last = max((index for index, one in enumerate(self.items) if one["kind"] == "user"), default=0)
        before = "\n\n".join(f"{'Chủ' if one['kind'] == 'user' else 'Trợ lý'}: {one['text']}" for one in self.items[:last] if one["kind"] in {"user", "said"})
        if not before or words.startswith("/"):
            return words
        return f"Cuộc trò chuyện này đã lâu nên bạn không còn nhớ. Dưới đây là phần đã trao đổi, lấy từ nhật ký:\n\n{before[-RECALLED:]}\n\nHết phần nhật ký. Chủ vừa nhắn tiếp:\n\n{words}"

    def _ended(self, ok: bool, problem: str) -> None:
        self.working, self.live, self.halting = False, "", False
        self.asks.clear()
        if re.search(r"/login|not logged in|authentication", problem, re.I):
            problem = "Claude Code chưa đăng nhập. Hãy chạy lại lệnh cài đặt để đăng nhập, rồi thử lại."
        elif re.search(r"hit your .*limit|limit reached", problem, re.I):
            problem = "Gói Claude của bạn đã hết hạn mức, nên Trợ lý phải dừng. Khi có hạn mức trở lại, bạn chỉ cần bảo nó làm tiếp. Trang Cài đặt cho biết khi nào có lại."
        if problem:
            self._add("error", text=said(problem, "Claude Code gặp lỗi nên đã dừng. Hãy nhắn lại để thử tiếp.")[:1000])
        self._add("end", ok=ok)


class Talks:
    """Every conversation of one running dashboard. The key is a task's id, "chat", or "mail" for the scheduled look at Gmail."""

    def __init__(self, root: Path) -> None:
        self.root, self.open, self.lock = root, {}, threading.Lock()
        files = self._logs()
        self.chat_log = files[0] if files else self._new_log()
        self.closing = threading.Event()
        threading.Thread(target=self._rest, daemon=True).start()

    def _new_log(self) -> Path:
        return self.root / CHATS / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.urandom(2).hex()}.jsonl"

    def _logs(self) -> list[Path]:
        """Newest first, by when something was last said."""
        found = [(one.stat().st_mtime, one.name, one) for one in (self.root / CHATS).glob("*.jsonl") if CHAT_RE.fullmatch(one.stem)]
        return [one for _when, _name, one in sorted(found, reverse=True)]

    def protect(self, port: int) -> None:
        """Settings for these conversations only. Claude may not call this page or drive a browser: the answers here must come from the owner."""
        rules = [f"{shell}(*{port}*)" for shell in ("Bash", "PowerShell")]
        rules += ["WebFetch(domain:127.0.0.1)", "WebFetch(domain:localhost)", *SCREEN_TOOLS]
        # Claude Code ignores this folder's own list until the owner has opened it once in a terminal. In this file a
        # path has to start from the drive, written //c/folder.
        here = "//" + self.root.resolve().as_posix().replace(":", "", 1).lstrip("/")
        project = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
        shared, asked, denied = ([re.sub(r"^(Edit|Read)\(/", lambda found: f"{found[1]}({here}/", one) for one in project[kind]] for kind in ("allow", "ask", "deny"))
        rules += denied
        shared += [f"Skill({one.parent.name})" for one in sorted((REPO_ROOT / ".claude" / "skills").glob("*/SKILL.md"))]
        alone = ["WebFetch", "WebSearch", *(f"{shell}(*run-factory* {one}*)" for shell in ("Bash", "PowerShell") for one in NOT_ALONE)]
        (self.root / SETTINGS_FILE).parent.mkdir(parents=True, exist_ok=True)
        for name, denied_ in ((SETTINGS_FILE, rules), (MAIL_SETTINGS_FILE, rules + alone)):
            (self.root / name).write_text(json.dumps({"language": "vietnamese", "permissions": {"allow": shared, "ask": asked, "deny": denied_}}, indent=1) + "\n", encoding="utf-8")

    def get(self, key: str, log: Path | None = None) -> Talk:
        with self.lock:
            if key not in self.open:
                self.open[key] = Talk(self.root, log or self.chat_log, "task" if log else "chat")
            return self.open[key]

    def begin(self, key: str, log: Path) -> Talk:
        """A conversation of the program's own, new each time and never answered by the owner."""
        self.forget(key)
        log.unlink(missing_ok=True)
        talk = Talk(self.root, log, "mail")
        with self.lock:
            self.open[key] = talk
        return talk

    def new_chat(self) -> None:
        old = self.get("chat")
        with self.lock:
            self.open.pop("chat", None)
            self.chat_log = self._new_log()
        old.close()

    def chats(self) -> list[dict]:
        """Every kept conversation, named after the first thing the owner said."""
        found = []
        for path in self._logs()[:MAX_CHATS]:
            with contextlib.suppress(OSError, ValueError, TypeError, AttributeError), path.open(encoding="utf-8", errors="replace") as lines:
                first = next((one for line in lines if (one := json.loads(line)).get("kind") == "user"), None)
                if first:
                    at = datetime.fromtimestamp(path.stat().st_mtime, OWNER_TZ)
                    found.append({"id": path.stem, "title": str(first["text"])[:200], "at": isoformat(at), "open": path == self.chat_log})
        return found

    def _chat(self, name: object) -> Path:
        path = self.root / CHATS / f"{name}.jsonl"
        if not (isinstance(name, str) and CHAT_RE.fullmatch(name) and path.is_file()):
            raise TalkError("Không tìm thấy cuộc trò chuyện này.")
        return path

    def open_chat(self, name: object) -> None:
        """Brings an old conversation back. The next message continues it."""
        path, now = self._chat(name), self.get("chat")
        if now.working:
            raise TalkError("Trợ lý đang trả lời trong cuộc trò chuyện hiện tại. Hãy đợi hoặc bấm Dừng trước.")
        if path == now.log:
            return
        with self.lock:
            self.open.pop("chat", None)
            self.chat_log = path
        now.close()

    def delete_chat(self, name: object) -> None:
        path = self._chat(name)
        if path == self.chat_log:
            if self.get("chat").working:
                raise TalkError("Trợ lý đang trả lời trong cuộc trò chuyện này. Hãy đợi hoặc bấm Dừng trước.")
            self.new_chat()
        for item in Talk(self.root, path, "chat").items:
            for one in item.get("files") or []:
                attachments.forget(self.root, one)
        path.unlink()

    def forget(self, key: str) -> None:
        with self.lock:
            talk = self.open.pop(key, None)
        if talk:
            talk.close()

    def working(self, key: str) -> bool:
        with self.lock:
            talk = self.open.get(key)
        return bool(talk and talk.working)

    def busy(self) -> bool:
        with self.lock:
            return any(one.working for one in self.open.values())

    def refresh(self) -> None:
        """Let every conversation see a service that was just connected."""
        with self.lock:
            for one in self.open.values():
                one.stale = True

    def close(self) -> None:
        self.closing.set()
        with self.lock:
            talks = list(self.open.values())
        waiting = [threading.Thread(target=one.close) for one in talks]
        for one in waiting:
            one.start()
        for one in waiting:
            one.join(6)

    def _rest(self) -> None:
        """An idle Claude Code still uses memory; it is woken again by the next message."""
        while not self.closing.wait(20):
            with self.lock:
                talks = list(self.open.values())
            for one in talks:
                one.rest()
