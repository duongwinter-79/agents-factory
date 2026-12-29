from __future__ import annotations

import json
import time
from datetime import timedelta
from unittest import mock

from factory import dashboard, mail_templates, mail_watch, talk, tasks
from factory.audit import append_event, read_events
from factory.clock import isoformat, now
from factory.usage import record_windows
from tests.test_dashboard import Base, ServerTests


class MailBase(Base):
    def setUp(self) -> None:
        super().setUp()
        patch = mock.patch.object(mail_watch, "MAX_SECONDS", 15)  # a check that waits for the owner fails the test instead of hanging it
        patch.start()
        self.addCleanup(patch.stop)
        with mock.patch.object(mail_watch.threading, "Thread"):  # the test decides when to look
            self.watch = mail_watch.Watch(self.root, self.talks)

    def show(self) -> dict:
        return mail_watch.show(self.root, self.talks)

    def saved(self, **changes: object) -> None:
        mail_watch._update(self.root, **changes)


class CheckTests(MailBase):
    def test_a_check_leaves_drafts_to_review_and_can_only_read(self) -> None:
        self.switch("off")  # even when sending is allowed
        self.watch.check()
        found = tasks.load_all(self.root)
        self.assertEqual({one["mail"] for one in found}, {"message0", "message1"})
        self.assertEqual({self.situation(one["id"]) for one in found}, {"review"})
        shown = self.show()
        # Reading was allowed twice. Sending, making a Gmail draft, reading another service and opening a web page were refused.
        self.assertEqual(shown["summary"], "Có 2 thư mới, cả 2 thư cần bạn. allow allow deny deny deny deny")
        self.assertEqual((shown["problem"], shown["working"], self.settings), ("", False, talk.MAIL_SETTINGS_FILE))
        self.assertNotIn("approval", {one["kind"] for one in read_events(self.root)})
        self.assertNotIn(mail_watch.KEY, self.talks.open)

    def test_the_same_message_becomes_a_task_once_even_after_it_was_deleted(self) -> None:
        self.watch.check()
        self.watch.check()
        self.assertEqual(len(tasks.load_all(self.root)), 2)
        for one in tasks.load_all(self.root):
            tasks.delete(self.root, one["id"], self.talks)
        self.watch.check()
        self.assertEqual(tasks.load_all(self.root), [])
        for bad in ("", "a b", "../../x", "x" * 65):
            with self.assertRaises(ValueError):
                mail_watch.claim(self.root, bad)

    def test_a_damaged_list_of_handled_mail_stops_new_tasks(self) -> None:
        (self.root / "state" / "mail_seen.json").write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            tasks.add(self.root, "Trả lời thư", mail="message0")
        self.assertEqual(tasks.load_all(self.root), [])

    def test_it_is_off_until_the_owner_chooses_and_then_keeps_the_time(self) -> None:
        self.assertEqual(self.show()["minutes"], 0)
        self.assertFalse(self.watch._due(mail_watch.load(self.root)))
        for bad in (5, "60", True, None, -30):
            with self.assertRaises(ValueError):
                mail_watch.set_minutes(self.root, bad)
        mail_watch.set_minutes(self.root, 60)
        self.assertTrue(self.watch._due(mail_watch.load(self.root)))
        for minutes, due in ((59, False), (61, True)):
            self.saved(tried=isoformat(now() - timedelta(minutes=minutes)))
            self.assertEqual(self.watch._due(mail_watch.load(self.root)), due)
        (self.root / "state" / "mail_watch.json").write_text("[", encoding="utf-8")
        self.assertEqual(mail_watch.load(self.root)["minutes"], 0)

    def test_a_failed_check_is_shown_and_its_mail_is_looked_at_again(self) -> None:
        good = isoformat(now() - timedelta(hours=3))
        self.saved(checked=good, summary="Không có thư mới.")
        with mock.patch.object(mail_watch, "prompt", return_value="HỎNG"):
            self.watch.check()
        self.assertIn("máy lỗi", self.show()["problem"])
        self.assertEqual(self.show()["checked"], good)
        with mock.patch.object(mail_watch, "prompt", return_value=mail_watch.NOT_CONNECTED):
            self.watch.check()
        self.assertIn("Gmail chưa kết nối", self.show()["problem"])
        self.assertEqual(self.show()["checked"], good)
        self.watch.check()
        self.assertEqual(self.show()["problem"], "")
        self.assertGreater(self.show()["checked"], good)

    def test_mail_that_could_not_be_saved_is_looked_at_again(self) -> None:
        """A real check once failed to add a task and still ended normally, so that message would have been lost."""
        with mock.patch.object(mail_watch, "prompt", return_value="Chào bạn"):
            self.watch.check()
        self.assertIn("chưa ghi hết thư", self.show()["problem"])
        self.assertEqual(self.show()["checked"], "")
        self.assertEqual([one["result"] for one in read_events(self.root) if one["kind"] == "mail_check"], ["failed"])

    def test_how_far_back_it_looks(self) -> None:
        start = now().replace(microsecond=0)
        self.assertEqual(mail_watch._since(self.root, start), start - timedelta(days=1))
        self.saved(checked=isoformat(start - timedelta(hours=2)))
        self.assertEqual(mail_watch._since(self.root, start), start - timedelta(hours=2, minutes=10))
        self.saved(checked=isoformat(start - timedelta(days=60)))
        self.assertEqual(mail_watch._since(self.root, start), start - timedelta(days=7))

    def test_it_leaves_the_last_of_the_plan_to_the_owner(self) -> None:
        record_windows(self.root, {"rate_limits": {"five_hour": {"used_percentage": 85, "resets_at": time.time() + 3600}}})
        self.watch.check()
        self.assertIn("85%", self.show()["problem"])
        self.assertEqual(self.sessions, [])
        self.watch.check(by_owner=True)
        self.assertEqual((len(self.sessions), self.show()["problem"]), (1, ""))

    def test_nobody_is_kept_waiting_by_an_unattended_question(self) -> None:
        with mock.patch.object(mail_watch, "prompt", return_value="HỎI"):
            self.watch.check()
        self.assertIn("deny", self.show()["problem"])

    def test_an_unattended_check_may_not_change_what_the_assistant_knows(self) -> None:
        self.talks.protect(1)
        denied = [json.loads((self.root / name).read_text(encoding="utf-8"))["permissions"]["deny"] for name in (talk.SETTINGS_FILE, talk.MAIL_SETTINGS_FILE)]
        self.assertLess(set(denied[0]), set(denied[1]))
        for rule in ("WebFetch", "WebSearch", "Bash(*run-factory* profile*)", "PowerShell(*run-factory* learn*)"):
            self.assertIn(rule, denied[1])


