from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from factory.ads import AdsChangeDenied
from factory.allowlist import ToolDenied
from factory.app import Factory
from factory.cli import main
from factory.paths import REPO_ROOT
from tests.helpers import make_root


SAMPLE_CSV = REPO_ROOT / "samples" / "ads" / "meta-ads-manager.csv"


class OwnerAdsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), mode="development", kill="on")
        (self.root / "ads").mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_csv_writes_vietnamese_report_owner_can_open(self) -> None:
        shutil.copy(SAMPLE_CSV, self.root / "ads" / "so-lieu.csv")
        code, text = Factory(self.root).owner_ads()
        self.assertEqual(code, 0, text)
        self.assertIn("Phân tích quảng cáo", text)
        self.assertIn("không thay đổi ngân sách", text)
        self.assertIn("reports/ads/", text)
        reports = list((self.root / "reports" / "ads").glob("*.md"))
        self.assertTrue(reports)
        report = reports[0].read_text(encoding="utf-8")
        self.assertIn("3700000", report)
        self.assertIn("không thay đổi ngân sách", report)

    def test_missing_csv_tells_owner_in_vietnamese(self) -> None:
        code, text = Factory(self.root).owner_ads()
        self.assertEqual(code, 2)
        self.assertIn("ads/", text)
        self.assertIn("CSV", text)
        self.assertIn("không thay đổi ngân sách", text.lower())
        self.assertNotIn("Traceback", text)

    def test_wrong_format_tells_owner_what_to_fix(self) -> None:
        (self.root / "ads" / "sai.csv").write_text("cot-a,cot-b\n1,2\n", encoding="utf-8")
        code, text = Factory(self.root).owner_ads("sai.csv")
        self.assertEqual(code, 2)
        self.assertIn("Impressions", text)
        self.assertIn("Clicks", text)
        self.assertIn("CSV", text)

    def test_excel_file_asks_for_csv(self) -> None:
        (self.root / "ads" / "bang.xlsx").write_text("not csv", encoding="utf-8")
        code, text = Factory(self.root).owner_ads("bang.xlsx")
        self.assertEqual(code, 2)
        self.assertIn("CSV", text)
        self.assertIn("Excel", text)

    def test_named_missing_file_is_plain_vietnamese(self) -> None:
        code, text = Factory(self.root).owner_ads("khong-co.csv")
        self.assertEqual(code, 2)
        self.assertIn("Không tìm thấy file", text)
        self.assertIn("ads/", text)

    def test_analysis_does_not_change_budget_or_need_live_token(self) -> None:
        shutil.copy(SAMPLE_CSV, self.root / "ads" / "so-lieu.csv")
        factory = Factory(self.root)
        code, text = factory.owner_ads()
        self.assertEqual(code, 0, text)
        self.assertIn("không cần token", text)
        with self.assertRaises(AdsChangeDenied):
            factory.change_ads("change_ads")
        with self.assertRaises(ToolDenied):
            factory.call_tool("ads_insights")
        with self.assertRaises(ToolDenied):
            factory.call_tool("ads_manage")

    def test_cli_ads_csv_prints_vietnamese(self) -> None:
        shutil.copy(SAMPLE_CSV, self.root / "ads" / "so-lieu.csv")
        code = main(["--root", str(self.root), "ads-csv"])
        self.assertEqual(code, 0)
        self.assertTrue(any((self.root / "reports" / "ads").glob("*.md")))

    def test_owner_csv_files_are_gitignored(self) -> None:
        completed = subprocess.run(
            ["git", "check-ignore", "-q", "ads/so-lieu-that.csv"],
            cwd=REPO_ROOT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0)
        readme_ignored = subprocess.run(
            ["git", "check-ignore", "-q", "ads/README.md"],
            cwd=REPO_ROOT,
            check=False,
        )
        self.assertNotEqual(readme_ignored.returncode, 0)
        self.assertTrue((REPO_ROOT / "ads" / "README.md").is_file())
        tracked = subprocess.run(
            ["git", "ls-files", "samples/ads/meta-ads-manager.csv"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("samples/ads/meta-ads-manager.csv", tracked.stdout)

    def test_ads_scripts_exist(self) -> None:
        for name in ("ads-csv", "ads-csv.cmd"):
            self.assertTrue((REPO_ROOT / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
