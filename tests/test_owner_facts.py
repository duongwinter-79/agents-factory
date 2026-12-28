"""The owner's fact files: never overwritten by a report, read as Notepad saves them, never the example shop's."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.facts import FACT_FILES, render_faq
from factory.gmail import capture, draft_captured
from factory.paths import REPO_ROOT
from factory.setup import confirm_gmail_mailbox
from tests.helpers import draft, faq, make_root
from tests.test_gmail import SHOP, call

BOM = b"\xef\xbb\xbf"


class OwnerFactsCase(unittest.TestCase):
    sample_facts = False

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = make_root(Path(tmp.name), kill="off", sample_facts=self.sample_facts)
        self.factory = Factory(self.root)

    def path(self, relative: str) -> Path:
        return self.root / "knowledge" / relative


class ReportDateTests(OwnerFactsCase):
    def test_date_cannot_name_another_file(self) -> None:
        before = self.path("prices.md").read_bytes()
        files = sorted(self.root.rglob("*"))
        for day in ("../../knowledge/prices", "/tmp/x", "", "20261228", "2026-02-30", "2026-12-28/x"):
            for extra in ([], ["--from-samples"]):
                with self.subTest(day=day, extra=extra):
                    done = subprocess.run(
                        [sys.executable, "-m", "factory", "--root", str(self.root), "report", *extra, "--date", day],
                        cwd=REPO_ROOT, capture_output=True, check=False,
                    )
                    self.assertEqual(done.returncode, 2, done.stderr)
                    self.assertIn("NĂM-THÁNG-NGÀY", done.stdout.decode("utf-8"))
        self.assertEqual(self.path("prices.md").read_bytes(), before)
        self.assertEqual(sorted(self.root.rglob("*")), files)

    def test_plain_date_works(self) -> None:
        self.assertEqual(self.factory.report("2026-12-28").name, "2026-12-28.md")


class ByteOrderMarkTests(OwnerFactsCase):
    def test_first_price_is_kept(self) -> None:
        self.path("prices.md").write_bytes(BOM + "- Gói A: 200.000 đồng\n- Gói B: 500.000 đồng\n".encode())
        body = render_faq(self.root, "faq_price").body
        self.assertIn("Gói A: 200.000 đồng; Gói B: 500.000 đồng", body)

    def test_template_heading_is_not_sent(self) -> None:
        template = self.path("templates/faq-hours.md")
        expected = render_faq(self.root, "faq_hours").body
        template.write_bytes(BOM + template.read_bytes())
        self.assertEqual(render_faq(self.root, "faq_hours").body, expected)

    def test_forbidden_words_still_apply(self) -> None:
        (self.root / "language").mkdir()
        style = json.dumps({"forbidden_words": ["quan tâm"]}, ensure_ascii=False).encode()
        policy = "Cấm: quan tâm\n".encode()
        for target, content in ((self.root / "language" / "style.json", style), (self.path("policies.md"), policy)):
            with self.subTest(target=target.name):
                target.write_bytes(BOM + content)
                self.assertFalse(self.factory.check(faq(self.root))["A4"]["passed"])
                target.unlink()


class SampleFactsTests(OwnerFactsCase):
    sample_facts = True

    def test_example_shop_is_never_quoted(self) -> None:
        for kind in ("faq_hours", "faq_price", "faq_address"):
            reply = render_faq(self.root, kind)
            self.assertEqual(reply.body, "")
            self.assertIn("cửa hàng mẫu", reply.problem)
        fact = "Thứ Bảy: 08:00–12:00"
        for sources, source in ((["knowledge/hours.md"], "knowledge/hours.md"), (["hours.md"], "hours.md"), ([], "hours.md")):
            item = draft(sources=sources, claims=[{"text": fact, "source": source}])
            self.assertIn("cửa hàng mẫu", self.factory.check(item)["A1"]["reason"])

    def test_mail_is_drafted_once_the_facts_are_real(self) -> None:
        confirm_gmail_mailbox(self.root, SHOP)
        capture(self.root, call())
        result = draft_captured(self.root)
        self.assertEqual(result["drafted"], [])
        self.assertIn("knowledge/hours.md", result["skipped"][0]["reason"])
        self.path("hours.md").write_text("# Giờ\n\n- Mỗi ngày: 09:00–18:00\n", encoding="utf-8")
        drafted = draft_captured(self.root)["drafted"][0]
        saved = json.loads((self.root / "drafts" / f"{drafted['id']}.json").read_text(encoding="utf-8"))
        self.assertIn("09:00–18:00", saved["body"])

    def test_same_facts_are_accepted_once_the_owner_unmarks_them(self) -> None:
        path = self.path("hours.md")
        path.write_text(path.read_text(encoding="utf-8").replace("mẫu", ""), encoding="utf-8")
        self.assertIsNone(render_faq(self.root, "faq_hours").problem)

    def test_resaving_the_sample_in_notepad_does_not_make_it_real(self) -> None:
        path = self.path("hours.md")
        path.write_bytes(BOM + path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertIsNotNone(render_faq(self.root, "faq_hours").problem)

    def test_setup_and_doctor_name_the_files(self) -> None:
        report = self.factory.init_report(self.factory.init_local(interactive=False))
        doctor = "\n".join(self.factory.doctor()["missing"])
        for relative in FACT_FILES:
            self.assertIn(relative, report)
            self.assertIn(relative, doctor)


if __name__ == "__main__":
    unittest.main()