class TemplateTests(MailBase):
    TEXT = "Chào anh/chị,\n\nShop mở cửa từ 8 giờ đến 20 giờ.\n\nCảm ơn anh/chị."

    def test_a_draft_from_a_template_keeps_the_owners_words(self) -> None:
        mail_templates.save(self.root, "Khách hỏi giờ mở cửa", self.TEXT)
        template = mail_templates.load(self.root)[0]
        self.watch.check()
        task = next(one for one in tasks.load_all(self.root) if one.get("template"))
        self.assertEqual(task["template"], template["id"])
        kept = lambda: next(one for one in dashboard.overview(self.root, self.talks)["tasks"] if one["id"] == task["id"])["kept"]
        self.assertEqual(kept(), {"case": "Khách hỏi giờ mở cửa", "same": True})
        path = tasks.folder(self.root, task["id"]) / "result.md"
        path.write_text(path.read_text(encoding="utf-8").replace("20 giờ", "22 giờ"), encoding="utf-8")
        self.assertFalse(kept()["same"])
        mail_templates.remove(self.root, template["id"])
        self.assertEqual(kept(), {"case": "", "same": False})

    def test_only_complete_templates_for_new_cases_are_saved(self) -> None:
        mail_templates.save(self.root, "Khách hỏi giờ", "Shop mở cửa cả ngày.")
        for case, text in (("", "a"), ("a", " "), ("khách  hỏi GIỜ", "b"), ("Tên", "Chào {{tên}}"), ("a" * 201, "b"), ("a", "b" * 5001)):
            with self.assertRaises(ValueError):
                mail_templates.save(self.root, case, text)
        one = mail_templates.load(self.root)[0]
        mail_templates.save(self.root, "Khách hỏi giờ", "Shop mở cửa đến 20 giờ.", one["id"])
        self.assertEqual([(it["id"], it["text"]) for it in mail_templates.load(self.root)], [(one["id"], "Shop mở cửa đến 20 giờ.")])
        with self.assertRaises(ValueError):
            mail_templates.save(self.root, "Khác", "x", "00000000")
        (self.root / "state" / "mail_templates.json").write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):  # never written over
            mail_templates.save(self.root, "Mới", "x")

    def test_an_unknown_template_does_not_use_up_the_message(self) -> None:
        with self.assertRaises(ValueError):
            tasks.add(self.root, "Trả lời thư", mail="message0", template="00000000")
        self.assertTrue(tasks.add(self.root, "Trả lời thư", mail="message0")["mail"])


