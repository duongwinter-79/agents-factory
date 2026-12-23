from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from io import StringIO
from pathlib import Path

from factory.app import Factory
from factory.paths import REPO_ROOT

IGNORED_PATHS = (
    "knowledge/prices.md",
    "language/style.json",
    "language/corrections.jsonl",
    "queue/item.json",
    "drafts/item.json",
    "logs/audit.jsonl",
    "reports/daily/today.md",
    "state/mode",
    "connectors/gmail.json",
    "inbox/chat-that.txt",
    "ads/so-lieu-that.csv",
)


class InitLocalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "factory"
        self.root.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_init_writes_local_files_from_owner_answers(self) -> None:
        result = Factory(self.root).init_local(
            interactive=False,
            industry="ngành chủ nêu",
            audience="khách chủ nêu",
            tone="giọng chủ nêu",
            gmail="viec@example.com",
            facebook_page="Page chủ nêu",
        )
        style = json.loads((self.root / "language" / "style.json").read_text(encoding="utf-8"))
        self.assertEqual(style["industry"], "ngành chủ nêu")
        self.assertEqual(style["audience"], "khách chủ nêu")
        self.assertEqual(style["tone"], "giọng chủ nêu")
        self.assertTrue((self.root / "knowledge" / "prices.md").is_file())
        self.assertTrue((self.root / "knowledge" / "hours.md").is_file())
        self.assertTrue((self.root / "state" / "mode").is_file())
        self.assertEqual((self.root / "state" / "mode").read_text(encoding="utf-8").strip(), "development")
        self.assertEqual(
            (self.root / "state" / "kill_switch").read_text(encoding="utf-8").strip(),
            "on",
        )
        self.assertTrue((self.root / "language" / "corrections.jsonl").is_file())
        gmail = json.loads((self.root / "connectors" / "gmail.json").read_text(encoding="utf-8"))
        self.assertEqual(gmail["mailbox"], "viec@example.com")
        facebook = json.loads((self.root / "connectors" / "facebook.json").read_text(encoding="utf-8"))
        self.assertEqual(facebook["page"], "Page chủ nêu")
        self.assertNotIn("Tran Duong", json.dumps(result, ensure_ascii=False))
        report = Factory(self.root).language_report()
        self.assertIn("ngành chủ nêu", report)

    def test_init_does_not_invent_blank_answers(self) -> None:
        Factory(self.root).init_local(interactive=False)
        style = json.loads((self.root / "language" / "style.json").read_text(encoding="utf-8"))
        self.assertIsNone(style.get("industry"))
        self.assertIsNone(style.get("audience"))
        self.assertIsNone(style.get("tone"))
        gmail = json.loads((self.root / "connectors" / "gmail.json").read_text(encoding="utf-8"))
        self.assertIsNone(gmail.get("mailbox"))

    def test_interactive_init_asks_short_questions(self) -> None:
        stdin = StringIO("ngành hỏi\nkhách hỏi\ngiọng hỏi\n\n\n")
        stdout = StringIO()
        from factory.init import run_init

        run_init(self.root, interactive=True, stdin=stdin, stdout=stdout)
        asked = stdout.getvalue()
        self.assertIn("Ngành của bạn là gì?", asked)
        self.assertIn("Bạn phục vụ ai?", asked)
        self.assertIn("Giọng nói với khách thế nào?", asked)
        self.assertIn("Hộp Gmail việc", asked)
        self.assertIn("Tên Page Facebook", asked)
        self.assertIn("Không hỏi token hay mật khẩu", asked)
        style = json.loads((self.root / "language" / "style.json").read_text(encoding="utf-8"))
        self.assertEqual(style["industry"], "ngành hỏi")
        gmail = json.loads((self.root / "connectors" / "gmail.json").read_text(encoding="utf-8"))
        self.assertIsNone(gmail.get("mailbox"))

    def test_local_paths_are_ignored_by_git(self) -> None:
        for relative in IGNORED_PATHS:
            completed = subprocess.run(
                ["git", "check-ignore", "-q", relative],
                cwd=REPO_ROOT,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, f"{relative} phải bị gitignore")
        tracked = subprocess.run(
            ["git", "ls-files", "samples/knowledge/prices.md", "samples/language/style.json"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("samples/knowledge/prices.md", tracked.stdout)
        self.assertIn("samples/language/style.json", tracked.stdout)


if __name__ == "__main__":
    unittest.main()
