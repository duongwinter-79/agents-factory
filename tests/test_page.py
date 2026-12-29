"""The connected Facebook Page, against a stand-in for Meta. What matters: only approved or owner-written words go out, once, to the right place."""

from __future__ import annotations

import http.client
import json
import os
import tempfile
import threading
import time
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from factory import approval_queue, cli, dashboard, mail_templates, meta, page, page_desk, page_inbox, replies, reply_edits, tasks
from factory.approval import load_approval
from factory.audit import append_event, read_events
from factory.clock import isoformat, now
from factory.doctor import render_doctor, run_doctor
from factory.hashutil import draft_hash
from factory.ledger import already_sent
from factory.meta import MetaError
from factory.page import PageError
from factory.paths import PAGE_KEY_FILE, REPO_ROOT
from factory.promote import check_promotion, owner_promote, seen_by_owner
from factory.queue import list_items
from factory.report import render_daily_report
from factory.send_gate import attempt_send
from factory.state import load_state
from tests.fake_facebook import KEY, FakeFacebook, stamp
from tests.helpers import ANSWER, QUESTION, make_root, own_knowledge

LATE = {"message": "This message is sent outside of allowed window.", "code": 10, "error_subcode": 2018278}


class PageBase(unittest.TestCase):
    kill = "off"

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = make_root(Path(tmp.name), kill=self.kill)
        own_knowledge(self.root)
        self.facebook = FakeFacebook()
        self.addCleanup(self.facebook.close)
        for name, value in (("API", self.facebook.address), ("SECONDS", 5)):
            patch = mock.patch.object(meta, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def connect(self) -> None:
        page.connect(self.root, "user-key")
        page.update(self.root, since=isoformat(now() - timedelta(days=9)))

    def look(self) -> list[dict]:
        page_inbox.check(self.root)
        return page_desk.show(self.root)["waiting"]

    def reply(self, one: dict, text: str | None = None) -> None:
        page_desk.answer(self.root, one["id"], one["seen"], one["body"] if text is None else text)

    def kinds(self, kind: str) -> list[dict]:
        return [one for one in read_events(self.root) if one["kind"] == kind]

    def go_live(self) -> None:
        """What the owner does on the first day: write one reply, approve five answers, then switch."""
        reply_edits.save(self.root, QUESTION, ANSWER)
        (self.root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")
        self.facebook.write("Mai", QUESTION)
        self.look()
        (self.root / "state" / "kill_switch").write_text("off\n", encoding="utf-8")
        for number in range(4):
            self.facebook.write(f"Khách {number}", QUESTION if number == 0 else f"Cho mình hỏi thêm về mẫu số {number}")
        for number, one in enumerate(self.look()):
            self.reply(one, one["body"] or f"Dạ, mẫu này còn ạ ({number}).")
        owner_promote(self.root)
        self.facebook.asked.clear()


class ConnectTests(PageBase):
    def test_the_key_is_never_in_an_address_a_log_or_a_readable_file(self) -> None:
        page.connect(self.root, "user-key", "app-1", "app-secret")
        self.look()
        for _method, path, given, header in self.facebook.asked:
            self.assertNotIn(KEY, path + json.dumps(given))
            self.assertTrue(header.startswith("Bearer ") or path == "oauth/access_token")
        self.assertEqual(self.facebook.asked[-1][3], f"Bearer {KEY}")
        self.assertTrue(self.facebook.asked[-1][2]["appsecret_proof"])
        for path in self.root.rglob("*"):
            if path.is_file() and (os.name == "nt" or path.name != Path(PAGE_KEY_FILE).name):
                for secret in (KEY, "user-key", "long-key", "app-secret"):
                    self.assertNotIn(secret.encode(), path.read_bytes(), path)
        self.assertEqual(page.load(self.root).key, KEY)

    def test_a_key_of_the_page_itself_works_too(self) -> None:
        self.assertIn("Tiệm Hoa Thử", page.connect(self.root, KEY)["message"])

    def test_the_owner_chooses_when_there_are_several_pages(self) -> None:
        self.facebook.pages.append({"id": "200", "name": "Page khác", "access_token": "page-key-2"})
        self.assertEqual([one["id"] for one in page.connect(self.root, "user-key")["pages"]], ["100", "200"])
        self.assertEqual(page.saved(self.root), {})
        page.connect(self.root, "user-key", page_id="200")
        self.assertEqual(page.load(self.root).key, "page-key-2")

    def test_bad_keys_are_explained_and_nothing_is_saved(self) -> None:
        for given in (("wrong",), ("",), ("a b",), ("user-key", "app-1", "")):
            with self.assertRaises(ValueError) as caught:
                page.connect(self.root, *given)
            self.assertNotIn("wrong", str(caught.exception))
        self.assertEqual(page.saved(self.root), {})

    def test_missing_permissions_are_named(self) -> None:
        self.connect()
        self.assertEqual({one.split(":")[0] for one in page_desk.show(self.root)["missing"]}, {"pages_read_user_content", "pages_manage_engagement", "pages_manage_posts"})

    def test_disconnecting_removes_the_key_and_stops_everything(self) -> None:
        self.connect()
        self.facebook.write("Mai", "Còn hoa ly không shop?")
        one = self.look()[0]
        page.disconnect(self.root)
        self.assertFalse((self.root / PAGE_KEY_FILE).exists())
        with self.assertRaises(ValueError):
            self.reply(one, "Dạ còn ạ.")
        self.assertEqual(self.facebook.sent(), [])

    def test_the_key_never_follows_a_redirect(self) -> None:
        self.connect()
        self.assertIsNone(meta._NoRedirect().redirect_request(None))
        self.assertFalse([one for one in meta.OPENER.handlers if type(one).__name__ == "HTTPRedirectHandler"])

    def test_the_real_address_is_metas_own(self) -> None:
        text = (REPO_ROOT / "factory" / "meta.py").read_text(encoding="utf-8")
        self.assertIn('API = "https://graph.facebook.com/', text)

    def test_the_assistant_may_not_touch_the_key_or_the_queue(self) -> None:
        denied = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        for rule in (f"Read(/{PAGE_KEY_FILE})", "Edit(/state/**)", "Edit(/queue/**)", "Edit(/drafts/**)"):
            self.assertIn(rule, denied)


class ReadTests(PageBase):
    def setUp(self) -> None:
        super().setUp()
        self.connect()

    def test_a_message_waits_once_with_nothing_written(self) -> None:
        self.facebook.write("Mai", "Còn hoa ly không shop?")
        self.look()
        (one,) = self.look()
        self.assertEqual((one["person"], one["text"], one["body"], one["notes"]), ("Mai", "Còn hoa ly không shop?", "", []))
        self.assertEqual(self.facebook.sent(), [])

    def test_messages_from_before_connecting_are_left_alone(self) -> None:
        page.update(self.root, since=isoformat())
        self.facebook.write("Mai", "Tin cũ", seconds=-3600)
        self.assertEqual(self.look(), [])

    def test_what_was_written_before_connecting_is_not_mixed_in(self) -> None:
        page.update(self.root, since=isoformat(now() - timedelta(seconds=60)))
        self.facebook.write("Mai", "Tin cũ", seconds=-3600)
        self.facebook.write("Mai", "Tin mới")
        self.assertEqual([one["text"] for one in self.look()], ["Tin mới"])

    def test_several_messages_in_a_row_are_one_question(self) -> None:
        reply_edits.save(self.root, QUESTION, ANSWER)
        self.facebook.write("Mai", QUESTION, seconds=-60)
        self.assertEqual(self.look()[0]["body"], ANSWER)
        self.facebook.write("Mai", "Mà thôi, cho mình hủy đơn")
        (one,) = self.look()
        self.assertEqual((one["text"], one["body"]), (f"{QUESTION}\nMà thôi, cho mình hủy đơn", ""))

    def test_an_answer_on_the_page_itself_clears_the_queue(self) -> None:
        self.facebook.write("Mai", "Còn hoa ly không shop?", seconds=-60)
        comment = self.facebook.comment("Lan", "Giá sao shop?", seconds=-60)
        self.assertEqual(len(self.look()), 2)
        self.facebook.write("Mai", "Còn nhé chị", by_page=True)
        comment["comments"].append({"id": "x", "message": "Inbox ạ", "created_time": stamp(), "from": {"id": "100"}, "comments": []})
        self.assertEqual(self.look(), [])

    def test_comments_and_replies_under_them_wait_too(self) -> None:
        top = self.facebook.comment("Lan", "Đẹp quá", seconds=-60)
        top["comments"].append({"id": "sub", "message": "Bao nhiêu một bó vậy?", "created_time": stamp(), "from": {"id": "p-Tú", "name": "Tú"}, "comments": []})
        self.assertEqual({one["text"] for one in self.look()}, {"Đẹp quá", "Bao nhiêu một bó vậy?"})
        self.assertEqual({one["about"] for one in self.look()}, {"Hoa hồng mới về hôm nay"})

    def test_a_picture_or_a_missing_name_still_reaches_the_owner(self) -> None:
        self.facebook.write("Mai", "")
        del self.facebook.comment("Lan", "Giá sao shop?")["from"]
        self.assertEqual({one["text"] for one in self.look()}, {page_inbox.NO_WORDS, "Giá sao shop?"})

    def test_one_side_failing_does_not_hide_the_other(self) -> None:
        self.facebook.fail["feed"] = (403, {"message": "Requires pages_read_user_content", "code": 200})
        self.facebook.write("Mai", "Còn hoa ly không shop?")
        self.assertEqual(len(self.look()), 1)
        shown = page_desk.overview(self.root)
        self.assertIn("Chưa đọc được bình luận", shown["problem"])
        self.assertIn("App Review", shown["problem"])
        self.look()
        self.assertEqual(len(self.kinds("page_check")), 1)
        self.assertIn("Chưa đọc được bình luận", render_doctor(run_doctor(self.root, [])))
        self.facebook.fail.clear()
        self.look()
        self.assertEqual(page_desk.overview(self.root)["problem"], "")

    def test_when_it_looks(self) -> None:
        self.assertTrue(page_inbox.due(page.saved(self.root)))
        self.look()
        self.assertFalse(page_inbox.due(page.saved(self.root)))
        page.update(self.root, tried=isoformat(now() - timedelta(minutes=16)))
        self.assertTrue(page_inbox.due(page.saved(self.root)))
        page.update(self.root, tried=isoformat(now()))
        page_inbox.ask_now(self.root)
        self.assertTrue(page_inbox.due(page.saved(self.root)))
        self.look()
        page.set_minutes(self.root, 0)
        self.assertFalse(page_inbox.due(page.saved(self.root)))
        self.assertFalse(page_inbox.due({}))
        for bad in (2, "5", True, None):
            with self.assertRaises(PageError):
                page.set_minutes(self.root, bad)


class AnswerTests(PageBase):
    def setUp(self) -> None:
        super().setUp()
        self.connect()
        self.facebook.write("Mai", "Còn hoa ly không shop?", seconds=-60)

    def test_the_owners_words_go_to_that_person_once(self) -> None:
        one = self.look()[0]
        self.reply(one, "OK, 350k nhé")  # a price the knowledge does not have: these are the owner's own words
        self.assertEqual(self.facebook.sent(), [("100/messages", {"recipient": {"id": "p-Mai"}, "message": {"text": "OK, 350k nhé"}, "messaging_type": "RESPONSE"})])
        self.assertEqual(self.look(), [])
        with self.assertRaises(PageError):
            self.reply(one, "OK, 350k nhé")
        self.assertEqual(len(self.facebook.sent()), 1)
        self.assertEqual((self.kinds("send")[0]["result"], self.kinds("send")[0]["owner_decision"]), ("sent", "approve"))
        self.assertEqual(page_desk.show(self.root)["recent"][0]["body"], "OK, 350k nhé")

    def test_a_comment_is_answered_under_that_comment(self) -> None:
        comment = self.facebook.comment("Lan", "Giá sao shop?")
        one = next(one for one in self.look() if one["person"] == "Lan")
        self.reply(one, "Dạ, shop nhắn riêng ạ.")
        self.assertEqual(self.facebook.sent(), [(f"{comment['id']}/comments", {"message": "Dạ, shop nhắn riêng ạ."})])

    def test_nothing_goes_out_while_sending_is_stopped(self) -> None:
        one = self.look()[0]
        (self.root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")
        with self.assertRaises(PageError):
            self.reply(one, "Dạ còn ạ.")
        with self.assertRaises(PageError):
            page_desk.publish(self.root, "Hoa mới về", "")
        self.assertEqual((self.facebook.sent(), self.kinds("owner_decision")), ([], []))

    def test_what_the_owner_read_must_still_be_what_is_there(self) -> None:
        one = self.look()[0]
        with self.assertRaises(PageError):
            self.reply({**one, "seen": "0" * 64}, "Dạ còn ạ.")
        self.facebook.write("Mai", "À thôi khỏi")
        with self.assertRaises(PageError) as caught:
            self.reply(one, "Dạ còn ạ.")
        self.assertIn("vừa nhắn thêm", str(caught.exception))
        self.assertIsNone(load_approval(self.root, one["id"]))
        self.facebook.write("Mai", "Còn nhé", by_page=True)
        with self.assertRaises(PageError) as caught:
            self.reply(page_desk.show(self.root)["waiting"][0], "Dạ còn ạ.")
        self.assertIn("đã trả lời", str(caught.exception))
        self.assertEqual(self.facebook.sent(), [])

    def test_a_yes_that_did_not_send_never_sends_later(self) -> None:
        one = self.look()[0]
        self.facebook.fail["100/messages"] = (400, LATE)
        with self.assertRaises(PageError) as caught:
            self.reply(one, "Dạ còn ạ.")
        self.assertIn("quá thời hạn", str(caught.exception))
        self.assertEqual(approval_queue.approved_items(self.root), [])
        (again,) = page_desk.show(self.root)["waiting"]
        self.assertEqual((again["body"], "quá thời hạn" in again["notes"][0]), ("Dạ còn ạ.", True))
        self.assertFalse(attempt_send(self.root, approval_queue.review_item(self.root, one["id"]).draft).allowed)
        self.facebook.fail.clear()
        self.reply(again)  # the owner may try again
        self.assertEqual(len(self.kinds("send")), 1)

    def test_when_nobody_knows_whether_it_arrived_it_is_not_sent_again(self) -> None:
        one = self.look()[0]
        self.facebook.fail["100/messages"] = (0, {})
        with self.assertRaises(PageError) as caught:
            self.reply(one, "Dạ còn ạ.")
        self.assertIn("Hãy mở Page xem", str(caught.exception))
        self.facebook.fail.clear()
        self.assertEqual((page_desk.show(self.root)["waiting"], page_desk.show(self.root)["uncertain"]), ([], ["Mai"]))
        draft = approval_queue.review_item(self.root, one["id"]).draft
        self.assertTrue(already_sent(self.root, draft_hash(draft)))
        self.assertFalse(attempt_send(self.root, draft).allowed)
        self.assertEqual(len(self.facebook.sent()), 1)

    def test_after_24_hours_the_reply_waits_for_metas_permission(self) -> None:
        self.facebook.write("Tú", "Shop ơi", seconds=-30 * 3600)
        one = next(one for one in self.look() if one["person"] == "Tú")
        self.assertIn("quá 24 giờ", one["notes"][0])
        with self.assertRaises(PageError):
            self.reply(one, "Dạ em đây ạ.")
        path = self.root / "connectors" / "facebook.json"
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "human_agent_approved": True}), encoding="utf-8")
        self.reply(next(one for one in page_desk.show(self.root)["waiting"] if one["person"] == "Tú"), "Dạ em đây ạ.")
        self.assertEqual([(given["messaging_type"], given["tag"]) for _path, given in self.facebook.sent()], [("MESSAGE_TAG", "HUMAN_AGENT")])

    def test_no_answer_needed(self) -> None:
        page_desk.dismiss(self.root, self.look()[0]["id"])
        self.assertEqual((self.look(), self.facebook.sent()), ([], []))