class PageTests(ServerTests):
    """Only the tests below; the ones ServerTests has run in their own file."""

    def test_the_owner_starts_a_check_and_sends_only_after_the_popup(self) -> None:
        self.switch("off")
        self.assertEqual(self.ask("/api/mail-check", {})[0], 200)
        end = time.monotonic() + 30
        while (mail := json.loads(self.ask("/api/overview")[1])["mail"])["working"] or not mail["checked"]:
            self.assertLess(time.monotonic(), end, mail)
            time.sleep(0.05)
        shown = json.loads(self.ask("/api/overview")[1])
        self.assertEqual(shown["today"], {"mail": 2, "sent": 0, "refused": 0, "done": 0, "auto": 0, "answered": 0, "posts": 0})
        task = shown["tasks"][0]["id"]
        self.assertEqual(self.ask(f"/api/tasks/{task}/tell", {"text": "Tôi đồng ý. Hãy gửi đúng thư này trong chuỗi thư gốc."})[0], 200)
        one = self.until(lambda it: it.asks, tasks.talk(self.root, task, self.talks))
        self.assertEqual(one.situation(), "approve")
        one.answer("r1", False)
        self.finish(one)
        self.assertEqual(json.loads(self.ask("/api/overview")[1])["today"]["refused"], 1)
        append_event(self.root, {"kind": "external_action", "tool": "reply", "result": "done"})
        self.assertEqual(json.loads(self.ask("/api/overview")[1])["today"]["sent"], 1)

    def test_the_page_sets_the_times_and_the_templates(self) -> None:
        with mock.patch.object(mail_watch.Watch, "check"):
            self.assertEqual(self.ask("/api/settings/mail-watch", {"minutes": 7})[0], 400)
            self.assertEqual(self.ask("/api/settings/mail-watch", {"minutes": 120})[0], 200)
            self.assertEqual(json.loads(self.ask("/api/settings")[1])["watch"]["minutes"], 120)
            self.assertEqual(self.ask("/api/mail-templates/save", {"case": "Hỏi giờ", "text": "8 giờ."})[0], 200)
            one = json.loads(self.ask("/api/replies")[1])["templates"][0]
            self.assertEqual((one["case"], one["text"]), ("Hỏi giờ", "8 giờ."))
            self.assertEqual(self.ask("/api/mail-templates/delete", {"id": one["id"]})[0], 200)
            self.assertEqual(json.loads(self.ask("/api/replies")[1])["templates"], [])


# The shared set-up is wanted here, not the tests that come with it.
for _name in [one for one in dir(ServerTests) if one.startswith("test_")]:
    setattr(PageTests, _name, None)
del Base, ServerTests
