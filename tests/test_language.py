from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory import learning
from factory.app import Factory
from factory.doctor import run_doctor
from factory.language import load_corrections, load_style
from factory.paths import REPO_ROOT, WORK
from tests.helpers import make_root, saved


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

    def test_correction_that_keeps_the_price_is_recorded(self) -> None:
        before = "Câu mẫu, gói tư vấn cơ bản giá 200.000 đồng. Kết mẫu."
        after = "Câu chủ duyệt, gói tư vấn cơ bản giá 200.000 đồng. Kết chủ duyệt."
        Factory(self.root).language_correct(before=before, after=after, actor="owner")
        self.assertEqual([(one["before"], one["after"]) for one in load_corrections(self.root)], [(before, after)])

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

    def test_style_learned_from_old_messages_is_saved_where_every_conversation_reads_it(self) -> None:
        skill = (REPO_ROOT / ".claude" / "skills" / "language" / "SKILL.md").read_text(encoding="utf-8")
        examples = [line.strip() for line in skill.splitlines() if learning.FACT_RE.match(line.strip())]
        self.assertEqual(len(examples), 2)
        folder = learning.begin(self.root)
        with (folder / "voice.md").open("a", encoding="utf-8") as handle:
            handle.write("\n".join([*examples, "- Hay viết “dạ” [nguồn: chủ, tin nhắn đã dán, 12/2026]"]) + "\n")
        saved_to = self.root / WORK / "voice.md"
        with self.assertRaisesRegex(ValueError, "guidelines.md"):
            learning.accept(self.root)
        self.assertFalse(saved_to.exists())
        (folder / "guidelines.md").write_text("# Hướng dẫn\n", encoding="utf-8")
        learning.accept(self.root)
        self.assertEqual([one["kind"] for one in learning.read_lines(saved_to)], ["fact"] * 3)
        self.assertIn(f"@{WORK}/voice.md", (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_damaged_style_file_blocks_replies_and_is_not_overwritten(self) -> None:
        path = self.root / "language" / "style.json"
        factory, item = Factory(self.root), saved(self.root)
        for content in (b'{"forbidden_words": ["re"', b"[]", b'{"forbidden_words": "re"}', "{}".encode("utf-16")):
            with self.subTest(content=content):
                path.write_bytes(content)
                gate = factory.check(item)["A4"]
                self.assertFalse(gate["passed"])
                self.assertIn("style.json", gate["reason"])
                self.assertTrue(any("style.json" in line for line in run_doctor(self.root, [])["problems"]))
                for change in (
                    lambda: factory.language_set(tone="ấm áp"),
                    lambda: factory.language_add("forbidden_words", "x"),
                    lambda: factory.language_correct(before="Một câu", after="Hai câu"),
                ):
                    with self.assertRaises(ValueError):
                        change()
                self.assertEqual(path.read_bytes(), content)
        self.assertEqual((self.root / "language" / "corrections.jsonl").read_text(encoding="utf-8"), "")
        path.unlink()
        self.assertTrue(factory.check(item)["A4"]["passed"])


if __name__ == "__main__":
    unittest.main()
