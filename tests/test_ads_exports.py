from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.ads import analyze_csv
from factory.app import Factory
from tests.helpers import make_root

HEAD = "Campaign name,Day,Impressions,Clicks (all),Amount spent (VND)\n"


class AdsExportShapeTests(unittest.TestCase):
    """Shapes built by hand, not copied from a real Ads Manager export."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="on")
        (self.root / "ads").mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def read(self, text: str) -> dict:
        path = self.root / "ads" / "x.csv"
        path.write_text(text, encoding="utf-8")
        return analyze_csv(path)

    def test_clicks_all_and_currency_headers(self) -> None:
        for spend, currency in (
            ("Amount spent (EUR)", "EUR"),
            ("Số tiền đã chi tiêu (VND)", "VND"),
            ("Amount spent", "as_in_csv"),
        ):
            with self.subTest(spend=spend):
                snap = self.read(f"Campaign name,Impressions,Clicks (all),{spend}\nA,100,5,2000\n")
                self.assertEqual(snap["status"], "ok", snap)
                self.assertEqual((snap["spend"], snap["currency"]), (2000, currency))
                self.assertEqual(snap["clicks_column"], "Clicks (all)")

    def test_dong_thousands_separators(self) -> None:
        for raw in ("1.500", '"1,500"', "1500"):
            with self.subTest(raw=raw):
                self.assertEqual(self.read(HEAD + f"A,2026-12-20,100,5,{raw}\n")["spend"], 1500)
        self.assertEqual(self.read(HEAD + "A,2026-12-20,100,5,1.500.000\n")["spend"], 1500000)

    def test_ambiguous_decimal_is_refused_not_guessed(self) -> None:
        head = "Campaign name,Impressions,Clicks,Amount spent (USD)\n"
        self.assertEqual(self.read(head + "A,100,5,1.500\n")["status"], "not read")
        self.assertEqual(self.read(head + 'A,100,5,"1,500.25"\n')["spend"], 1500.25)
        self.assertEqual(self.read(head + "A,100,5,12.34\n")["spend"], 12.34)

    def test_totals_row_is_not_added(self) -> None:
        rows = "A,2026-12-20,100,5,1000\nB,2026-12-20,200,10,3000\n"
        for text in (",,300,15,4000\n" + rows, rows + ",,300,15,4000\n"):
            snap = self.read(HEAD + text)
            self.assertEqual((snap["spend"], snap["impressions"]), (4000, 300))
            self.assertEqual(snap["summary_rows"], 1)

    def test_unlabelled_row_that_is_not_a_total_is_refused(self) -> None:
        snap = self.read(HEAD + "A,2026-12-20,100,5,1000\n,,900,50,9000\n")
        self.assertEqual(snap["status"], "not read")

    def test_file_without_usable_rows_is_not_zero(self) -> None:
        for text in (HEAD, HEAD + "A,2026-12-20,100,,1000\n"):
            with self.subTest(text=text):
                self.assertEqual(self.read(text)["status"], "not read")

    def test_reporting_period_is_kept(self) -> None:
        snap = self.read(
            "Reporting starts,Reporting ends,Campaign name,Impressions,Clicks,Amount spent (VND)\n"
            "2026-12-01,2026-12-20,A,100,5,1000\n"
        )
        self.assertEqual((snap["date_from"], snap["date_to"]), ("2026-12-01", "2026-12-20"))

    def test_bad_file_keeps_last_good_result(self) -> None:
        good, bad = self.root / "ads" / "good.csv", self.root / "ads" / "bad.csv"
        good.write_text(HEAD + "A,2026-12-20,100,5,1000\n", encoding="utf-8")
        bad.write_text("a,b\n1,2\n", encoding="utf-8")
        factory = Factory(self.root)
        report = Path(factory.analyze_ads(good)["report_path"])
        kept = {p: p.read_bytes() for p in (self.root / "state").glob("*") if p.is_file()}
        before = report.read_bytes()
        self.assertEqual(factory.analyze_ads(bad)["status"], "not read")
        self.assertEqual(report.read_bytes(), before)
        for path, content in kept.items():
            self.assertEqual(path.read_bytes(), content, path)

    def test_blank_clicks_do_not_hide_spend(self) -> None:
        snap = self.read(HEAD + "A,2026-12-20,1000,10,100000\nB,2026-12-20,50000,,5000000\nC,2026-12-20,,,\n")
        self.assertEqual((snap["spend"], snap["impressions"], snap["clicks"]), (5100000, 51000, 10))
        self.assertEqual((snap["rows_with_blanks"], snap["rows_skipped"]), (1, 1))

    def test_vietnamese_clicks_all_header(self) -> None:
        snap = self.read("Tên chiến dịch,Lượt hiển thị,Lượt click (tất cả),Số tiền đã chi tiêu (VND)\nA,100,5,2000\n")
        self.assertEqual((snap["status"], snap["clicks"]), ("ok", 5))

    def test_decimal_comma_below_one(self) -> None:
        head = "Campaign name,Impressions,Clicks,Amount spent (USD)\n"
        self.assertEqual(self.read(head + 'A,100,5,"0,500"\n')["spend"], 0.5)


if __name__ == "__main__":
    unittest.main()
