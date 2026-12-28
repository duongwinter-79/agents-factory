from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.language import apply_style, load_style
from factory.paths import REPO_ROOT
from tests.helpers import faq, make_root


class LanguageSkillTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="on")
        (self.root / "language").mkdir()
        (self.root / "language" / "style.json").write_text(
            (REPO_ROOT / "samples" / "language" / "style.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.root / "language" / "corrections.jsonl").write_text("", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_industry_starts_unset(self) -> None:
        style = load_style(self.root)
        self.assertIsNone(style.get("industry"))
        self.assertIsNone(style.get("audience"))
        self.assertIsNone(style.get("tone"))
        self.assertEqual(style.get("approved_phrasing"), [])
        self.assertTrue(style.get("sample"))
        report = Factory(self.root).language_report()
        self.assertIn("không bịa", report)
        self.assertIn("hỏi chủ hiện tại", report.lower())
        self.assertIn("language/style.json", report)
        skill = (REPO_ROOT / ".claude" / "skills" / "language" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("Tran Duong", skill)
        self.assertIn("chủ hiện tại", skill)

    def test_owner_can_set_industry_and_audience(self) -> None:
        Factory(self.root).language_set(
            actor="owner",
            industry="dịch vụ chủ nêu",
            audience="khách chủ nêu",
        )
        style = load_style(self.root)
        self.assertEqual(style["industry"], "dịch vụ chủ nêu")
        self.assertEqual(style["audience"], "khách chủ nêu")

    def test_agent_cannot_record_correction(self) -> None:
        with self.assertRaises(PermissionError):
            Factory(self.root).language_correct(
                before="Câu mẫu trước.",
                after="Câu chủ sửa.",
                actor="agent",
            )

    def test_correction_is_reused_without_changing_price(self) -> None:
        before = "Câu mẫu, gói tư vấn cơ bản giá 200.000 đồng. Kết mẫu."
        after = "Câu chủ duyệt, gói tư vấn cơ bản giá 200.000 đồng. Kết chủ duyệt."
        Factory(self.root).language_correct(before=before, after=after, actor="owner")
        later = apply_style(self.root, before)
        self.assertEqual(later, after)
        self.assertIn("200.000 đồng", later)

    def test_correction_that_changes_price_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            Factory(self.root).language_correct(
                before="Câu mẫu, gói tư vấn cơ bản giá 200.000 đồng. Kết mẫu.",
                after="Câu mẫu, gói tư vấn cơ bản giá 250.000 đồng. Kết mẫu.",
                actor="owner",
            )
        prices = (self.root / "knowledge" / "prices.md").read_text(encoding="utf-8")
        self.assertIn("200.000 đồng", prices)
        self.assertNotIn("250.000 đồng", prices)

    def test_facebook_draft_applies_owner_correction(self) -> None:
        inbox = self.root / "samples" / "inbox"
        inbox.mkdir(parents=True)
        paste = inbox / "facebook-hours.txt"
        paste.write_text(
            (REPO_ROOT / "samples" / "inbox" / "facebook-hours.txt").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        original = Factory(self.root).facebook_draft(paste)
        corrected = original["body"].replace("Chào bạn", "Mở đầu chủ duyệt").replace(
            "Cảm ơn bạn", "Kết chủ duyệt"
        )
        Factory(self.root).language_correct(
            before=original["body"],
            after=corrected,
            actor="owner",
            draft_id=original["id"],
        )
        later = Factory(self.root).facebook_draft(paste)
        self.assertEqual(later["body"], corrected)
        self.assertIn("08:00–17:00", later["body"])

    def test_damaged_style_file_blocks_replies_and_is_not_overwritten(self) -> None:
        path = self.root / "language" / "style.json"
        factory = Factory(self.root)
        for content in (b'{"forbidden_words": ["re"', b"[]", b'{"forbidden_words": "re"}', "{}".encode("utf-16")):
            with self.subTest(content=content):
                path.write_bytes(content)
                gate = factory.check(faq(self.root))["A4"]
                self.assertFalse(gate["passed"])
                self.assertIn("style.json", gate["reason"])
                self.assertTrue(any("style.json" in line for line in factory.doctor()["missing"]))
                for change in (
                    lambda: factory.language_set(tone="ấm áp"),
                    lambda: factory.language_add("forbidden_words", "x"),
                    lambda: factory.language_correct(before="Một câu", after="Hai câu"),
                    lambda: factory.init_local(interactive=False, tone="ấm áp"),
                ):
                    with self.assertRaises(ValueError):
                        change()
                self.assertEqual(path.read_bytes(), content)
        self.assertEqual((self.root / "language" / "corrections.jsonl").read_text(encoding="utf-8"), "")
        path.unlink()
        self.assertTrue(factory.check(faq(self.root))["A4"]["passed"])

    def test_correction_is_not_applied_once_it_would_change_a_fact(self) -> None:
        (self.root / "knowledge" / "prices.md").write_text("- Gói A: 300.000 đồng\n", encoding="utf-8")
        Factory(self.root).language_correct(before="giá 200.000 đồng", after="giá chỉ 200.000 đồng")
        (self.root / "language" / "corrections.jsonl").write_text(
            '{"before": "300.000 đồng", "after": "250.000 đồng"}\n', encoding="utf-8"
        )
        self.assertEqual(apply_style(self.root, "Gói A: 300.000 đồng"), "Gói A: 300.000 đồng")


if __name__ == "__main__":
    unittest.main()
