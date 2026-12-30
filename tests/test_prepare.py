"""What a job needs is listed and checked, and never stops anything."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from factory import connections, prepare
from factory.cli import main
from factory.folders import allow_folder
from factory.knowledge import facts_blob, source_exists
from factory.paths import REPO_ROOT

GMAIL = {"name": "claude.ai Gmail", "url": "https://gmailmcp.googleapis.com/mcp/v1", "state": "connected"}


class ShippedLists(unittest.TestCase):
    def test_each_list_can_be_read_whole(self) -> None:
        files = [one for one in (REPO_ROOT / "jobs").glob("*.md") if one.name != "README.md"]
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            self.assertRegex(path.stem, r"^[a-z0-9-]+$")
            job = prepare._read([path])
            self.assertTrue(job.title and job.when and job.needed, path)
            for kind, text in (*job.needed, *job.helpful):
                self.assertTrue(kind, f"{path.name}: {text}")
                if kind == "Kết nối":
                    self.assertIn(text.split(",")[0], (*connections.SERVICES, prepare.PAGE))

    def test_the_guide_is_not_a_job_and_its_example_is_right(self) -> None:
        text = (REPO_ROOT / "jobs" / "README.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotIn("README", prepare.listing(Path(tmp)))
            example = Path(tmp) / "mau.md"
            example.write_text(text.split("```markdown\n")[1].split("```")[0], encoding="utf-8")
            job = prepare._read([example])
        self.assertEqual([kind for kind, _ in job.needed], ["Kết nối", "Cho phép gửi", "Thư mục", "Công cụ", "Tài liệu", "Thông tin"])
        self.assertTrue(job.helpful and job.notes)


class WhatIsMissing(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "data"
        (self.root / "state").mkdir(parents=True)
        self.known: list[dict] | None = []
        asked = mock.patch.object(connections, "list_connections", side_effect=lambda: self.known)
        self.asked = asked.start()
        self.addCleanup(asked.stop)

    def own(self, name: str, text: str) -> None:
        path = self.root / "knowledge" / "jobs" / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_a_connection_is_missing_present_or_unknown(self) -> None:
        for known, mark in (([], "còn thiếu"), ([GMAIL], "đã có"), ([{**GMAIL, "state": "needs_sign_in"}], "còn thiếu"), (None, "chưa kiểm tra được")):
            self.known = known
            text = prepare.report(self.root, "thu-gmail")
            self.assertIn(f"- [{mark}] Kết nối: gmail", text)
            self.assertEqual("Còn thiếu: kết nối gmail." in text, mark == "còn thiếu")

    def test_sending_page_and_folder(self) -> None:
        text = prepare.report(self.root, "tin-nhan-page")
        self.assertIn("- [còn thiếu] Kết nối: page-facebook", text)
        self.assertIn("- [còn thiếu] Cho phép gửi", text)
        self.asked.assert_not_called()  # the Page is this program's own connection
        (self.root / "state" / "kill_switch").write_text("off\n", encoding="utf-8")
        (self.root / "state" / "facebook_page.json").write_text(json.dumps({"id": "1", "name": "Page", "since": "2026-12-01"}), encoding="utf-8")
        text = prepare.report(self.root, "tin-nhan-page")
        self.assertIn("- [đã có] Kết nối: page-facebook", text)
        self.assertIn("- [đã có] Cho phép gửi", text)
        self.assertIn("- [còn thiếu] Thư mục", prepare.report(self.root, "ke-toan"))
        documents = self.root.parent / "Hoa don"
        documents.mkdir()
        allow_folder(self.root, str(documents))
        self.assertIn("- [tự đối chiếu] Thư mục", prepare.report(self.root, "ke-toan"))

    def test_what_the_program_cannot_know_is_never_called_present(self) -> None:
        self.known = [GMAIL]
        for line in prepare.report(self.root, "ke-toan").splitlines():
            if any(f"] {kind}:" in line for kind in ("Tài liệu", "Thông tin", "Công cụ")):
                self.assertTrue(line.startswith("- [tự đối chiếu]"), line)

    def test_the_owner_adds_to_a_list_and_makes_new_ones(self) -> None:
        self.own("ke-toan", "# Tên khác\n\n## Cần có\n\n- Công cụ: phần mềm MISA\n\n## Ghi chú\n\n- Hóa đơn điện về trễ hai ngày.\n")
        text = prepare.report(self.root, "ke-toan")
        for part in ("# Chuẩn bị: Đơn hàng và hóa đơn", "mã số thuế công ty", "- [tự đối chiếu] Công cụ: phần mềm MISA", "Hóa đơn điện về trễ hai ngày."):
            self.assertIn(part, text)
        self.own("bao-gia", "# Báo giá\n\nDùng khi: khách hỏi giá.\n\n## Cần có\n\n- Kết nối: lich-hen, để xem lịch\n- bảng giá mới\n")
        self.assertIn("- `bao-gia`: Báo giá. Dùng khi khách hỏi giá.", prepare.listing(self.root))
        text = prepare.report(self.root, "bao-gia")
        self.assertIn("- [còn thiếu] Kết nối: lich-hen", text)
        self.assertIn("- [tự đối chiếu] bảng giá mới", text)
        self.known = [{"name": "claude.ai Lich hen", "url": "https://example.com/mcp", "state": "connected"}]
        self.assertIn("- [đã có] Kết nối: lich-hen", prepare.report(self.root, "bao-gia"))

    def test_the_command_only_looks(self) -> None:
        before = sorted(self.root.rglob("*"))
        for words, code in (([], 0), (["ke-toan"], 0), (["khong-co"], 2), (["../README"], 2)):
            shown = io.StringIO()
            with redirect_stdout(shown):
                self.assertEqual(main(["--root", str(self.root), "prepare", *words]), code)
            self.assertIn("Chưa có danh sách" if code else "#", shown.getvalue())
        self.assertEqual(sorted(self.root.rglob("*")), before)

    def test_a_list_is_never_a_fact_for_a_customer(self) -> None:
        self.own("bao-gia", "# Báo giá\n\n## Ghi chú\n\n- Miễn phí giao hàng, giá 99.000đ.\n")
        (self.root / "knowledge" / "prices.md").write_text("- Áo: 50.000đ\n", encoding="utf-8")
        self.assertIn("50.000", facts_blob(self.root))
        self.assertNotIn("99.000", facts_blob(self.root))
        self.assertTrue(source_exists(self.root, "knowledge/prices.md", {}))
        self.assertFalse(source_exists(self.root, "knowledge/jobs/bao-gia.md", {}))


class Rules(unittest.TestCase):
    def test_looking_is_free_and_writing_asks_the_owner(self) -> None:
        rules = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
        for one in ("Bash(.claude/run-factory prepare)", "Bash(.claude/run-factory prepare *)", "PowerShell(.claude/run-factory.cmd prepare *)"):
            self.assertIn(one, rules["allow"])
        self.assertIn("Edit(/knowledge/**)", rules["ask"])
        self.assertFalse([one for one in rules["allow"] if "knowledge" in one or "jobs" in one])

    def test_the_assistant_is_told_it_is_no_workflow(self) -> None:
        text = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("run-factory prepare <mã>", text)
        self.assertIn("không phải quy trình và không chặn việc nào", text)


if __name__ == "__main__":
    unittest.main()
