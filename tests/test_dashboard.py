from __future__ import annotations

import http.client
import json
import re
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from factory import dashboard, talk, tasks
from factory.audit import read_events
from factory.init import ensure_local_skeleton
from factory.paths import REPO_ROOT
from factory.state import load_state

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

    def command(self, _root: Path, session: str) -> list[str]:
        self.sessions.append(session)
        return [sys.executable, "-X", "utf8", str(FAKE), *(["--resume", session] if session else [])]

    def until(self, test, one: talk.Talk) -> talk.Talk:
        end = time.monotonic() + 20
        while not test(one):
            self.assertLess(time.monotonic(), end, f"{one.items} {one.errors}")
            time.sleep(0.01)
        return one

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
        self.finish(self.say("còn đó không"))
        self.assertTrue(chat.finished)

    def test_a_session_claude_forgot_starts_again_with_the_same_words(self) -> None:
        chat = self.talks.get("chat")
        chat.session = "gone"
        self.finish(self.say("xin chào"))
        self.assertEqual((self.sessions, self.last(chat, "said")["text"]), (["gone", ""], "Đã nghe: xin chào"))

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

    def ask(self, path: str, body: object = None, **headers: str) -> tuple[int, str, dict]:
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), {"X-Key": self.server.key, **headers})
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

    def test_the_page_can_stop_sending_but_never_allow_it(self) -> None:
        self.switch("off")
        self.assertEqual(self.ask("/api/sending-off", {})[0], 200)
        self.assertTrue(load_state(self.root).kill_switch_on)
        for path in ("/api/sending-on", "/api/kill-switch"):
            self.assertEqual(self.ask(path, {"on": False})[0], 400)
        self.assertTrue(load_state(self.root).kill_switch_on)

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
