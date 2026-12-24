from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.audit import append_event
from factory.clock import today_iso
from factory.daily_sample import SAMPLE_SIZE, pick_daily_sample
from tests.helpers import make_root


class DailySampleTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), mode="production", kill="off")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_sample_takes_at_most_five_auto_sends(self) -> None:
        day = today_iso()
        for index in range(7):
            append_event(
                self.root,
                {
                    "kind": "send",
                    "id": f"auto-{index}",
                    "lane": "auto",
                    "result": "sent_fake",
                    "date": day,
                    "draft_hash": f"hash-{index}",
                    "vendor_id": f"fake-auto-{index}",
                },
            )
        sample = pick_daily_sample(self.root, day)
        self.assertEqual(len(sample), SAMPLE_SIZE)
        self.assertEqual(sample[0]["id"], "auto-0")
        self.assertEqual(sample[-1]["id"], "auto-4")

    def test_report_writes_sample_and_usage_files(self) -> None:
        path = Factory(self.root).report()
        day = path.stem
        sample = json.loads((path.parent / f"{day}-sample.json").read_text(encoding="utf-8"))
        usage = (path.parent / f"{day}-usage.md").read_text(encoding="utf-8")
        self.assertEqual(sample["size"], 5)
        self.assertIn("Mức sử dụng Claude Code", usage)
        self.assertIn("Giới hạn token/usage: chưa đặt", usage)
        text = path.read_text(encoding="utf-8")
        self.assertIn("## Quảng cáo", text)
        self.assertIn("## Tin mẫu bạn cần đọc lại", text)
        self.assertIn("Gmail: chưa xác nhận hộp thư công việc", text)


if __name__ == "__main__":
    unittest.main()
