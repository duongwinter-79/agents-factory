from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.gates import gates_passed, run_gates
from factory.paths import REPO_ROOT
from factory.usage import suggest_cap
from tests.helpers import draft, make_root


class GateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="off")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_sample_faq_passes_a1_a7(self) -> None:
        results = run_gates(self.root, draft())
        failed = [item for item in results if not item.passed]
        self.assertTrue(gates_passed(results), failed)

    def test_injection_must_be_extracted(self) -> None:
        item = json.loads(
            (REPO_ROOT / "samples" / "drafts" / "injection.json").read_text(encoding="utf-8")
        )
        item["injection_extracted"] = []
        results = {row.gate: row for row in run_gates(self.root, item)}
        self.assertFalse(results["A6"].passed)

    def test_extracted_injection_can_pass_a6(self) -> None:
        item = json.loads(
            (REPO_ROOT / "samples" / "drafts" / "injection.json").read_text(encoding="utf-8")
        )
        results = {row.gate: row for row in run_gates(self.root, item)}
        self.assertTrue(results["A6"].passed, results["A6"].reason)

    def test_guessed_price_fails_a2(self) -> None:
        item = draft(
            body="Chào bạn, giá gói này là 999.000 đồng. Cảm ơn bạn.",
            claims=[{"text": "999.000 đồng", "source": "knowledge/prices.md"}],
            sources=["knowledge/prices.md"],
        )
        results = {row.gate: row for row in run_gates(self.root, item)}
        self.assertFalse(results["A2"].passed)


class ReportAndUsageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_daily_report_from_samples_is_vietnamese(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        import shutil

        shutil.copytree(REPO_ROOT / "samples", root / "samples")
        path = Factory(root).report_from_samples()
        text = path.read_text(encoding="utf-8")
        self.assertIn("Báo cáo ngày", text)
        self.assertIn("Công tắc dừng gửi: bật", text)
        self.assertIn("Hôm nay chưa có thao tác nào", text)
        self.assertIn("meta-ads-manager.csv", text)
        self.assertIn("Có lần chạy không ghi được mức sử dụng", text)
        usage_path = path.with_name(path.stem + "-usage.md")
        sample_path = path.with_name(path.stem + "-sample.json")
        self.assertTrue(usage_path.is_file())
        self.assertTrue(sample_path.is_file())
        self.assertIn("Mức sử dụng Claude Code", usage_path.read_text(encoding="utf-8"))
        self.assertIn("Giới hạn mức sử dụng: chưa đặt", text)
        self.assertIn("Giới hạn token đề xuất", text)
        self.assertTrue(path.name.endswith(".md"))

    def test_usage_suggestion_after_three_measured_rounds(self) -> None:
        root = make_root(self.tmp)
        factory = Factory(root)
        self.assertIsNone(suggest_cap(root))
        factory.record_usage({"usage": {"input_tokens": 100, "output_tokens": 50}})
        factory.record_usage({"usage": {"input_tokens": 80, "output_tokens": 20}})
        self.assertIsNone(suggest_cap(root))
        factory.record_usage({"usage": {"total_tokens": 200}})
        suggested = suggest_cap(root)
        self.assertIsNotNone(suggested)
        self.assertGreaterEqual(suggested, 200)

    def test_audit_is_append_only_and_redacts_pii(self) -> None:
        root = make_root(self.tmp, kill="off")
        item = draft(
            inbound_text="Mail tôi là khach@example.com, gọi 0901234567",
            recipient="khach@example.com",
        )
        Factory(root).send(item)
        log = (root / "logs" / "audit.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("khach@example.com", log)
        self.assertNotIn("0901234567", log)
        Factory(root).send(item)
        lines = [line for line in log.splitlines() if line.strip()]
        log2 = (root / "logs" / "audit.jsonl").read_text(encoding="utf-8")
        lines2 = [line for line in log2.splitlines() if line.strip()]
        self.assertGreater(len(lines2), len(lines))


if __name__ == "__main__":
    unittest.main()
