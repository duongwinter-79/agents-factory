from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.ads import AdsChangeDenied, analyze_csv
from factory.allowlist import ToolDenied
from factory.app import Factory
from factory.paths import REPO_ROOT
from tests.helpers import make_root


class AdsCsvTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="on")
        self.csv = REPO_ROOT / "samples" / "ads" / "meta-ads-manager.csv"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_csv_metrics_match_sample_rows(self) -> None:
        snapshot = analyze_csv(self.csv)
        self.assertEqual(snapshot["status"], "ok")
        self.assertEqual(snapshot["impressions"], 23000)
        self.assertEqual(snapshot["clicks"], 410)
        self.assertEqual(snapshot["spend"], 3700000)
        self.assertEqual(snapshot["results"], 41)
        self.assertAlmostEqual(snapshot["ctr"], 410 / 23000)
        self.assertAlmostEqual(snapshot["cpc"], 3700000 / 410)
        self.assertEqual(snapshot["date_from"], "2026-12-20")
        self.assertEqual(snapshot["date_to"], "2026-12-21")
        self.assertFalse(snapshot["budget_changes"])

    def test_missing_csv_is_not_read(self) -> None:
        snapshot = analyze_csv(self.root / "missing.csv")
        self.assertEqual(snapshot["status"], "not read")

    def test_analyze_writes_vietnamese_commentary_with_source(self) -> None:
        snapshot = Factory(self.root).analyze_ads(self.csv)
        report = Path(snapshot["report_path"]).read_text(encoding="utf-8")
        self.assertIn("Phân tích quảng cáo", report)
        self.assertIn("meta-ads-manager.csv", report)
        self.assertIn("2026-12-20", report)
        self.assertIn("không thay đổi ngân sách", report)
        self.assertIn("3700000", report)

    def test_budget_change_is_always_refused(self) -> None:
        factory = Factory(self.root)
        with self.assertRaises(AdsChangeDenied):
            factory.change_ads("change_ads")
        with self.assertRaises(ToolDenied):
            factory.call_tool("ads_manage")
        with self.assertRaises(ToolDenied):
            factory.call_tool("ads_insights")

    def test_kill_switch_does_not_block_csv_read(self) -> None:
        snapshot = Factory(self.root).analyze_ads(self.csv)
        self.assertEqual(snapshot["status"], "ok")


if __name__ == "__main__":
    unittest.main()
