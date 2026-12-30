from __future__ import annotations

import contextlib
import http.client
import io
import json
import re
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from factory import account, attachments, connections, customers, dashboard, expenses, learning, messages, talk, tasks
from factory.audit import read_events
from factory.folders import check_allowed
from factory.init import ensure_local_skeleton
from factory.paths import REPO_ROOT
from factory.state import load_state
from factory.usage import latest_percents

FAKE = Path(__file__).parent / "fake_claude.py"


class Base(unittest.TestCase):
    """Runs real processes; only the program they start is a stand-in for Claude Code."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ensure_local_skeleton(self.root)
        self.sessions: list[str] = []
        patch = mock.patch.object(talk, "command", side_effect=self.command)
        patch.start()
        self.addCleanup(patch.stop)
        self.talks = talk.Talks(self.root)
        self.addCleanup(lambda: self.talks.close())

    def command(self, _root: Path, session: str, settings: str = "") -> list[str]:
        self.settings = settings
        self.sessions.append(session)
        return [sys.executable, "-X", "utf8", str(FAKE), *(["--resume", session] if session else [])]

    def until(self, test, one: talk.Talk) -> talk.Talk:
        end = time.monotonic() + 20
        while True:
            with one.changed:  # as the page does, never halfway through a change
                if test(one):
                    return one
            self.assertLess(time.monotonic(), end, f"{one.items} {one.errors}")
            time.sleep(0.01)

    def finish(self, one: talk.Talk) -> talk.Talk:
        return self.until(lambda it: not it.working, one)

    def last(self, one: talk.Talk, kind: str) -> dict:
        return next(it for it in reversed(one.items) if it["kind"] == kind)

    def situation(self, task_id: str) -> str:
        return tasks.situation(self.root, tasks.load(self.root, task_id), self.talks)

    def switch(self, value: str) -> None:
        (self.root / "state" / "kill_switch").write_text(value + "\n", encoding="utf-8")


class TalkTests(Base):
    def say(self, text: str) -> talk.Talk:
        chat = self.talks.get("chat")
        chat.send(text)
        return chat

    def test_nothing_the_owner_writes_is_on_the_command_line(self) -> None:
        mock.patch.stopall()
        with mock.patch.object(talk.shutil, "which", return_value="claude"):
            words = talk.command(self.root, "abc")
        self.assertEqual(words[-2:], ["--resume", "abc"])
        self.assertNotIn("--dangerously-skip-permissions", words)
        self.assertNotIn("--model", words)
        self.assertEqual(words[words.index("--permission-prompt-tool") + 1], "stdio")

    def test_a_conversation_is_kept_and_continued(self) -> None:
        self.finish(self.say("--dangerously-skip-permissions"))
        self.assertEqual(self.last(self.talks.get("chat"), "said")["text"], "Đã nghe: --dangerously-skip-permissions")
        self.talks.close()
        self.talks = talk.Talks(self.root)
        self.assertTrue(self.talks.get("chat").finished)
        self.finish(self.say("tiếp"))
        self.assertEqual(self.sessions, ["", "new-session"])
        self.talks.new_chat()
        self.assertEqual(self.talks.get("chat").items, [])
        self.finish(self.say("mới"))
        self.assertEqual(self.sessions[-1], "")

    def test_the_chosen_model_is_used_and_a_strange_one_never_reaches_the_command(self) -> None:
        mock.patch.stopall()
        with mock.patch.object(talk.shutil, "which", return_value="claude"):
            account.save_model(self.root, "sonnet")
            words = talk.command(self.root, "")
            self.assertEqual(words[words.index("--model") + 1], "sonnet")
            for bad in ("--dangerously-skip-permissions", "a b", 5, ["x"], "x\ny"):
                with self.assertRaises(ValueError):
                    account.save_model(self.root, bad)
            (self.root / "state" / "model").write_text("--dangerously-skip-permissions", encoding="utf-8")
            self.assertNotIn("--dangerously-skip-permissions", talk.command(self.root, ""))
            account.save_model(self.root, "")
            self.assertNotIn("--model", talk.command(self.root, ""))

    def test_old_conversations_can_be_opened_continued_and_deleted(self) -> None:
        self.finish(self.say("việc cũ"))
        old = self.talks.chat_log.stem
        self.talks.new_chat()
        self.assertEqual([one["title"] for one in self.talks.chats()], ["việc cũ"])
        self.finish(self.say("việc mới"))
        new = self.talks.chat_log.stem
        self.assertEqual({one["id"]: one["open"] for one in self.talks.chats()}, {old: False, new: True})
        self.talks.open_chat(old)
        self.assertEqual(self.talks.get("chat").items[0]["text"], "việc cũ")
        self.finish(self.say("nói tiếp"))
        self.assertEqual(self.sessions, ["", "", "new-session"])
        self.assertEqual(talk.Talks(self.root).chat_log.stem, old)
        self.talks.delete_chat(old)
        self.assertEqual(([one["id"] for one in self.talks.chats()], self.talks.get("chat").items), ([new], []))
        for bad in (old, "../dashboard", "", None, f"../chats/{new}"):
            for run in (self.talks.open_chat, self.talks.delete_chat):
                with self.assertRaises(talk.TalkError):
                    run(bad)

    def test_a_working_conversation_is_neither_left_nor_deleted(self) -> None:
        self.finish(self.say("việc cũ"))
        old = self.talks.chat_log.stem
        self.talks.new_chat()
        chat = self.until(lambda it: it.live, self.say("LÂU"))
        with self.assertRaises(talk.TalkError):
            self.talks.open_chat(old)
        with self.assertRaises(talk.TalkError):
            self.talks.delete_chat(self.talks.chat_log.stem)
        chat.stop()
        self.finish(chat)

    def test_what_the_plan_has_left_is_noted_while_talking(self) -> None:
        self.finish(self.say("chào"))
        self.assertEqual(latest_percents(self.root)["five_hour_percent"], 25)

    def test_an_action_waits_for_the_owner_and_shows_everything(self) -> None:
        self.switch("off")
        for yes in (True, False):
            chat = self.until(lambda it: it.asks, self.say("GỬI thư"))
            shown = chat.view()["asks"][0]
            self.assertEqual((shown["title"], shown["where"], chat.situation()), ("Gửi thư", "Gmail", "approve"))
            self.assertEqual([one["value"] for one in shown["fields"]], ["a@example.com", "Chào", "Nội dung thư"])
            with self.assertRaises(talk.TalkError):
                chat.send("nói chen")
            chat.answer("r1", yes, "sửa tiêu đề")
            answer = json.loads(self.last(self.finish(chat), "said")["text"])["response"]["response"]
            self.assertEqual(answer["behavior"], "allow" if yes else "deny")
            if yes:
                self.assertEqual(answer["updatedInput"]["body"], "Nội dung thư")
            else:
                self.assertIn("sửa tiêu đề", answer["message"])
        self.assertEqual([one["result"] for one in read_events(self.root) if one.get("kind") == "approval"], ["yes", "no"])
        with self.assertRaises(talk.TalkError):
            chat.answer("r1", True)

    def test_sending_turned_off_while_waiting_cannot_be_agreed_to(self) -> None:
        self.switch("off")
        chat = self.until(lambda it: it.asks, self.say("GỬI thư"))
        self.switch("on")
        with self.assertRaises(talk.TalkError):
            chat.answer("r1", True)
        self.assertTrue(chat.asks)
        chat.answer("r1", False)
        self.finish(chat)

    def test_questions_need_every_answer(self) -> None:
        chat = self.until(lambda it: it.asks, self.say("HỎI tôi"))
        self.assertEqual(chat.situation(), "ask")
        for bad in (None, {}, {"Màu nào?": " "}):
            with self.assertRaises(talk.TalkError):
                chat.answer("r1", True, answers=bad)
        chat.answer("r1", True, answers={"Màu nào?": "Xanh", "khác": "x"})
        answer = json.loads(self.last(self.finish(chat), "said")["text"])["response"]["response"]
        self.assertEqual(answer["updatedInput"]["answers"], {"Màu nào?": "Xanh"})

    def test_stopping_and_crashing_leave_it_usable(self) -> None:
        chat = self.until(lambda it: it.live, self.say("LÂU"))
        chat.stop()
        self.finish(chat)
        self.assertEqual((chat.situation(), [one for one in chat.items if one["kind"] == "error"]), ("stopped", []))
        self.finish(self.say("HỎNG"))
        self.assertIn("máy lỗi", self.last(chat, "error")["text"])
        self.finish(self.say("HẾT"))
        self.assertIn("hết hạn mức", self.last(chat, "error")["text"])
        self.assertEqual(chat.situation(), "stopped")
        with contextlib.redirect_stderr(io.StringIO()) as kept, chat.changed:
            chat._ended(False, "API Error: 529 Overloaded")
        self.assertIn("gặp lỗi nên đã dừng", self.last(chat, "error")["text"])
        self.assertNotIn("Overloaded", self.last(chat, "error")["text"])
        self.assertIn("Overloaded", kept.getvalue(), "whoever looks into it still finds the reason")
        self.finish(self.say("còn đó không"))
        self.assertTrue(chat.finished)

    def test_a_session_claude_forgot_starts_again_with_the_same_words(self) -> None:
        chat = self.talks.get("chat")
        chat.session = "gone"
        self.finish(self.say("xin chào"))
        self.assertEqual((self.sessions, self.last(chat, "said")["text"]), (["gone", ""], "Đã nghe: xin chào"))
        self.talks.close()
        chat.session = "gone"
        chat.send("nói tiếp")
        heard = self.last(self.finish(chat), "said")["text"]
        self.assertIn("Chủ: xin chào", heard)
        self.assertTrue(heard.endswith("nói tiếp"))

    def test_a_new_connection_is_seen_by_the_next_message(self) -> None:
        self.finish(self.say("KẾT NỐI"))
        self.finish(self.say("xong rồi"))
        self.assertEqual(self.sessions, ["", "new-session"])

    def test_an_idle_process_is_closed_and_a_working_one_is_not(self) -> None:
        with mock.patch.dict(talk.IDLE_SECONDS, chat=-1):
            chat = self.until(lambda it: it.live, self.say("LÂU"))
            chat.rest()
            self.assertIsNotNone(chat.process)
            chat.stop()
            self.finish(chat).rest()
        self.assertIsNone(chat.process)

    def test_claude_cannot_press_the_owners_buttons(self) -> None:
        self.talks.protect(47615)
        rules = json.loads((self.root / talk.SETTINGS_FILE).read_text(encoding="utf-8"))["permissions"]
        for rule in ("Bash(*47615*)", "PowerShell(*47615*)", "WebFetch(domain:127.0.0.1)", "mcp__claude-in-chrome"):
            self.assertIn(rule, rules["deny"])
        here = "//" + self.root.resolve().as_posix().replace(":", "", 1).lstrip("/")
        for rule in (f"Edit({here}/state/**)", f"Edit({here}/inbox/**)", f"Read({here}/.env)", "Bash(./approve)", "Bash(.claude/run-factory send *)", "PowerShell(*approve.cmd*)"):
            self.assertIn(rule, rules["deny"])
        for rule in (f"Edit({here}/knowledge/**)", "Bash(*run-factory* learn accept)", "PowerShell(*run-factory* connect *)"):
            self.assertIn(rule, rules["ask"])
        self.assertFalse([one for one in rules["allow"] if one.startswith("mcp__")])
        self.assertTrue([one for one in rules["allow"] if one.startswith("Edit(//") and one.endswith("/tasks/**)")])


class TaskTests(Base):
    def test_from_request_to_done(self) -> None:
        self.switch("off")
        task = tasks.add(self.root, "GỬI thư. Ngắn thôi.\nGửi anh Hùng", "2026-12-26")["id"]
        self.assertEqual((self.situation(task), tasks.load(self.root, task)["title"]), ("todo", "GỬI thư. Ngắn thôi"))
        tasks.start(self.root, task, self.talks)
        one = self.until(lambda it: it.asks, tasks.talk(self.root, task, self.talks))
        self.assertEqual((self.situation(task), one.items[0]["text"]), ("approve", "GỬI thư. Ngắn thôi.\nGửi anh Hùng"))
        with self.assertRaises(tasks.TaskError):
            tasks.tell(self.root, task, "sửa lại", self.talks)
        one.answer("r1", False)
        self.finish(one)
        self.assertEqual(self.situation(task), "review")
        tasks.tell(self.root, task, "sửa lại", self.talks)
        self.finish(one)
        self.assertIn("sửa lại", self.last(one, "said")["text"])
        self.assertIn("sửa lại", tasks.render(self.root, task))
        tasks.set_state(self.root, task, "done")
        self.assertEqual(self.situation(task), "done")

    def test_given_documents_move_in_without_replacing_anything(self) -> None:
        refs = [attachments.save(self.root, name, b"x")["ref"] for name in ("result.md", "báo giá.docx", "báo giá.docx")]
        task = tasks.add(self.root, "Đọc giúp", files=refs)
        self.assertEqual(tasks.files(self.root, task["id"]), ["báo giá (2).docx", "báo giá.docx", "result (2).md"])
        self.assertEqual((tasks.result(self.root, task["id"]), list((self.root / "inbox").iterdir())), ("", []))
        tasks.start(self.root, task["id"], self.talks)
        one = self.finish(tasks.talk(self.root, task["id"], self.talks))
        self.assertIn(f"- tasks/{task['id']}/báo giá.docx", self.last(one, "said")["text"])
        more = attachments.save(self.root, "ảnh.png", b"x")["ref"]
        tasks.tell(self.root, task["id"], "thêm ảnh", self.talks, [more])
        self.finish(one)
        self.assertEqual(self.last(one, "user")["files"], [f"tasks/{task['id']}/ảnh.png"])
        self.assertIn("ảnh.png", tasks.render(self.root, task["id"]))
        self.assertEqual(check_allowed(self.root, self.root / "tasks" / task["id"] / "ảnh.png").name, "ảnh.png")

    def test_a_document_name_is_never_a_path(self) -> None:
        names = {"..\\..\\state\\kill_switch.txt": "kill_switch.txt", "../../a.md": "a.md", "CON.txt": "_CON.txt", "a\nb?.pdf": "a b.pdf", "BÁO CÁO.PDF": "BÁO CÁO.pdf"}
        for given, clean in names.items():
            self.assertEqual(attachments.clean_name(given), clean)
            self.assertNotRegex(attachments.clean_name(given), r"[/\\\n]|^\.")
        for name, data in (("a.exe", b"x"), ("a.doc", b"x"), ("a", b"x"), ("a.txt", b"")):
            with self.assertRaises(attachments.AttachmentError):
                attachments.save(self.root, name, data)
        for ref in ("../state/kill_switch", "0123456789abcdef/..", "0123456789abcdef/missing.txt", 5):
            with self.assertRaises(attachments.AttachmentError):
                attachments.find(self.root, [ref])
        attachments.forget(self.root, "../state")
        self.assertTrue((self.root / "state").is_dir())

    def test_work_cut_short_can_be_continued_after_a_restart(self) -> None:
        task = tasks.add(self.root, "LÂU")["id"]
        tasks.start(self.root, task, self.talks)
        self.until(lambda it: it.live, tasks.talk(self.root, task, self.talks))
        self.talks.close()
        self.talks = talk.Talks(self.root)
        self.assertEqual(self.situation(task), "stopped")
        tasks.start(self.root, task, self.talks)
        self.finish(tasks.talk(self.root, task, self.talks))
        self.assertEqual((self.situation(task), self.sessions), ("review", ["", "new-session"]))

    def test_work_from_the_chat_never_looks_busy_forever(self) -> None:
        task = tasks.add(self.root, "Việc từ trò chuyện", state="doing")["id"]
        self.assertEqual(self.situation(task), "stopped")
        (self.root / "tasks" / task / "result.md").write_text("xong", encoding="utf-8")
        self.assertEqual(self.situation(task), "review")

    def test_deleting_ends_the_work(self) -> None:
        task = tasks.add(self.root, "LÂU")["id"]
        tasks.start(self.root, task, self.talks)
        process = self.until(lambda it: it.live, tasks.talk(self.root, task, self.talks)).process
        tasks.delete(self.root, task, self.talks)
        self.assertIsNotNone(process.wait(5))
        self.assertEqual(tasks.load_all(self.root), [])

    def test_only_real_task_ids_reach_the_disk(self) -> None:
        for task_id in ("../state", "..", "", "ABCDEF12", "0a1b2c3d/.."):
            with self.subTest(task_id=task_id), self.assertRaises(tasks.TaskError):
                tasks.delete(self.root, task_id, self.talks)

    def test_the_assistant_cannot_edit_the_records(self) -> None:
        rules = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
        self.assertIn("Edit(/tasks/**)", rules["allow"])
        for rule in ("Edit(/tasks/*/task.json)", "Edit(/tasks/*/log.jsonl)", "Edit(/state/**)"):
            self.assertIn(rule, rules["deny"])


class ServerTests(Base):
    def setUp(self) -> None:
        super().setUp()
        self.server = dashboard.Server(self.root, 0)
        self.talks = self.server.talks
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        (self.root / dashboard.SERVER_FILE).write_text(json.dumps({"port": self.server.server_port}), encoding="utf-8")
        self.opened: list[str] = []
        patch = mock.patch.object(dashboard.webbrowser, "open", side_effect=self.opened.append)
        patch.start()
        self.addCleanup(patch.stop)
        # No test may open a real window or change this machine's icons.
        for place, name, answer in ((dashboard.dialogs, "confirm_box", False), (dashboard.dialogs, "pick_folder", ""), (dashboard.assistant, "set_links", []), (dashboard.assistant, "has_links", False), (dashboard, "machine_kind", "windows")):
            patch = mock.patch.object(place, name, return_value=answer)
            setattr(self, name, patch.start())
            self.addCleanup(patch.stop)

    def ask(self, path: str, body: object = None, **headers: str) -> tuple[int, str, dict]:
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request("GET" if body is None else "POST", path, body if body is None or isinstance(body, bytes) else json.dumps(body), {"X-Key": self.server.key, **headers})
        answer = connection.getresponse()
        return answer.status, answer.read().decode("utf-8", errors="replace"), dict(answer.getheaders())

    def test_only_the_owners_page_gets_an_answer(self) -> None:
        self.assertEqual(self.ask("/api/overview")[0], 200)
        for headers in ({"X-Key": ""}, {"X-Key": "wrong"}, {"X-Key": "", "X-Local": "1"}, {"Host": "evil.example"}):
            for path, body in (
                ("/api/overview", None), ("/api/talk?key=chat", None), ("/api/tasks", {"request": "x"}),
                ("/api/talk/chat/send", {"text": "x"}), ("/api/talk/chat/answer", {"id": "r1", "yes": True}),
            ):
                self.assertEqual(self.ask(path, body, **headers)[0], 403)
        for path in ("/api/quit", "/api/open", "/api/enter"):
            self.assertEqual(self.ask(path, {}, **{"X-Key": "", "X-Local": "1", "Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("/", None, Host="evil.example")[0], 403)
        self.assertEqual(self.ask("/../factory/cli.py")[0], 404)
        self.assertEqual((tasks.load_all(self.root), self.talks.get("chat").items), ([], []))

    def test_the_key_is_never_on_disk_and_a_ticket_works_once(self) -> None:
        dashboard.open_dashboard(self.root, "chat")
        ticket, tab = self.opened[0].split("#")[1].split(".")
        self.assertEqual((tab, self.server.key in self.opened[0]), ("chat", False))
        status, text, _ = self.ask("/api/enter", {"ticket": ticket}, **{"X-Key": ""})
        self.assertEqual((status, json.loads(text)["key"]), (200, self.server.key))
        for again in (ticket, "", "wrong"):
            self.assertEqual(self.ask("/api/enter", {"ticket": again}, **{"X-Key": ""})[0], 403)
        with mock.patch.object(dashboard, "TICKET_SECONDS", -1):
            dashboard.open_dashboard(self.root)
        late = self.opened[1].split("#")[1].split(".")[0]
        self.assertEqual(self.ask("/api/enter", {"ticket": late}, **{"X-Key": ""})[0], 403)
        for path in self.root.rglob("*"):
            if path.is_file():
                self.assertNotIn(self.server.key.encode(), path.read_bytes(), path)

    def test_sending_is_allowed_only_by_a_person_in_a_window_of_windows(self) -> None:
        self.switch("on")
        self.assertIn("warning", self.ask("/api/sending-on", {"yes": True})[1])
        self.assertTrue(load_state(self.root).kill_switch_on)
        self.confirm_box.return_value = True
        self.assertEqual(self.ask("/api/sending-on", {}, **{"X-Key": "wrong"})[0], 403)
        self.assertEqual(self.confirm_box.call_count, 1)
        self.assertEqual(self.ask("/api/sending-on", {})[0], 200)
        self.assertFalse(load_state(self.root).kill_switch_on)
        self.assertEqual([one["result"] for one in read_events(self.root) if one.get("kind") == "kill_switch"], ["off"])
        self.switch("on")
        self.machine_kind.return_value = "linux"
        self.assertEqual(self.ask("/api/sending-on", {})[0], 400)
        self.assertTrue(load_state(self.root).kill_switch_on)

    def test_an_open_window_holds_up_nothing_else(self) -> None:
        shown, answer = threading.Event(), threading.Event()
        self.confirm_box.side_effect = lambda *_: shown.set() or answer.wait(10)
        first = threading.Thread(target=self.ask, args=("/api/sending-on", {}))
        first.start()
        self.assertTrue(shown.wait(5))
        self.assertEqual(self.ask("/api/sending-on", {})[0], 400)
        self.assertEqual(self.ask("/api/sending-off", {})[0], 200)
        answer.set()
        first.join(5)

    def test_documents_arrive_with_a_message(self) -> None:
        status, text, _ = self.ask("/api/files?name=b%C3%A1o%20gi%C3%A1.docx", b"PK")
        ref = json.loads(text)["ref"]
        self.assertEqual((status, (self.root / "inbox" / ref).read_bytes()), (200, b"PK"))
        self.assertEqual(self.ask("/api/files?name=a.txt", b"x", **{"X-Key": ""})[0], 403)
        self.assertEqual(self.ask("/api/files?name=a.exe", b"x")[0], 400)
        self.assertEqual(self.ask("/api/files?name=a.txt", b"", **{"Content-Length": str(attachments.MAX_BYTES + 1)})[0], 400)
        self.assertEqual(self.ask("/api/talk/chat/send", {"text": "", "files": [ref]})[0], 200)
        chat = self.finish(self.talks.get("chat"))
        self.assertEqual(chat.items[0]["files"], [f"inbox/{ref}"])
        self.assertIn(f'read-doc "inbox/{ref}"', self.last(chat, "said")["text"])
        self.assertNotIn("inbox", chat.items[0]["text"])
        self.assertEqual(self.ask("/api/talk/chat/delete", {"id": self.talks.chat_log.stem})[0], 200)
        self.assertFalse((self.root / "inbox" / ref).exists())
        spare = json.loads(self.ask("/api/files?name=a.txt", b"x")[1])["ref"]
        self.assertEqual(self.ask("/api/files/remove", {"ref": spare})[0], 200)
        self.assertEqual(list((self.root / "inbox").iterdir()), [])

    def test_settings_are_changed_from_the_page(self) -> None:
        docs = self.root / "Tài liệu"
        docs.mkdir()
        for path, body in (
            ("profile", {"name": "Lan", "work": "Kế toán"}), ("model", {"value": "haiku"}), ("allow-folder", {"folder": str(docs)}), ("startup", {"on": True}),
        ):
            self.assertEqual(self.ask(f"/api/settings/{path}", body)[0], 200, path)
        shown = json.loads(self.ask("/api/settings")[1])
        self.assertEqual((shown["name"], shown["work"], shown["model"], shown["folders"]), ("Lan", "Kế toán", "haiku", [str(docs.resolve())]))
        self.set_links.assert_called_once_with(self.root, "startup", True)
        self.assertTrue(self.talks.get("chat").stale or self.talks.get("chat").process is None)
        self.ask("/api/settings/forbid-folder", {"folder": shown["folders"][0]})
        self.assertEqual(json.loads(self.ask("/api/settings")[1])["folders"], [])
        self.pick_folder.return_value = str(docs)
        self.assertEqual(json.loads(self.ask("/api/settings/pick-folder", {})[1]), {"folder": str(docs)})
        self.assertEqual(json.loads(self.ask("/api/settings")[1])["folders"], [])  # the page still has to ask
        for path, body in (("model", {"value": "--x"}), ("allow-folder", {"folder": "C:\\"}), ("allow-folder", {}), ("mode", {"value": "production"}), ("", {})):
            self.assertEqual(self.ask(f"/api/settings/{path}", body)[0], 400, path)

    def test_replies_are_written_from_the_page(self) -> None:
        shown = lambda: json.loads(self.ask("/api/replies")[1])["replies"]
        given = {"questions": "Có giao hàng tận nơi không?\nCó ship tỉnh không?", "text": "Có bạn nhé."}
        self.assertEqual(self.ask("/api/replies/save", given, **{"X-Key": "sai"})[0], 403)
        self.assertEqual((self.ask("/api/replies/save", given)[0], len(shown())), (200, 1))
        one = shown()[0]
        self.assertEqual((one["questions"], one["text"], one["on"], one["seen"]), (given["questions"].split("\n"), "Có bạn nhé.", True, False))
        self.assertEqual(json.loads(self.ask("/api/replies/try", {"text": "shop có ship tỉnh ko"})[1])["id"], one["id"])
        self.assertEqual(self.ask("/api/replies/save", {**given, "id": one["id"], "text": "Có, phí 30k bạn nhé."})[0], 200)
        self.assertEqual(self.ask("/api/replies/switch", {"id": one["id"], "on": False})[0], 200)
        self.assertEqual([(it["text"], it["on"]) for it in shown()], [("Có, phí 30k bạn nhé.", False)])
        for path, body in (("save", {}), ("save", {**given, "questions": "Giá?"}), ("switch", {"id": "x"}), ("try", {}), ("none", {})):
            self.assertEqual(self.ask(f"/api/replies/{path}", body)[0], 400, path)
        self.assertEqual((self.ask("/api/replies/delete", {"id": one["id"]})[0], shown()), (200, []))
        self.assertIn("Bạn thêm câu trả lời tự động: Có giao hàng tận nơi không?", [it["text"] for it in json.loads(self.ask("/api/activity")[1])["events"]])

    def test_customers_are_followed_from_the_page(self) -> None:
        text = customers.add(self.root, name="Anna", language="tiếng Anh", reach=["whatsapp=+4915123456789"], remember=[])
        one, task = re.search(r"khach-[0-9a-f]{8}", text)[0], tasks.add(self.root, "Soạn")["id"]
        (tasks.folder(self.root, task) / messages.FILE).write_text("Hi!\n## Nghĩa tiếng Việt\nChào!", encoding="utf-8")

        def shown() -> dict:
            return json.loads(self.ask("/api/customers")[1])["customers"][0]

        before = json.loads(self.ask("/api/overview")[1])["customers"]
        for _ in range(2):
            messages.suggest(self.root, one, task, "whatsapp", "Chào hỏi")
            draft = shown()["drafts"][0]
            self.assertEqual((draft["text"], draft["meaning"], draft["channel"]), ("Hi!", "Chào!", "WhatsApp"))
            path = "sent" if not shown()["history"] else "drop"
            self.assertEqual(self.ask(f"/api/customers/{path}", {"id": one, "draft": draft["id"], "text": "Hi Anna!"})[0], 200)
            self.assertEqual(self.ask(f"/api/customers/{path}", {"id": one, "draft": draft["id"]})[0], 400)
        self.assertEqual([(item["text"], item["ours"]) for item in shown()["history"]], [("Hi Anna!", True)])
        today = customers.now().date().isoformat()
        self.assertEqual(self.ask("/api/customers/next", {"id": one, "date": today, "what": "Gọi"})[0], 200)
        after = json.loads(self.ask("/api/overview")[1])["customers"]
        self.assertEqual((before["due"], after["due"], before["mark"] == after["mark"]), (0, 1, False))
        self.assertTrue(shown()["due"])
        self.assertEqual(self.ask("/api/customers/next", {"id": one})[0], 200)
        self.assertIsNone(shown()["next"])
        self.assertEqual(self.ask("/api/customers/next", {"id": one, "date": "2020-01-01", "what": "Gọi"})[0], 400)
        for bad in ("../state/profile", None, 5):
            self.assertEqual(self.ask("/api/customers/delete", {"id": bad})[0], 400)
        self.assertEqual(self.ask("/api/customers/delete", {"id": one})[0], 200)
        self.assertEqual(json.loads(self.ask("/api/customers")[1]), {"customers": [], "damaged": []})

    def test_expenses_are_shown_by_month_with_what_is_missing(self) -> None:
        self.assertEqual(json.loads(self.ask("/api/expenses")[1]), {"problem": "", "months": []})
        for day, kind, amount in (("2025-11-30", "van-phong", "200000"), ("2025-12-01", "xang-dau", "6000000"), ("2025-12-02", "rut-tien-mat", "9000000")):
            text = expenses.add(self.root, kind_=kind, day=day, amount=amount, what="Thử", payee="Nơi bán", paid="tien-mat", papers=[])
        one = re.search(r"chi-\d{8}-[0-9a-f]{4}", text)[0]
        december, november = json.loads(self.ask("/api/expenses")[1])["months"]
        self.assertEqual((december["month"], december["total"], december["count"], december["gaps"], december["look"]), ("2025-12", 6_000_000, 1, 1, 1))  # cash drawn is not spent
        self.assertEqual((november["total"], len(december["items"]), december["kinds"][0]["total"]), (200_000, 2, 6_000_000))
        self.assertEqual(len(december["items"][1]["missing"]), 2)
        with mock.patch.object(dashboard, "_show_folder") as opened:
            self.assertEqual(self.ask("/api/expenses/folder", {"id": one})[0], 200)
            for bad in ("..", "", "chi-20251202-zzzz", "chi-20251202-0000"):  # the last one only looks real
                self.assertEqual(self.ask("/api/expenses/folder", {"id": bad})[0], 400)
        opened.assert_called_once_with(self.root / "expenses" / one)
        (self.root / "expenses" / one / "expense.json").write_text("{", encoding="utf-8")
        damaged = json.loads(self.ask("/api/expenses")[1])
        self.assertIn(one, damaged["problem"])  # a total without it would be wrong
        self.assertEqual(damaged["months"], [])

    def test_knowledge_is_corrected_from_the_page(self) -> None:
        work = self.root / "knowledge" / "work"
        work.mkdir(parents=True, exist_ok=True)
        (work / "rules.md").write_text("# Quy định\n\n- Không hứa ngày giao [nguồn: https://a.example]\n- Chưa rõ: Giảm giá bao nhiêu?\n", encoding="utf-8")
        learning.begin(self.root)
        area = lambda: next(one for one in json.loads(self.ask("/api/knowledge")[1])["areas"] if one["key"] == "rules")
        self.assertEqual([one["kind"] for one in area()["lines"]], ["fact", "open"])
        self.assertEqual(self.ask("/api/knowledge/rules/change", {"line": area()["lines"][1]["line"], "text": "Khách quen\ngiảm 5%"})[0], 200)
        self.assertEqual(self.ask("/api/knowledge/rules/change", {"line": area()["lines"][0]["line"], "text": ""})[0], 200)
        self.assertEqual(self.ask("/api/knowledge/rules/add", {"text": "Điều một\n\nĐiều hai"})[0], 200)
        self.assertEqual([one["text"] for one in area()["lines"]], ["Khách quen giảm 5%", "Điều một", "Điều hai"])
        self.assertTrue(all(one["source"].startswith("chủ, ") for one in area()["lines"]))
        # The assistant's unsaved copy has the same corrections, so saving it later loses nothing.
        self.assertEqual((self.root / "learning" / "rules.md").read_text(encoding="utf-8"), (work / "rules.md").read_text(encoding="utf-8"))
        for path, body in (("rules/change", {"line": "- không có", "text": "x"}), ("rules/add", {"text": " "}), ("../state/add", {"text": "x"}), ("none/add", {"text": "x"}), ("guidelines", {"text": ""})):
            self.assertEqual(self.ask(f"/api/knowledge/{path}", body)[0], 400, path)

    def test_what_the_assistant_learned_waits_for_the_owner(self) -> None:
        shown = lambda: json.loads(self.ask("/api/knowledge")[1])
        self.assertIsNone(shown()["draft"])
        folder = learning.begin(self.root)
        self.assertIsNone(shown()["draft"])
        with (folder / "business.md").open("a", encoding="utf-8") as handle:
            handle.write("- Bán hoa [nguồn: chủ]\n")
        (folder / "guidelines.md").write_text("# Hướng dẫn\n\nNgắn gọn.\n", encoding="utf-8")
        draft = shown()["draft"]
        self.assertEqual(([one["text"] for one in draft["areas"][0]["added"]], "Ngắn gọn" in draft["guidelines"]), (["Bán hoa"], True))
        self.talks.get("chat").working = True
        self.assertEqual(self.ask("/api/knowledge/accept", {})[0], 400)
        self.talks.get("chat").working = False
        self.assertEqual(self.ask("/api/knowledge/accept", {})[0], 200)
        self.assertEqual((shown()["draft"], "Ngắn gọn" in shown()["guidelines"], shown()["areas"][0]["lines"][0]["text"]), (None, True, "Bán hoa"))
        learning.begin(self.root)
        self.assertEqual(self.ask("/api/knowledge/discard", {})[0], 200)
        self.assertFalse((self.root / "learning").exists())

    def test_services_are_listed_and_connected(self) -> None:
        found = [{"name": "claude.ai Gmail", "url": "https://gmailmcp.googleapis.com/mcp/v1", "state": "connected"}, {"name": "claude.ai Notion", "url": "https://mcp.notion.com/mcp", "state": "needs_sign_in"}]
        with mock.patch.object(connections, "list_connections", return_value=found):
            shown = json.loads(self.ask("/api/connections")[1])
        self.assertEqual((shown["services"][0]["state"], shown["others"]), ("connected", [{"name": "Notion", "state": "needs_sign_in"}]))
        with mock.patch.object(connections, "run_claude", return_value=None) as ran:
            for body in ({"service": "--x", "url": "https://a.example"}, {"service": "x"}, {"service": "x", "url": "http://a.example"}, {}):
                self.assertEqual(self.ask("/api/connect", body)[0], 400, body)
            ran.assert_not_called()

    def test_claude_is_asked_about_the_plan_without_a_message(self) -> None:
        reply = lambda key, response: json.dumps({"type": "control_response", "response": {"request_id": key, "response": response}})
        models = [{"value": "default", "description": "Opus 5.6 · For complex work"}, {"value": "sonnet", "displayName": "Sonnet", "description": "Fastest for quick answers"}, {"value": "old", "overflow": True}, {"value": "--bad"}]
        text = "\n".join(["not json", "[]", reply("models", {"models": models}), reply("usage", {"rate_limits": {"five_hour": {"utilization": 12, "resets_at": "2099-01-01T00:00:00+00:00"}, "seven_day": None}})])
        with mock.patch.object(account, "run_claude", return_value=mock.Mock(stdout=text)) as ran:
            found = account.ask(self.root)
        self.assertNotIn('"user"', ran.call_args.kwargs["words"])
        self.assertEqual([one["value"] for one in found["models"]], ["", "sonnet"])
        self.assertEqual((found["usage"]["five_hour"]["used_percentage"], latest_percents(self.root)["five_hour_percent"]), (12, 12))
        with mock.patch.object(account, "run_claude", return_value=None):
            self.assertEqual(account.ask(self.root), {"models": [], "usage": {}})

    def test_the_page_can_stop_sending_by_itself(self) -> None:
        self.switch("off")
        self.assertEqual(self.ask("/api/sending-off", {})[0], 200)
        self.assertTrue(load_state(self.root).kill_switch_on)
        self.assertEqual(self.ask("/api/kill-switch", {"on": False})[0], 400)
        self.confirm_box.assert_not_called()

    def test_talking_and_answering_from_the_page(self) -> None:
        self.assertEqual(self.ask("/api/talk/chat/send", {"text": "HỎI tôi"})[0], 200)
        seen = {"id": "", "version": -1, "items": []}
        while not seen.get("asks"):
            query = f"/api/talk?key=chat&log={seen['id']}&from={len(seen['items'])}&seen={seen['version']}"
            new = json.loads(self.ask(query)[1])
            seen = {**new, "items": seen["items"][:new["start"]] + new["items"]}
        self.assertEqual(json.loads(self.ask("/api/overview")[1])["chat"], "ask")
        self.assertEqual(self.ask("/api/talk/chat/answer", {"id": "r1", "yes": True})[0], 400)
        self.assertEqual(self.ask("/api/talk/chat/answer", {"id": "r1", "yes": True, "answers": {"Màu nào?": "Đỏ"}})[0], 200)
        self.assertIn("Đỏ", self.last(self.finish(self.talks.get("chat")), "said")["text"])
        for path in ("/api/talk/chat/other", "/api/talk/..%2Fstate/stop", "/api/talk/00000000/send"):
            self.assertEqual(self.ask(path, {"text": "x"})[0], 400)
        self.assertEqual(self.ask("/api/talk?key=../state")[0], 400)

    def test_work_goes_in_and_comes_back(self) -> None:
        made = json.loads(self.ask("/api/tasks", {"request": "Soạn thư", "start": True})[1])
        self.finish(tasks.talk(self.root, made["id"], self.talks))
        (self.root / "tasks" / made["id"] / "result.md").write_text("Xong **rồi**", encoding="utf-8")
        shown = json.loads(self.ask("/api/overview")[1])["tasks"][0]
        self.assertEqual((shown["situation"], shown["result"], shown["files"], shown["talked"]), ("review", "Xong **rồi**", [], True))
        self.assertEqual(self.ask(f"/api/tasks/{made['id']}/done", {})[0], 200)
        self.assertIn("Xong việc: Soạn thư", self.ask("/api/activity")[1])

    def test_a_failed_start_keeps_what_the_owner_wrote(self) -> None:
        with mock.patch.object(tasks, "start", side_effect=tasks.TaskError("lỗi")):
            self.assertIn("warning", self.ask("/api/tasks", {"request": "Đừng mất", "start": True})[1])
        self.assertEqual(tasks.load_all(self.root)[0]["request"], "Đừng mất")

    def test_a_busy_server_is_not_replaced_by_an_update(self) -> None:
        self.server.build = "old"
        self.talks.get("chat").working = True
        with mock.patch.object(dashboard, "quit_server") as closed:
            dashboard.ensure_server(self.root)
        closed.assert_not_called()
        self.talks.get("chat").working = False

    def test_page_is_self_contained_and_never_inserts_html(self) -> None:
        for path in dashboard.PAGES:
            status, text, headers = self.ask(path)
            self.assertEqual(status, 200)
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            self.assertIsNone(re.search(r"(src|href)=.?https?:|url\(.?(https?:|//)|@import|fetch\(.https?:", text), path)
            self.assertIsNone(re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(", text), path)

    def test_everything_that_changes_what_is_saved_asks_first(self) -> None:
        script = (REPO_ROOT / "factory" / "web" / "app.js").read_text(encoding="utf-8")
        # act() goes straight through, so only talking, handing over work and looking may use it.
        free = r"talk/chat/(send|stop|open)|talk/\$\{(talk\.key|task\.id)\}/(answer|stop)|tasks|tasks/\$\{task\.id\}/\$\{what\}|replies/try|connections-page|mail-check|page/check|expenses/folder"
        direct = re.findall(r"\bact\(([\"'`])(.*?)\1", script)
        self.assertTrue(direct)
        for _quote, path in direct:
            self.assertRegex(path, rf"^({free})$", "dùng sure() để hỏi chủ trước, xem docs/development.md")
        self.assertIn("return (await ask(words)) ? act(path, body, said) : null;", script)
        # A path in a variable is allowed only where act(), sure() and outside() are written, so no save can hide behind one.
        self.assertEqual(re.findall(r"\bact\(([^\"'`)][^,)]*)", script), ["path"] * 3)
        # Nor may a save go around act(). Besides act(), call() loads pages and handles files attached to a message.
        self.assertEqual(
            sorted(re.findall(r"\bcall\(([^,)]*)", script)),
            sorted(["path", "path", '"files?" + new URLSearchParams({ name: file.name }', '"files/remove"', "`talk?${new URLSearchParams({ key", "key", '"overview"']),
        )
        self.assertEqual(re.findall(r"\bfetch\(([^,]*)", script), ['"/api/enter"', '"/api/" + path'])
        self.assertNotRegex(script, r"XMLHttpRequest|sendBeacon|WebSocket")
        self.assertEqual(set(re.findall(r"\bgo\(([^,)]+)", script)), {f'"{one}"' for one in ("tell", "start", "done", "review", "folder")})
        self.assertEqual(set(re.findall(r'\boutside\("([\w/-]+)"', script)), {"sending-on", "settings/pick-folder", "page/live-on"})
        for path in ("sending-off", "talk/chat/new", "talk/chat/delete", "knowledge/accept", "knowledge/discard", "knowledge/guidelines", "replies/save", "connect",
                     "settings/profile", "settings/model", "settings/allow-folder", "settings/forbid-folder", "settings/mail-watch", "mail-templates/save", "mail-templates/delete", "quit", "page/connect", "page/disconnect",
                     "page/watch", "page/answer", "page/dismiss", "page/publish", "page/wrong", "page/live-off", "page/template-save", "page/template-delete",
                     "customers/sent", "customers/drop", "customers/next", "customers/delete"):
            self.assertIn(f'"{path}"', script)

    def test_only_the_button_says_yes(self) -> None:
        script = (REPO_ROOT / "factory" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertEqual(script.count("answer(true)"), 1)
        self.assertIn("button(yes, () => answer(true)", script)
        self.assertNotIn("returnValue", script)  # it may still hold the answer to another question

    def test_an_action_is_agreed_to_only_in_the_popup(self) -> None:
        script, page = ((REPO_ROOT / "factory" / "web" / name).read_text(encoding="utf-8") for name in ("app.js", "index.html"))
        self.assertIn('<dialog id="approval"', page)
        self.assertEqual(len(re.findall(r"\bapproval\(one\)", script)), 2)  # where it is written, and the popup
        self.assertIn("box.replaceChildren(approval(one));\n  box.showModal();", script)

    def test_the_built_page_has_every_icon_and_font_it_uses(self) -> None:
        web = REPO_ROOT / "factory" / "web"
        script, page, style = ((web / name).read_text(encoding="utf-8") for name in ("app.js", "index.html", "style.css"))
        for name in set(re.findall(r'\bicon(?:\(|: )"([a-z0-9-]+)"', script)):
            self.assertIn(f'id="i-{name}"', page, "chạy npm run build trong design/")
        for tone in set(re.findall(r"\b(?:bg|text|border)-(?:need|ask|work|wait|done|brand|side)(?:-[a-z]+)?\b", script)):
            self.assertRegex(style, rf"[.:]{tone}\b", "chạy npm run build trong design/")
        fonts = set(re.findall(r"/fonts/[\w-]+\.woff2", style))
        self.assertEqual(fonts, {path for path in dashboard.PAGES if path.startswith("/fonts/")})

    def test_started_server_can_be_found_and_closed(self) -> None:
        self.assertEqual(dashboard.running(self.root)["busy"], False)
        self.assertTrue(dashboard.quit_server(self.root))


if __name__ == "__main__":
    unittest.main()