class LiveTests(PageBase):
    def setUp(self) -> None:
        super().setUp()
        self.connect()

    def test_going_live_needs_real_answers_the_owner_approved(self) -> None:
        self.assertFalse(check_promotion(self.root)["ready"])
        self.go_live()
        self.assertEqual(load_state(self.root).mode, "production")

    def test_practice_does_not_count_once_a_page_is_connected(self) -> None:
        reply_edits.save(self.root, QUESTION, ANSWER)
        version = replies.load(self.root)[0][0].version
        event = {"kind": "send", "lane": "owner", "owner_decision": "approve", "draft_hash": "x", "template_version": version}
        append_event(self.root, {**event, "result": "sent_fake"})
        self.assertFalse(seen_by_owner(self.root, version))
        append_event(self.root, {**event, "result": "sent"})
        self.assertTrue(seen_by_owner(self.root, version))

    def test_only_the_owners_words_for_that_exact_question_go_out_alone(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION)
        self.facebook.write("Bình", "Shop có giao hàng tận nơi không, mình ở quận 7?")
        self.facebook.write("Chi", "Cho mình hoàn tiền")
        waiting = self.look()
        self.assertEqual([(path, given["recipient"]["id"], given["message"]["text"]) for path, given in self.facebook.sent()], [("100/messages", "p-An", ANSWER)])
        self.assertEqual({one["person"] for one in waiting}, {"Bình", "Chi"})
        self.look()
        self.assertEqual(len(self.facebook.sent()), 1)
        self.assertTrue(page_desk.show(self.root)["recent"][0]["auto"])

    def test_not_alone_when_stopped_late_or_when_somebody_was_faster(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION, seconds=-30 * 3600)
        self.look()
        self.facebook.write("Bình", QUESTION, seconds=-5)
        self.facebook.after["t-Bình"] = lambda: self.facebook.write("Bình", "Có nhé", by_page=True)
        self.look()
        (self.root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")
        self.facebook.write("Chi", QUESTION)
        self.look()
        self.assertEqual(self.facebook.sent(), [])

    def test_the_switch_pulled_during_the_last_look_still_stops_it(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION)
        self.facebook.after["t-An"] = lambda: (self.root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")
        self.look()
        self.assertEqual(self.facebook.sent(), [])

    def test_two_looks_at_once_answer_once(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION)
        both = [threading.Thread(target=page_inbox.check, args=(self.root,)) for _ in range(2)]
        for one in both:
            one.start()
        for one in both:
            one.join()
        self.assertEqual(len(self.facebook.sent()), 1)

    def test_a_wrong_answer_ends_it(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION)
        self.look()
        page_desk.judge_wrong(self.root, page_desk.show(self.root)["recent"][0]["id"])
        self.assertEqual(load_state(self.root).mode, "development")
        self.facebook.write("Bình", QUESTION)
        self.look()
        self.assertEqual(len(self.facebook.sent()), 1)

    def test_the_daily_report_counts_real_answers(self) -> None:
        self.go_live()
        self.facebook.write("An", QUESTION)
        self.look()
        text = render_daily_report(self.root)
        self.assertNotIn("giả lập", text)
        self.assertIn("đã kết nối", text)


    def test_a_comment_without_a_name_is_never_answered_alone(self) -> None:
        self.go_live()
        del self.facebook.comment("An", QUESTION)["from"]  # it could be the Page's own
        self.assertEqual(len(self.look()), 1)
        self.assertEqual(self.facebook.sent(), [])

    def test_a_draft_of_another_page_goes_nowhere(self) -> None:
        self.facebook.write("Mai", "Còn hoa ly không shop?")
        self.look()
        self.facebook.pages.append({"id": "200", "name": "Page khác", "access_token": "page-key-2"})
        page.connect(self.root, "user-key", page_id="200")
        (item,) = [one for one in list_items(self.root) if one["id"].startswith("fb-")]
        review = approval_queue.review_item(self.root, item["id"])
        self.assertEqual(page_desk.show(self.root)["waiting"], [])
        with self.assertRaises(PageError) as caught:
            self.reply({"id": item["id"], "seen": review.digest, "body": "Dạ còn ạ."})
        self.assertIn("Page khác", str(caught.exception))
        self.assertEqual(self.facebook.sent(), [])


class PostTests(PageBase):
    def setUp(self) -> None:
        super().setUp()
        self.connect()

    def cli(self, *args: str) -> int:
        with mock.patch("builtins.print"):
            return cli.main(["--root", str(self.root), *args])

    def test_the_owner_posts_what_they_typed(self) -> None:
        page_desk.publish(self.root, "Hoa ly về rồi, 99k một bó", "https://example.com")
        self.assertEqual(self.facebook.sent(), [("100/feed", {"message": "Hoa ly về rồi, 99k một bó", "link": "https://example.com"})])
        for bad in (("", ""), ("a", "javascript:x"), ("x" * 10001, "")):
            with self.assertRaises(PageError):
                page_desk.publish(self.root, *bad)
        self.assertEqual(page_desk.show(self.root)["waiting"], [])

    def test_a_post_that_failed_is_not_kept_twice(self) -> None:
        self.facebook.fail["100/feed"] = (403, {"message": "no", "code": 200})
        with self.assertRaises(PageError):
            page_desk.publish(self.root, "Hoa ly về rồi", "")
        self.assertEqual(page_desk.show(self.root)["waiting"], [])

    def test_the_assistant_can_only_suggest(self) -> None:
        task = tasks.add(self.root, "Viết bài giới thiệu hoa ly")
        self.assertEqual(self.cli("post", "add", task["id"]), 2)
        (tasks.folder(self.root, task["id"]) / "post.md").write_text("Hoa ly giảm giá còn 99.000 đồng", encoding="utf-8")
        self.assertEqual(self.cli("post", "add", task["id"]), 0)
        self.assertEqual(self.facebook.sent(), [])
        (one,) = page_desk.show(self.root)["waiting"]
        self.assertTrue(one["post"])
        self.assertIn("99000", one["notes"][0])  # a price the assistant did not get from the owner's knowledge
        self.reply(one)
        self.assertEqual([given["message"] for _path, given in self.facebook.sent()], ["Hoa ly giảm giá còn 99.000 đồng"])

    def test_the_owners_post_template_is_used_word_for_word(self) -> None:
        mail_templates.save(self.root, "Cuối tuần", "Cuối tuần shop mở cửa cả ngày.", kind="post")
        self.assertEqual(mail_templates.load(self.root), [])
        task = tasks.add(self.root, "Đăng bài cuối tuần")
        self.assertEqual(self.cli("post", "add", task["id"], "--template", mail_templates.load(self.root, "post")[0]["id"]), 0)
        self.assertEqual(page_desk.show(self.root)["waiting"][0]["body"], "Cuối tuần shop mở cửa cả ngày.")

    def test_posts_never_go_out_alone(self) -> None:
        self.go_live()
        (self.root / "state" / "lane_config.json").write_text('{"public_posts_require_owner": false}', encoding="utf-8")
        draft = page_desk._post(self.root, "Hoa mới về", "Viết bài")
        self.assertFalse(attempt_send(self.root, draft).allowed)
        self.assertEqual(self.facebook.sent(), [])


class MetaTests(PageBase):
    def test_which_failures_may_be_tried_again(self) -> None:
        for code, error, refused in (
            (400, LATE, True), (403, {"code": 200, "message": "x"}, True), (400, {"code": 190}, True), (400, {"code": 2, "message": "x"}, False),
            (500, {"code": 100}, False), (400, {"code": 100, "is_transient": True}, False), (0, {}, False),
        ):
            self.facebook.fail["100/feed"] = (code, error)
            with self.assertRaises(MetaError) as caught:
                meta.post("100/feed", KEY, message="x")
            self.assertEqual(caught.exception.refused, refused, (code, error))
        self.facebook.close()
        with self.assertRaises(MetaError) as caught:
            meta.post("100/feed", KEY, message="x")
        self.assertNotIn(KEY, str(caught.exception))
        self.facebook = FakeFacebook()  # so that the clean-up has something to close


class DeskTests(PageBase):
    """The same, through Sổ việc itself."""

    def setUp(self) -> None:
        super().setUp()
        for place, name in ((dashboard.assistant, "set_links"), (dashboard.assistant, "has_links"), (dashboard.webbrowser, "open")):
            patch = mock.patch.object(place, name, return_value=False)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(dashboard.dialogs, "confirm_box", return_value=False)  # no test may open a real window
        self.box = patch.start()
        self.addCleanup(patch.stop)
        self.server = dashboard.Server(self.root, 0)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.talks.closing.set)

    def ask(self, path: str, body: dict | None = None, key: str | None = None) -> tuple[int, dict]:
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request("GET" if body is None else "POST", "/api/" + path, body if body is None else json.dumps(body), {"X-Key": self.server.key if key is None else key})
        answer = connection.getresponse()
        return answer.status, json.loads(answer.read())

    def test_from_connecting_to_an_answer(self) -> None:
        self.assertEqual(self.ask("page", key="wrong")[0], 403)
        self.assertEqual(self.ask("page/connect", {"key": "user-key"}, key="wrong")[0], 403)
        self.assertEqual(self.ask("page")[1]["connected"], False)
        self.assertEqual(self.ask("page/connect", {"key": "wrong"})[0], 400)
        self.assertEqual(self.ask("page/connect", {"key": "user-key", "app": "", "secret": "", "page": ""})[0], 200)
        self.facebook.write("Mai", "Còn hoa ly không shop?", seconds=1)
        for _ in range(60):  # the assistant looks by itself, right after connecting or when asked
            self.ask("page/check", {})
            shown = self.ask("page")[1]
            if shown["waiting"]:
                break
            time.sleep(0.1)
        one = shown["waiting"][0]
        self.assertNotIn(KEY, json.dumps([shown, self.ask("overview")[1], self.ask("activity")[1]]))
        self.assertEqual(self.ask("overview")[1]["page"]["waiting"], 1)
        self.assertEqual(self.ask("page/answer", {"id": one["id"], "seen": one["seen"], "text": "Dạ còn ạ."})[0], 200)
        self.assertEqual(self.ask("overview")[1]["today"]["answered"], 1)
        self.assertEqual(self.ask("page/nothing", {})[0], 400)
        self.assertEqual(self.ask("page/disconnect", {})[0], 200)
        self.assertFalse(self.ask("page")[1]["connected"])

    def test_going_live_needs_the_conditions_and_the_window_of_windows(self) -> None:
        self.ask("page/connect", {"key": "user-key"})
        page.update(self.root, since=isoformat(now() - timedelta(days=9)), minutes=0)
        self.assertEqual(self.ask("page/live-on", {})[0], 400)
        self.box.assert_not_called()
        with mock.patch(f"{__name__}.owner_promote"):
            self.go_live()
        self.ask("page/live-on", {})
        self.box.assert_called_once()
        self.assertEqual(load_state(self.root).mode, "development")
        self.box.return_value = True
        self.assertEqual(self.ask("page/live-on", {})[0], 200)
        self.assertEqual(load_state(self.root).mode, "production")
        self.assertEqual(self.ask("page/live-off", {})[0], 200)
        self.assertEqual(load_state(self.root).mode, "development")


if __name__ == "__main__":
    unittest.main()
