from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from factory.allowlist import ToolDenied
from factory.app import Factory
from factory.approval_queue import record_decision, review_item
from factory.facebook import classify, parse_paste
from factory.paths import REPO_ROOT
from factory.queue import write_item
from factory.received import was_received
from tests.helpers import approve, make_root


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

    def test_the_program_never_writes_a_reply(self) -> None:
        for name, kind, channel in (
            ("hours", "faq_hours", "facebook_messenger"), ("comment", "faq_address", "facebook_comment"), ("complaint", "complaint", "facebook_messenger"),
        ):
            with self.subTest(name=name):
                draft = Factory(self.root).facebook_draft(self.root / "samples" / "inbox" / f"facebook-{name}.txt")
                self.assertEqual((draft["kind"], draft["channel"], draft["body"]), (kind, channel, ""))
                self.assertFalse(draft["gates_passed"] or draft["live_publish"])
                saved = json.loads(Path(draft["draft_path"]).read_text(encoding="utf-8"))
                self.assertEqual(saved["id"], draft["id"])
                self.assertTrue(was_received(self.root, saved))
                self.assertEqual(self.queued(draft["id"])["status"], "waiting_owner")
                with self.assertRaises(PermissionError):
                    record_decision(self.root, draft["id"], approve=True, actor="owner", seen_hash=review_item(self.root, draft["id"]).digest)
        shown = Factory(self.root).queue_report()
        self.assertEqual(shown.count("Bạn chưa viết câu trả lời"), 3)
        self.assertNotIn("A4", shown)
        self.allow_sending()
        self.assertFalse(Factory(self.root).send(draft).allowed)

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

    def complaint(self) -> str:
        return self.queued(Factory(self.root).facebook_draft(self.root / "samples" / "inbox" / "facebook-complaint.txt")["id"])["id"]

    def queued(self, item_id: str) -> dict:
        return json.loads((self.root / "queue" / f"{item_id}.json").read_text(encoding="utf-8"))

    def allow_sending(self) -> None:
        (self.root / "state" / "kill_switch").write_text("off", encoding="utf-8")

    def test_owner_can_replace_the_reply(self) -> None:
        factory, first = Factory(self.root), self.complaint()
        done = factory.revise(first, "Chào bạn, mình rất tiếc về việc này. Mình sẽ gọi lại sau.")
        self.assertEqual((done["status"], done["problems"]), ("waiting_owner", []))
        self.assertIn("mình rất tiếc", factory.queue_report())
        self.allow_sending()
        self.assertFalse(factory.send(self.queued(first)).allowed)
        approve(self.root, self.queued(first))
        self.assertTrue(factory.send(self.queued(first)).allowed)
        with self.assertRaises(ValueError):
            factory.revise(first, "Câu khác nữa nhé.")

    def test_revised_reply_is_checked_and_loses_the_old_approval(self) -> None:
        factory, first = Factory(self.root), self.complaint()
        factory.revise(first, "Chào bạn, mình rất tiếc về việc này.")
        record_decision(self.root, first, approve=True, actor="owner", seen_hash=review_item(self.root, first).digest)
        done = factory.revise(first, "Chào bạn, giá chỉ 5.000 đồng thôi.")
        self.assertEqual(done["status"], "check_failed")
        self.assertIn("5000 đồng", done["problems"][0])
        self.allow_sending()
        factory.revise(first, "Chào bạn, mình sẽ gọi lại sau.")
        self.assertIn("nội dung đã thay đổi", factory.send(self.queued(first)).reason)
        for bad in ("", "Chào bạn, mình sẽ gọi lại sau."):
            with self.assertRaises(ValueError):
                factory.revise(first, bad)

    def test_rejected_reply_can_be_revised(self) -> None:
        factory, first = Factory(self.root), self.complaint()
        record_decision(self.root, first, approve=False, actor="owner")
        self.assertEqual(factory.revise(first, "Chào bạn, mình sẽ gọi lại sau.")["status"], "waiting_owner")


if __name__ == "__main__":
    unittest.main()
