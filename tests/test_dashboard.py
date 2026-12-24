from __future__ import annotations

import http.client
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from factory import assistant, connections, dashboard, tasks
from factory.init import ensure_local_skeleton
from factory.paths import REPO_ROOT
from factory.state import load_state


class Claude:
    """Behaves like Claude Code did when tried: a message to an open session makes a copy, to a stopped one wakes it."""

    def __init__(self) -> None:
        self.sessions: list[dict] = []
        self.commands: list[tuple] = []

    def __call__(self, *args: str, **_) -> SimpleNamespace:
        self.commands.append(args)
        if args[0] == "stop":
            self.find(args[1]).update(state="stopped", waitingFor=None)
        elif args[0] == "rm":
            self.sessions.remove(self.find(args[1]))
        elif args[0] == "--bg":
            old = self.find(args[2][:8]) if args[1] == "--resume" else None
            if old and old["state"] == "stopped":
                old["state"] = "working"
            else:
                number = f"{len(self.sessions):08x}"
                self.sessions.append({"id": number, "sessionId": number + "-full", "kind": "background", "state": "working"})
        return SimpleNamespace(returncode=0, stdout=json.dumps(self.sessions), stderr="")

    def find(self, session: str) -> dict:
        return next(one for one in self.sessions if one["id"] == session)


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ensure_local_skeleton(self.root)
        self.claude = Claude()
        patch = mock.patch.object(connections, "_claude", side_effect=self.claude)
        patch.start()
        self.addCleanup(patch.stop)

    def situation(self, task_id: str) -> str:
        return tasks.situation(tasks.load(self.root, task_id), self.claude.sessions)


class TaskTests(Base):
    def test_from_request_to_done(self) -> None:
        task = tasks.add(self.root, "Soạn thư. Ngắn thôi.\nGửi anh Hùng", "2026-12-26")
        self.assertEqual((self.situation(task["id"]), task["title"]), ("todo", "Soạn thư. Ngắn thôi"))
        tasks.start(self.root, task["id"])
        self.assertEqual(self.situation(task["id"]), "doing")
        session = self.claude.sessions[0]
        for changes, expected in (
            ({"state": "blocked", "waitingFor": "permission prompt"}, "approve"),
            ({"state": "blocked", "waitingFor": None}, "review"),
            ({"state": "failed"}, "stopped"),
            ({"state": "done"}, "review"),
        ):
            session.update(changes)
            self.assertEqual(self.situation(task["id"]), expected)
        tasks.set_state(self.root, task["id"], "done")
        self.assertEqual(self.situation(task["id"]), "done")

    def test_the_owners_words_stay_off_the_command_line(self) -> None:
        task = tasks.add(self.root, 'x" & calc.exe & "')
        tasks.start(self.root, task["id"])
        self.claude.sessions[0]["state"] = "done"
        tasks.tell(self.root, task["id"], "--dangerously-skip-permissions")
        said = " ".join(word for command in self.claude.commands for word in command)
        self.assertNotIn("calc", said)
        self.assertNotIn("dangerously", said)
        self.assertIn("--dangerously-skip-permissions", tasks.render(self.root, task["id"]))

    def test_a_reply_continues_the_same_session(self) -> None:
        task = tasks.add(self.root, "Việc thử")
        tasks.start(self.root, task["id"])
        for state in ({"state": "working"}, {"state": "blocked", "waitingFor": "permission prompt"}):
            self.claude.sessions[0].update(state)
            with self.assertRaises(tasks.TaskError):
                tasks.tell(self.root, task["id"], "sửa lại")
        self.claude.sessions[0].update(state="done", waitingFor=None)
        tasks.tell(self.root, task["id"], "sửa lại")
        self.assertEqual((len(self.claude.sessions), self.situation(task["id"])), (1, "doing"))
        self.claude.sessions.clear()
        self.assertEqual(self.situation(task["id"]), "stopped")
        tasks.start(self.root, task["id"])
        self.assertEqual(self.situation(task["id"]), "doing")

    def test_deleting_stops_and_forgets_the_session(self) -> None:
        task = tasks.add(self.root, "Việc thử")
        tasks.start(self.root, task["id"])
        tasks.delete(self.root, task["id"])
        self.assertEqual((self.claude.sessions, tasks.load_all(self.root)), ([], []))
        self.assertEqual([command[0] for command in self.claude.commands if command[0] in ("stop", "rm")], ["stop", "rm"])

    def test_only_real_task_ids_reach_the_disk(self) -> None:
        for task_id in ("../state", "..", "", "ABCDEF12", "0a1b2c3d/.."):
            with self.subTest(task_id=task_id), self.assertRaises(tasks.TaskError):
                tasks.delete(self.root, task_id)

    def test_the_assistant_cannot_edit_the_task_record(self) -> None:
        rules = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
        self.assertIn("Edit(/tasks/**)", rules["allow"])
        self.assertIn("Edit(/tasks/*/task.json)", rules["deny"])


