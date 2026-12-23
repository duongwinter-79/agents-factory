from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.cli import main
from factory.paths import REPO_ROOT
from tests.helpers import make_root, owner_approval


HOURS_PASTE = """Kênh: Facebook Messenger (dán tay, chưa nối connector)
Người gửi: khach-a
Thread: thread-hours-1
Cửa sổ: mở
Nội dung: Shop mở cửa mấy giờ vậy?
"""


class OwnerPasteTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), mode="development", kill="on")
        (self.root / "inbox").mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_paste(self, name: str, text: str) -> Path:
        path = self.root / "inbox" / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_paste_writes_vietnamese_draft_and_queues_item(self) -> None:
        self._write_paste("chat-khach.txt", HOURS_PASTE)
        code, text = Factory(self.root).owner_paste()
        self.assertEqual(code, 0, text)
        self.assertIn("drafts/", text)
        self.assertIn("chưa gửi", text.lower())
        markdown = (self.root / "drafts" / "fb-thread-hours-1.md").read_text(encoding="utf-8")
        self.assertIn("Nháp trả lời Facebook", markdown)
        self.assertIn("08:00–17:00", markdown)
        self.assertIn("gửi giả", markdown)
        saved = json.loads((self.root / "drafts" / "fb-thread-hours-1.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["kind"], "faq_hours")
        queued = json.loads((self.root / "queue" / "fb-thread-hours-1.json").read_text(encoding="utf-8"))
        self.assertEqual(queued["status"], "waiting_owner")
        self.assertEqual(queued["lane"], "owner")

    def test_missing_inbox_file_tells_owner_in_vietnamese(self) -> None:
        code, text = Factory(self.root).owner_paste()
        self.assertEqual(code, 2)
        self.assertIn("inbox/", text)
        self.assertIn(".txt", text)
        self.assertIn("Kênh:", text)
        self.assertNotIn("Traceback", text)

    def test_wrong_format_tells_owner_what_to_fix(self) -> None:
        self._write_paste("sai.txt", "xin chào shop\n")
        code, text = Factory(self.root).owner_paste("sai.txt")
        self.assertEqual(code, 2)
        self.assertIn("Kênh:", text)
        self.assertIn("Người gửi:", text)
        self.assertIn("Thread:", text)
        self.assertIn("Nội dung:", text)
        self.assertFalse((self.root / "drafts" / "fb-sai.json").exists())

    def test_messenger_without_window_asks_for_cua_so(self) -> None:
        self._write_paste(
            "thieu-cua-so.txt",
            "Kênh: Facebook Messenger\nNgười gửi: khach-a\nThread: t1\nNội dung: mở cửa mấy giờ?\n",
        )
        code, text = Factory(self.root).owner_paste("thieu-cua-so.txt")
        self.assertEqual(code, 2)
        self.assertIn("Cửa sổ:", text)

    def test_named_missing_file_is_plain_vietnamese(self) -> None:
        code, text = Factory(self.root).owner_paste("khong-co.txt")
        self.assertEqual(code, 2)
        self.assertIn("Không thấy file", text)
        self.assertIn("inbox/", text)

    def test_development_still_needs_owner_approval(self) -> None:
        self._write_paste("chat-khach.txt", HOURS_PASTE)
        factory = Factory(self.root)
        code, _text = factory.owner_paste()
        self.assertEqual(code, 0)
        draft = json.loads((self.root / "drafts" / "fb-thread-hours-1.json").read_text(encoding="utf-8"))
        refused = factory.facebook_reply(draft)
        self.assertFalse(refused.allowed)

    def test_kill_switch_still_blocks_send_after_paste(self) -> None:
        self._write_paste("chat-khach.txt", HOURS_PASTE)
        factory = Factory(self.root)
        factory.owner_paste()
        draft = json.loads((self.root / "drafts" / "fb-thread-hours-1.json").read_text(encoding="utf-8"))
        blocked = factory.facebook_reply(draft, approval=owner_approval(draft))
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.reason, "kill switch đang bật")

    def test_approved_send_stays_fake_when_kill_switch_off(self) -> None:
        root = make_root(Path(self._tmp.name) / "off", mode="development", kill="off")
        (root / "inbox").mkdir()
        (root / "inbox" / "chat-khach.txt").write_text(HOURS_PASTE, encoding="utf-8")
        factory = Factory(root)
        factory.owner_paste()
        draft = json.loads((root / "drafts" / "fb-thread-hours-1.json").read_text(encoding="utf-8"))
        sent = factory.facebook_reply(draft, approval=owner_approval(draft))
        self.assertTrue(sent.allowed, sent.reason)
        self.assertEqual(sent.result, "sent_fake")

    def test_cli_paste_prints_vietnamese(self) -> None:
        self._write_paste("chat-khach.txt", HOURS_PASTE)
        code = main(["--root", str(self.root), "paste"])
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "drafts" / "fb-thread-hours-1.md").is_file())

    def test_owner_paste_files_are_gitignored(self) -> None:
        completed = subprocess.run(
            ["git", "check-ignore", "-q", "inbox/chat-that.txt"],
            cwd=REPO_ROOT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0)
        readme_ignored = subprocess.run(
            ["git", "check-ignore", "-q", "inbox/README.md"],
            cwd=REPO_ROOT,
            check=False,
        )
        self.assertNotEqual(readme_ignored.returncode, 0)
        self.assertTrue((REPO_ROOT / "inbox" / "README.md").is_file())
        tracked = subprocess.run(
            ["git", "ls-files", "samples/inbox/facebook-hours.txt"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("samples/inbox/facebook-hours.txt", tracked.stdout)

    def test_paste_scripts_exist(self) -> None:
        for name in ("paste", "paste.cmd"):
            self.assertTrue((REPO_ROOT / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
