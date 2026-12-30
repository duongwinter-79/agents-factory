"""A suggested message waits for the owner: nothing is sent, nothing is left blank, and the owner knows what it says."""

from __future__ import annotations

import io
import re
from contextlib import redirect_stdout
from datetime import date

from factory import customers, messages, tasks
from factory.cli import main
from factory.customers import CustomerError
from factory.paths import REPO_ROOT
from tests.test_customers import TODAY, Customers

CASES = REPO_ROOT / "jobs" / "tin-nhan"
ENGLISH = "Hi Anna,\n\nDid the samples arrive safely?\n\n## Nghĩa tiếng Việt\n\nChào Anna, mẫu đã tới an toàn chưa?\n"


class Messages(Customers):
    def setUp(self) -> None:
        super().setUp()
        self.anna = self.add(company="Weber GmbH", language="tiếng Anh", reach=["whatsapp=+4915123456789"])
        self.task = tasks.add(self.root, "Soạn tin")["id"]

    def write(self, text: str = ENGLISH, who: str = "", purpose: str = "Hỏi mẫu", channel: str = "whatsapp") -> str:
        (tasks.folder(self.root, self.task) / messages.FILE).write_text(text, encoding="utf-8")
        return messages.suggest(self.root, who or self.anna, self.task, channel, purpose, TODAY)

    def saved(self) -> dict:
        return customers.load(self.root, self.anna)


class Suggesting(Messages):
    def test_the_words_and_their_meaning_are_kept_apart(self) -> None:
        self.assertIn("Chưa gửi gì cho khách", self.write())
        item = self.saved()["drafts"][0]
        self.assertEqual((item["text"], item["meaning"]), ("Hi Anna,\n\nDid the samples arrive safely?", "Chào Anna, mẫu đã tới an toàn chưa?"))
        self.assertEqual(self.saved()["history"], [])
        self.assertIn("Tin nhắn đã soạn, chủ chưa gửi", customers.show(self.root, self.anna, TODAY))

    def test_a_foreign_message_needs_its_meaning_and_a_vietnamese_one_does_not(self) -> None:
        with self.assertRaisesRegex(CustomerError, "Nghĩa tiếng Việt"):
            self.write("Hi Anna")
        for number, language in enumerate(("tiếng Việt", "Tiếng việt", "Vietnamese")):
            self.write("Chào anh", self.add(f"Khách {number}", language=language))
        with self.assertRaisesRegex(CustomerError, "ngôn ngữ nào"):
            self.write(who=self.add("Không rõ"))

    def test_nothing_is_left_for_the_owner_to_fill_in(self) -> None:
        for blank in ("[giá]", "{{name}}", "____", "……", "XXX"):
            with self.assertRaisesRegex(CustomerError, "chưa điền"):
                self.write(f"Price is {blank} per kg.\n\n## Nghĩa tiếng Việt\n\nGiá.")
        with self.assertRaisesRegex(CustomerError, "phải có nội dung"):
            self.write("## Nghĩa tiếng Việt\n\nChào")
        self.assertEqual(self.saved()["drafts"], [])

    def test_a_new_version_replaces_the_last_one_only(self) -> None:
        self.write()
        self.write("Hello!\n## Nghĩa tiếng Việt\nChào!", purpose="hỏi MẪU")
        self.write(purpose="Báo giá")
        self.write(channel="email")
        self.assertEqual([(item["channel"], item["text"][:5]) for item in self.saved()["drafts"]], [("whatsapp", "Hello"), ("whatsapp", "Hi An"), ("email", "Hi An")])

    def test_another_customers_name_is_pointed_out(self) -> None:
        self.add("Kenji Tanaka", company="Sakura Foods", language="tiếng Nhật")
        self.assertNotIn("khách khác", self.write())
        text = self.write("We sent the same to Sakura Foods.\n## Nghĩa tiếng Việt\nĐã gửi.")
        self.assertIn("nhắc đến Sakura Foods, là khách khác", text)

    def test_too_many_waiting_messages_are_refused(self) -> None:
        for number in range(messages.MAX_DRAFTS):
            self.write(purpose=f"Lần {number}")
        with self.assertRaisesRegex(CustomerError, "chờ"):
            self.write(purpose="Thêm")
        self.assertEqual(len(self.saved()["drafts"]), messages.MAX_DRAFTS)


class AfterSending(Messages):
    def test_what_the_owner_really_sent_becomes_history(self) -> None:
        self.write()
        messages.sent(self.root, self.anna, self.saved()["drafts"][0]["id"], "Hi Anna, any news?", today=TODAY)
        one = self.saved()
        self.assertEqual(one["drafts"], [])
        self.assertEqual([(item["date"], item["kind"], item["channel"], item["text"]) for item in one["history"]], [("2026-12-31", "minh-nhan", "whatsapp", "Hi Anna, any news?")])

    def test_a_reminder_that_was_due_is_over_and_a_later_one_stays(self) -> None:
        self.change(self.anna, next_="2027-01-05", next_what="Hỏi mẫu")
        for day, left in ((date(2027, 1, 4), True), (date(2027, 1, 5), False)):
            self.write()
            text = messages.sent(self.root, self.anna, self.saved()["drafts"][0]["id"], today=day)
            self.assertEqual((bool(self.saved()["next"]), "Hẹn cũ đã xong" in text), (left, not left))

    def test_a_message_is_marked_sent_or_dropped_only_once(self) -> None:
        self.write()
        item = self.saved()["drafts"][0]["id"]
        messages.drop(self.root, self.anna, item)
        self.assertEqual((self.saved()["drafts"], self.saved()["history"]), ([], []))
        for run in (messages.sent, messages.drop):
            with self.assertRaisesRegex(CustomerError, "Không còn tin nhắn"):
                run(self.root, self.anna, item)

    def test_the_commands_in_the_guide_work(self) -> None:
        guide = (REPO_ROOT / ".claude" / "skills" / "messages" / "SKILL.md").read_text(encoding="utf-8")
        for last in ("sent", "drop"):
            (tasks.folder(self.root, self.task) / messages.FILE).write_text(ENGLISH, encoding="utf-8")
            for words in (("draft", self.anna, "--task", self.task, "--channel", "whatsapp", "--purpose", "Hỏi mẫu"), (last, self.anna)):
                self.assertIn(f"customer {words[0]}", guide)
                more = (self.saved()["drafts"][0]["id"],) if words[0] == last else ()
                out = io.StringIO()
                with redirect_stdout(out):
                    code = main(["--root", str(self.root), "customer", *words, *more])
                self.assertEqual(code, 0, out.getvalue())


class Cases(Customers):
    def test_every_case_says_when_to_use_it_what_to_say_and_what_to_avoid(self) -> None:
        found = sorted(CASES.glob("*.md"))
        self.assertGreaterEqual(len(found), 9)
        for path in found:
            text = path.read_text(encoding="utf-8")
            self.assertRegex(text, r"\A# .+\n\nDùng khi: .+\n\n## Nên có\n\n(- .+\n)+\n## Nên tránh\n\n(- .+\n)+\Z", path.name)
            self.assertIsNone(re.search(r"\{\{|“Chào", text), path.name)  # points to make, not words to copy
