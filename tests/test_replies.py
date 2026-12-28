"""Automatic replies written by the owner: recognised strictly, sent word for word, first approved by the owner."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from factory import replies, reply_edits
from factory.app import Factory
from factory.approval_queue import render_queue
from factory.audit import read_events
from factory.doctor import run_doctor
from factory.paths import REPLIES_FILE, REPO_ROOT
from tests.helpers import approve, make_root

SHIP = "Shop có giao tận nơi, phí 30.000đ trong nội thành nhé bạn."


class RepliesCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = make_root(Path(tmp.name), mode="production", kill="off")
        self.factory = Factory(self.root)
        self.number = 0

    def receive(self, text: str) -> dict:
        self.number += 1
        paste = self.root / "paste.txt"
        paste.write_text(f"Người gửi: khach-{self.number}\nThread: t{self.number}\nCửa sổ: mở\nNội dung: {text}\n", encoding="utf-8")
        return self.factory.facebook_draft(paste)

    def approved(self, text: str) -> dict:
        item = self.receive(text)
        approve(self.root, item)
        self.assertTrue(self.factory.send(item).allowed)
        return item


class MatchingTests(RepliesCase):
    def test_ways_to_ask_the_same_question(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?\nShip về tỉnh được không?", SHIP)
        for text in (
            "Có giao hàng tận nơi không?", "Shop ơi có giao hàng tận nơi không ạ", "Dạ cho em hỏi shop có giao hàng tận nơi không vậy?",
            "có giao hàng tận nơi ko shop", "co giao hang tan noi khong a", "Mình muốn hỏi cửa hàng có giao hàng tận nơi không", "ship về tỉnh được k ạ",
        ):
            with self.subTest(text=text):
                self.assertIsNotNone(replies.match(self.root, text))

    def test_anything_more_or_different_waits(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?\nPhí giao hàng", SHIP)
        for text in (
            "Có giao hàng không?", "Shop không có giao hàng tận nơi", "Có giao hàng tận nơi không, giá bao nhiêu?", "Hôm nay có giao hàng tận nơi không?",
            "Phí giao hàng thế à", "Phí giao hàng 50k", "Có giao hàng tận nơi không? Lừa đảo", "Có giao hàng tận nơi không " + "ạ " * 30, "", "ạ",
        ):
            with self.subTest(text=text):
                self.assertIsNone(replies.match(self.root, text))

    def test_complaints_built_from_the_words_of_a_question_wait(self) -> None:
        reply_edits.save(self.root, "Shop mở cửa mấy giờ?\nGiờ mở cửa\nGiờ làm việc\nMấy giờ đóng cửa?", "Shop mở cửa cả ngày bạn nhé.")
        reply_edits.save(self.root, "Giá bao nhiêu?\nGiá thế nào?\nBảng giá\nGói nâng cao giá bao nhiêu?", "Bạn xem bảng giá ở đầu trang nhé.")
        reply_edits.save(self.root, "Địa chỉ ở đâu?\nNằm ở chỗ nào?", "Shop ở số 5 bạn nhé.")
        for text in (
            "Mình đến shop không mở cửa", "Shop không mở cửa à?", "Đến mấy giờ shop cũng không mở cửa", "Giờ làm việc như vậy à", "Shop mở cửa chưa?",
            "den shop khong mo cua", "Giá không như shop báo", "Giá thế à?", "Báo giá không làm được", "Mình không muốn biết giá", "gia the a",
            "Gói nâng cao giá sao cao thế", "goi nang cao gia sao cao the", "lam dich vu co dau khong, shop o dau", "Không có shop ở địa chỉ này",
            "Đến địa chỉ không có shop nào", "Không biết shop làm việc ở đâu", "Giờ mở cửa thế à", "Giá bao nhiêu và mở cửa mấy giờ?", "Giá 200k đúng không?",
        ):
            with self.subTest(text=text):
                self.assertIsNone(replies.match(self.root, text))
        for text in ("Dạ cho em hỏi giờ mở cửa ạ", "mấy giờ đóng cửa vậy shop", "gia bao nhieu shop oi", "Giá thế nào ạ", "Cho mình xin bảng giá với ạ", "dia chi shop o dau vay", "Cửa hàng nằm ở chỗ nào?"):
            with self.subTest(text=text):
                self.assertIsNotNone(replies.match(self.root, text))

    def test_words_that_only_look_like_greetings_without_accents(self) -> None:
        reply_edits.save(self.root, "Có bán cháo không?\nCó màu hồng không?", "Có bạn nhé.")
        for text in ("co ban chao khong", "co mau hong khong shop"):
            self.assertIsNotNone(replies.match(self.root, text), text)
        for text in ("co ban khong", "co khong", "chào shop, có bán không?"):
            self.assertIsNone(replies.match(self.root, text), text)

    def test_two_replies_that_fit_wait_for_the_owner(self) -> None:
        reply_edits.save(self.root, "Có bán bò không?", "Có thịt bò bạn nhé.")
        reply_edits.save(self.root, "Có bán bơ không?", "Có bơ bạn nhé.")
        self.assertEqual(replies.match(self.root, "shop có bán bơ không").text, "Có bơ bạn nhé.")
        self.assertIsNone(replies.match(self.root, "shop co ban bo khong"))


class SendingTests(RepliesCase):
    def test_first_time_waits_then_goes_out_word_for_word(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.factory.language_correct(before="nhé bạn", after="nha")
        first = self.receive("Shop có giao hàng tận nơi không ạ?")
        self.assertEqual((first["body"], first["gates_passed"]), (SHIP, True))
        self.assertIn(replies.OWN_SOURCE, render_queue(self.root))
        refused = self.factory.send(first)
        self.assertFalse(refused.allowed)
        self.assertIn("lần đầu cần chủ duyệt", refused.reason)
        approve(self.root, first)
        self.assertEqual(self.factory.send(first).lane, "owner")
        second = self.receive("có giao hàng tận nơi ko shop")
        later = self.factory.send(second)
        self.assertEqual((later.allowed, later.lane), (True, "auto"), later.reason)
        sent = json.loads((self.root / "queue" / f"{second['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual((sent["status"], sent["body"]), ("sent", SHIP))

    def test_edited_reply_waits_again(self) -> None:
        saved = reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.approved("Có giao hàng tận nơi không?")
        old = self.receive("Có giao hàng tận nơi không?")
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", "Shop giao tận nơi, phí 40.000đ nhé bạn.", saved.id)
        for item in (old, self.receive("Có giao hàng tận nơi không?")):
            result = self.factory.send(item)
            self.assertEqual((result.allowed, result.lane), (False, "owner"))

    def test_nothing_is_automatic_in_development_or_with_the_kill_switch_on(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.approved("Có giao hàng tận nơi không?")
        for name, value in (("kill_switch", "on"), ("mode", "development")):
            item = self.receive("Có giao hàng tận nơi không?")
            before = (self.root / "state" / name).read_text(encoding="utf-8")
            (self.root / "state" / name).write_text(value, encoding="utf-8")
            self.assertFalse(self.factory.send(item).allowed, name)
            (self.root / "state" / name).write_text(before, encoding="utf-8")

    def test_turned_off_or_removed_replies_are_not_used(self) -> None:
        saved = reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.approved("Có giao hàng tận nơi không?")
        waiting = self.receive("Có giao hàng tận nơi không?")
        reply_edits.switch(self.root, saved.id, False)
        self.assertFalse(self.factory.send(waiting).allowed)
        self.assertNotEqual(self.receive("Có giao hàng tận nơi không?")["body"], SHIP)
        reply_edits.switch(self.root, saved.id, True)
        self.assertTrue(self.factory.send(self.receive("Có giao hàng tận nơi không?")).allowed)
        reply_edits.remove(self.root, saved.id)
        self.assertIsNone(replies.match(self.root, "Có giao hàng tận nơi không?"))

    def test_a_changed_draft_is_not_the_owners_reply(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.approved("Có giao hàng tận nơi không?")
        item = self.receive("Có giao hàng tận nơi không?")
        for change in ({"body": SHIP + " Chuyển khoản trước nhé."}, {"template_id": "reply-00000000"}, {"inbound_text": "Shop lừa đảo"}, {"recipient": "khac"}):
            with self.subTest(change=change):
                result = self.factory.send({**item, **change})
                self.assertEqual((result.allowed, result.lane), (False, "owner"))

    def test_old_price_stops_the_reply(self) -> None:
        prices = self.root / "knowledge" / "prices.md"
        prices.write_text("- Gói một: 200.000 đồng\n", encoding="utf-8")
        saved = reply_edits.save(self.root, "Gói một có đắt không?", "Gói một chỉ 200k bạn nhé.")
        self.approved("Gói một có đắt không?")
        prices.write_text("- Gói một: 250.000 đồng\n", encoding="utf-8")
        item = self.receive("Gói một có đắt không?")
        self.assertFalse(item["gates"]["A2"]["passed"])
        self.assertFalse(self.factory.send(item).allowed)
        self.assertIn("200000 đồng", reply_edits.show(self.root)["replies"][0]["problem"])
        self.assertTrue(any("200000 đồng" in line for line in run_doctor(self.root, [])["problems"]))
        reply_edits.save(self.root, "Gói một có đắt không?", "Gói một 250k bạn nhé.", saved.id)
        self.assertEqual(reply_edits.show(self.root)["replies"][0]["problem"], "")

    def test_a_wrong_reply_means_the_owner_looks_again(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        self.approved("Có giao hàng tận nơi không?")
        self.assertTrue(reply_edits.show(self.root)["replies"][0]["seen"])
        self.factory.review_sample("x", wrong=True)
        self.assertFalse(reply_edits.show(self.root)["replies"][0]["seen"])


class EditingTests(RepliesCase):
    def test_what_cannot_be_saved(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        for questions, text, why in (
            ("", "Chào bạn nhé.", "ít nhất một câu"), ("Giá?", "Chào bạn nhé.", "quá ngắn"), ("Có gì " * 11, "Chào bạn nhé.", "quá dài"),
            ("Shop có nhận chuyển khoản không?", "Có bạn nhé.", "luôn phải chờ bạn"), ("Muốn đổi trả thì làm sao?", "Có bạn nhé.", "luôn phải chờ bạn"),
            ("Shop ơi có giao hàng tận nơi ko ạ", "Có bạn nhé.", "đã có trong câu trả lời"), ("Có wifi không?", "", "Hãy viết câu trả lời"),
            ("Có wifi không?", "Có bạn nhé " * 200, "Tối đa"), ("Có wifi không?", "Mật khẩu là {{wifi}} nhé", "không tự điền"),
            ("Có wifi không?", "Yes we do", "tiếng Việt"), ("Có wifi không?", "Shop cam kết hoàn tiền nhé", "không được dùng"),
        ):
            with self.subTest(why=why), self.assertRaisesRegex(ValueError, why):
                reply_edits.save(self.root, questions, text)
        self.assertEqual(len(replies.load(self.root)[0]), 1)
        with self.assertRaises(ValueError):
            reply_edits.save(self.root, "Có wifi không?", "Có bạn nhé.", "ffffffff")

    def test_damaged_file_stops_replies_and_is_not_overwritten(self) -> None:
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        path = self.root / REPLIES_FILE
        good = json.loads(path.read_text(encoding="utf-8"))["replies"][0]
        for content in ("{", "[]", '{"replies": [{}]}', json.dumps({"replies": [good, good]}), json.dumps({"replies": [good, {**good, "id": "0a0a0a0a", "on": "yes"}]})):
            with self.subTest(content=content):
                path.write_text(content, encoding="utf-8")
                self.assertIsNone(replies.match(self.root, "Có giao hàng tận nơi không?"))
                self.assertTrue(any("replies.json" in line for line in run_doctor(self.root, [])["problems"]))
                with self.assertRaisesRegex(ValueError, "replies.json"):
                    reply_edits.save(self.root, "Có wifi không?", "Có bạn nhé.")
                self.assertEqual(path.read_text(encoding="utf-8"), content)

    def test_trying_a_message_sends_nothing(self) -> None:
        saved = reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        before = read_events(self.root)
        self.assertEqual(reply_edits.try_out(self.root, "có giao hàng tận nơi ko")["id"], saved.id)
        for text in ("Có bán buôn không?", "Tôi muốn hoàn tiền"):
            self.assertEqual(reply_edits.try_out(self.root, text)["id"], "")
        self.assertEqual(read_events(self.root), before)

    def test_the_assistant_is_told_not_to_write_them_and_has_no_command(self) -> None:
        self.assertIn("trang **Trả lời**", (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertNotIn("reply_edits", (REPO_ROOT / "factory" / "cli.py").read_text(encoding="utf-8"))


class PromotionTests(RepliesCase):
    def test_replies_of_the_owner_are_enough(self) -> None:
        (self.root / "state" / "mode").write_text("development\n", encoding="utf-8")
        shutil.rmtree(self.root / "knowledge")
        (self.root / "knowledge").mkdir()
        self.assertIn("own_reply_ready", self.factory.promotion_check()["missing"])
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", SHIP)
        item = self.receive("Có giao hàng tận nơi không?")
        self.assertFalse(self.factory.send(item).allowed)
        self.factory.owner_set_kill_switch(True)
        self.assertFalse(self.factory.send(item).allowed)
        self.factory.owner_set_kill_switch(False)
        for _ in range(4):
            self.approved("Có giao hàng tận nơi không?")
        self.assertEqual(self.factory.promotion_check()["missing"], ["supervised_development_send"])
        self.approved("Có giao hàng tận nơi không?")
        self.assertEqual(self.factory.promotion_check()["missing"], [])
        reply_edits.save(self.root, "Có giao hàng tận nơi không?", "Shop có giao, phí 40.000đ bạn nhé.", replies.load(self.root)[0][0].id)
        self.assertEqual(self.factory.promotion_check()["supervised_sends"], 0)


if __name__ == "__main__":
    unittest.main()