class ServerTests(Base):
    def setUp(self) -> None:
        super().setUp()
        self.server = dashboard.Server(self.root, "the-key", 0)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path: str, body: object = None, **headers: str) -> tuple[int, str, dict]:
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), {"X-Key": "the-key", **headers})
        answer = connection.getresponse()
        return answer.status, answer.read().decode("utf-8", errors="replace"), dict(answer.getheaders())

    def test_only_the_owners_page_gets_an_answer(self) -> None:
        self.assertEqual(self.ask("/api/overview")[0], 200)
        for headers in ({"X-Key": ""}, {"X-Key": "wrong"}, {"Host": "evil.example"}):
            for path, body in (("/api/overview", None), ("/api/tasks", {"request": "x"}), ("/api/quit", {})):
                self.assertEqual(self.ask(path, body, **headers)[0], 403)
        self.assertEqual(self.ask("/", None, Host="evil.example")[0], 403)
        self.assertEqual(self.ask("/../factory/cli.py")[0], 404)
        self.assertEqual(tasks.load_all(self.root), [])

    def test_the_page_can_stop_sending_but_never_allow_it(self) -> None:
        switch = self.root / "state" / "kill_switch"
        switch.write_text("off\n", encoding="utf-8")
        self.assertEqual(self.ask("/api/sending-off", {})[0], 200)
        self.assertTrue(load_state(self.root).kill_switch_on)
        for path in ("/api/sending-on", "/api/kill-switch", "/api/approve"):
            self.assertEqual(self.ask(path, {"on": False})[0], 400)
        self.assertTrue(load_state(self.root).kill_switch_on)

    def test_work_goes_in_and_comes_back(self) -> None:
        made = json.loads(self.ask("/api/tasks", {"request": "Soạn thư", "start": True})[1])
        (self.root / "tasks" / made["id"] / "result.md").write_text("Xong **rồi**", encoding="utf-8")
        shown = json.loads(self.ask("/api/overview")[1])["tasks"][0]
        self.assertEqual((shown["situation"], shown["result"]), ("doing", "Xong **rồi**"))
        self.assertEqual(self.ask(f"/api/tasks/{made['id']}/done", {})[0], 200)
        self.assertIn("Xong việc: Soạn thư", self.ask("/api/activity")[1])

    def test_a_failed_start_keeps_what_the_owner_wrote(self) -> None:
        with mock.patch.object(tasks, "start", side_effect=tasks.TaskError("lỗi")):
            self.assertIn("warning", self.ask("/api/tasks", {"request": "Đừng mất", "start": True})[1])
        self.assertEqual(tasks.load_all(self.root)[0]["request"], "Đừng mất")

    def test_no_answer_from_claude_is_not_called_stopped(self) -> None:
        task = tasks.add(self.root, "Việc thử")
        tasks.start(self.root, task["id"])
        with mock.patch.object(assistant, "_background", side_effect=assistant.AssistantError("chưa hỏi được")):
            shown = json.loads(self.ask("/api/overview")[1])
        self.assertEqual((shown["problem"], shown["tasks"][0]["situation"]), ("chưa hỏi được", "doing"))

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
        (self.root / dashboard.SERVER_FILE).write_text(json.dumps({"port": self.server.server_port, "key": "the-key"}), encoding="utf-8")
        self.assertTrue(dashboard.ensure_server(self.root).endswith("/#the-key"))
        self.assertTrue(dashboard.quit_server(self.root))


if __name__ == "__main__":
    unittest.main()
