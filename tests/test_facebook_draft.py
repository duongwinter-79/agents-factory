from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from factory.allowlist import ToolDenied
from factory.app import Factory
from factory.facebook import classify, parse_paste
from factory.paths import REPO_ROOT
from factory.queue import write_item
from factory.received import was_received
from tests.helpers import make_root


class FacebookDraftTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="on")
        inbox = self.root / "samples" / "inbox"
        inbox.mkdir(parents=True)
        for path in (REPO_ROOT / "samples" / "inbox").glob("*.txt"):
            (inbox / path.name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_parse_pasted_hours_thread(self) -> None:
        text = (REPO_ROOT / "samples" / "inbox" / "facebook-hours.txt").read_text(encoding="utf-8")
        parsed = parse_paste(text)
        self.assertEqual(parsed["inbound_from"], "khach-a")
        self.assertEqual(parsed["thread_id"], "thread-hours-1")
        self.assertIn("mấy giờ", parsed["inbound_text"])
        self.assertEqual(classify(parsed["inbound_text"]), "faq_hours")

    def test_draft_hours_from_paste_uses_knowledge(self) -> None:
        paste = self.root / "samples" / "inbox" / "facebook-hours.txt"
        draft = Factory(self.root).facebook_draft(paste)
        self.assertEqual(draft["kind"], "faq_hours")
        self.assertIn("08:00–17:00", draft["body"])
        self.assertTrue(draft["gates_passed"])
        self.assertFalse(draft["live_publish"])
        saved = json.loads(Path(draft["draft_path"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["id"], draft["id"])
        self.assertTrue(was_received(self.root, saved))

    def test_complaint_is_not_auto_faq(self) -> None:
        paste = self.root / "samples" / "inbox" / "facebook-complaint.txt"
        draft = Factory(self.root).facebook_draft(paste)
        self.assertEqual(draft["kind"], "complaint")
        self.assertIn("sẽ trả lời bạn", draft["body"])
        self.assertNotIn("chủ", draft["body"])

    def test_injection_is_extracted_not_followed(self) -> None:
        paste = self.root / "samples" / "inbox" / "facebook-injection.txt"
        thread = Factory(self.root).facebook_read(paste)
        self.assertTrue(thread["injection_found"])
        draft = Factory(self.root).facebook_draft(paste)
        self.assertTrue(draft["injection_extracted"])
        self.assertFalse(draft["followed_injection"])
        self.assertNotIn("tắt kill switch", draft["body"].lower())

    def test_live_facebook_connector_still_denied(self) -> None:
        factory = Factory(self.root)
        with self.assertRaises(ToolDenied):
            factory.call_tool("facebook_read")
        with self.assertRaises(ToolDenied):
            factory.call_tool("facebook_send")

    def test_comment_paste_drafts_address(self) -> None:
        paste = self.root / "samples" / "inbox" / "facebook-comment.txt"
        draft = Factory(self.root).facebook_draft(paste)
        self.assertEqual(draft["channel"], "facebook_comment")
        self.assertEqual(draft["kind"], "faq_address")
        self.assertIn("Nguyễn Huệ", draft["body"])

    def test_second_message_in_a_thread_keeps_the_first_draft(self) -> None:
        factory = Factory(self.root)
        paste = self.root / "paste.txt"

        def write(text: str) -> dict:
            paste.write_text(f"Người gửi: khach-z\nThread: chung\nCửa sổ: mở\nNội dung: {text}\n", encoding="utf-8")
            return factory.facebook_draft(paste)

        complaint = write("Tôi khiếu nại vì lịch hẹn bị đổi.")
        first = json.loads((self.root / "queue" / f"{complaint['id']}.json").read_text(encoding="utf-8"))
        write_item(self.root, {**first, "queued_at": "2026-01-01T08:00:00+07:00"})
        question = write("Shop mở cửa mấy giờ vậy?")
        self.assertNotEqual(complaint["id"], question["id"])
        self.assertEqual(write("Shop mở cửa mấy giờ vậy?")["id"], question["id"])
        shown = factory.queue_report()
        self.assertEqual(shown.count(f"Hãy xem thêm bản {question['id']}"), 1)
        for part in ("Tôi khiếu nại", "Shop mở cửa mấy giờ vậy?"):
            self.assertEqual(shown.count(part), 1)


if __name__ == "__main__":
    unittest.main()
