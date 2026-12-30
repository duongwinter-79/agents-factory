"""An expense keeps its papers, says what is missing, and never pretends that a paper is signed or a cost deductible."""

from __future__ import annotations

import io
import json
import re
import zipfile
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import TestCase, mock
from xml.etree import ElementTree

from factory import attachments, expenses, forms, tables, tasks
from factory.cli import main
from factory.documents import read_document
from factory.expenses import ExpenseError
from factory.folders import FolderError, allow_folder
from factory.knowledge import facts_blob
from factory.paths import REPO_ROOT
from factory.talk import NOT_ALONE
from tests.test_accounting import SHOP, US, invoice
from tests.test_getting_started import Rooted

TODAY = date(2026, 12, 31)
LISTS = REPO_ROOT / "jobs" / "chi-phi"


class Expenses(Rooted):
    def setUp(self) -> None:
        super().setUp()
        allow_folder(self.root, str(self.docs))
        self.task = tasks.add(self.root, "Chi phí tháng 12")["id"]

    def file(self, name: str, text: str | bytes = b"scan") -> str:
        path = self.docs / name
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        return str(path)

    def bill(self, number: int = 1, price: int = 1_000_000, **more) -> str:
        """Fuel bought by our company."""
        return self.file(f"hd-{number}.xml", invoice(number, [("Xăng", 1, price)], SHOP, more.pop("buyer", US), names=("Trạm xăng", "Công ty Mình"), **more))

    def add(self, *papers: str, **more) -> str:
        """The id of a new expense."""
        values = {"kind_": "xang-dau", "day": "2026-12-28", "amount": "1.080.000", "what": "Đổ xăng", "payee": "Trạm xăng", "paid": "tien-mat", "company": US, "today": TODAY} | more
        self.text = expenses.add(self.root, papers=list(papers), **values)
        return re.search(r"chi-\d{8}-[0-9a-f]{4}", self.text)[0]

    def show(self, one: str) -> str:
        return expenses.show(self.root, one, TODAY)

    def own(self, key: str, text: str) -> None:
        path = self.root / "knowledge" / "jobs" / "chi-phi" / f"{key}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class Recording(Expenses):
    def test_papers_are_copied_and_the_rest_is_asked_for(self) -> None:
        source = self.bill()
        one = self.add(f"hoa-don={source}")
        self.assertIn("Số tiền: 1.080.000 đồng", self.text)
        self.assertIn("## Còn thiếu\n\n- Phiếu chi đã ký", self.text)
        self.assertNotIn("Cần xem lại", self.text)
        self.assertTrue(Path(source).is_file())
        self.assertEqual((self.root / "expenses" / one / "hoa-don.xml").read_bytes(), Path(source).read_bytes())
        text = expenses.change(self.root, one, papers=[f"phieu-chi={self.file('da ky.pdf')}"], drop=[], today=TODAY)
        self.assertIn("Đã có đủ giấy tờ theo danh sách", text)
        self.assertIn("không có nghĩa là khoản này chắc chắn được cơ quan thuế chấp nhận", text)

    def test_the_proof_of_payment_depends_on_how_it_was_paid(self) -> None:
        for paid, wanted in (("tien-mat", "Phiếu chi"), ("chuyen-khoan", "Chứng từ của ngân hàng"), ("the", "Chứng từ của ngân hàng"), ("chua-tra", "")):
            gaps = " ".join(expenses.missing(self.root, expenses.load(self.root, self.add(paid=paid, again=True))))
            self.assertEqual([one for one in ("Phiếu chi", "Chứng từ của ngân hàng") if one in gaps], [wanted] if wanted else [])

    def test_an_unsigned_word_file_is_not_a_signed_paper(self) -> None:
        one = self.add()
        expenses.form(self.root, one, "phieu-chi", self.task)
        made = tasks.folder(self.root, self.task) / f"phieu-chi-{one[4:]}.docx"
        with self.assertRaisesRegex(ExpenseError, "chưa ký"):
            expenses.change(self.root, one, papers=[f"phieu-chi={made}"], drop=[], today=TODAY)
        self.assertIn("Phiếu chi đã ký", " ".join(expenses.missing(self.root, expenses.load(self.root, one))))

    def test_what_is_not_clear_is_refused_and_leaves_nothing_behind(self) -> None:
        for wrong in ({"amount": "1.2tr"}, {"amount": "0"}, {"amount": "-5000"}, {"amount": "10,5"}, {"day": "2027-01-01"}, {"day": "hôm qua"}, {"kind_": "../x"}, {"kind_": "ca-nhan"},
                      {"what": " "}, {"payee": ""}, {"company": "123"}):
            with self.subTest(wrong), self.assertRaises(ExpenseError):
                self.add(**wrong)
        for paper in ("hoa-don", "la-lung=" + self.file("a.pdf"), f"hoa-don={self.docs / 'khong-co.pdf'}", "hoa-don=" + self.file("a.exe")):
            with self.subTest(paper), self.assertRaises(ExpenseError):
                self.add(paper)
        outside = self.base / "ngoai.pdf"
        outside.write_bytes(b"x")
        with self.assertRaises(FolderError):
            self.add(f"hoa-don={outside}")
        self.assertFalse((self.root / "expenses").exists())

    def test_a_failed_copy_leaves_no_half_expense(self) -> None:
        with mock.patch("factory.expenses.write_whole", side_effect=OSError("full")), self.assertRaises(OSError):
            self.add(f"hoa-don={self.bill()}")
        self.assertEqual(list((self.root / "expenses").iterdir()), [])

    def test_the_same_expense_twice_is_questioned(self) -> None:
        one = self.add()
        with self.assertRaisesRegex(ExpenseError, one):
            self.add(payee="TRAM XANG")
        self.assertNotEqual(self.add(again=True), one)

    def test_corrections_keep_what_was_there(self) -> None:
        one = self.add(f"hoa-don={self.file('a.pdf')}")
        expenses.change(self.root, one, papers=[f"hoa-don={self.file('b.pdf', b'other')}"], drop=["hoa-don.pdf"], amount="2000000", today=TODAY)
        record = expenses.load(self.root, one)
        self.assertEqual((record["amount"], [paper["name"] for paper in record["papers"]]), (2_000_000, ["hoa-don-2.pdf"]))
        self.assertEqual(record["changes"][0]["before"], {"amount": 1_080_000, "papers": ["hoa-don.pdf"]})
        self.assertEqual((self.root / "expenses" / one / "hoa-don.pdf").read_bytes(), b"scan")
        with self.assertRaisesRegex(ExpenseError, "hoa-don-2.pdf"):
            expenses.change(self.root, one, papers=[], drop=["hoa-don.pdf"], today=TODAY)

    def test_a_cancelled_expense_stays_but_is_not_counted(self) -> None:
        one = self.add()
        self.add(amount="500000")
        self.assertIn("Đã hủy: ghi nhầm", expenses.change(self.root, one, papers=[], drop=[], cancel="ghi nhầm", today=TODAY))
        text = expenses.listing(self.root, "2026-12", today=TODAY)
        self.assertIn("Tổng chi phí: 500.000 đồng, gồm 1 khoản", text)
        self.assertNotIn(one, text)
        with self.assertRaisesRegex(ExpenseError, "đã hủy"):
            expenses.change(self.root, one, papers=[], drop=[], amount="1", today=TODAY)
        with self.assertRaisesRegex(ExpenseError, "đã hủy"):
            expenses.form(self.root, one, "phieu-chi", self.task)


class Warnings(Expenses):
    def test_large_cash_counts_everything_bought_there_that_day(self) -> None:
        self.add(amount="4999999")
        self.assertNotIn("tiền mặt cho cùng", self.text)
        self.add(amount="1", payee="Trạm Xăng")
        self.assertIn("Đã trả 5.000.000 đồng tiền mặt cho cùng một nơi trong một ngày", self.text)
        for other in ({"payee": "Trạm khác"}, {"day": "2026-12-27"}, {"paid": "chuyen-khoan"}):
            self.add(amount="2", **other)
            self.assertNotIn("tiền mặt cho cùng", self.text)

    def test_cash_drawn_at_a_bank_is_not_spent_there(self) -> None:
        self.add(amount="9000000", kind_="rut-tien-mat", payee="Ngân hàng")
        self.add(amount="20000", kind_="chi-phi-khac", payee="Ngân hàng")
        self.assertNotIn("tiền mặt cho cùng", self.text)

    def test_a_large_unpaid_expense_is_pointed_to_the_bank_before_it_is_too_late(self) -> None:
        self.add(amount="5000000", paid="chua-tra")
        self.assertIn("Nên trả bằng tài khoản công ty", self.text)

    def test_the_invoice_is_compared_with_what_was_recorded(self) -> None:
        self.add(f"hoa-don={self.bill(1)}", amount="1100000")
        self.assertIn("lệch 20.000 đồng", self.text)
        self.add(f"hoa-don={self.bill(2, buyer='')}")
        self.assertIn("bên mua không phải công ty", self.text)
        self.add(f"hoa-don={self.bill(3, total=1_090_000)}", amount="1090000")
        self.assertIn("## Cần xem lại", self.text)

    def test_several_invoices_of_one_expense_are_added_up(self) -> None:
        self.add(f"hoa-don={self.bill(1)}", f"hoa-don={self.bill(2)}", amount="2160000")
        self.assertNotIn("Cần xem lại", self.text)

    def test_one_invoice_cannot_quietly_serve_two_expenses(self) -> None:
        first = self.add(f"hoa-don={self.bill(1)}")
        again = self.file("ban khac.xml", Path(self.bill(1)).read_text(encoding="utf-8") + "\n")
        self.add(f"hoa-don={again}", day="2026-12-29")
        self.assertIn(f"Hóa đơn này cũng đang được dùng cho khoản {first}", self.text)
        scan = self.file("scan.pdf")
        first = self.add(f"hoa-don={scan}", day="2026-12-20")
        self.add(f"hoa-don={scan}", day="2026-12-21")
        self.assertIn(f"file giống hệt đang được dùng cho khoản {first}", self.text)

    def test_what_could_not_be_checked_is_said(self) -> None:
        self.add(f"hoa-don={self.file('a.pdf')}")
        self.assertIn("Hãy xin bên bán file XML", self.text)
        self.add(f"hoa-don={self.bill()}", company="", again=True)
        self.assertIn("Chưa biết mã số thuế công ty", self.text)
        self.add(f"hoa-don={self.file('hong.xml', '<a')}", again=True)
        self.assertIn("Chưa đọc được hóa đơn", self.text)


class Monthly(Expenses):
    def test_totals_leave_out_moved_cash_and_other_months(self) -> None:
        self.add(amount="300000")
        self.add(amount="700000", kind_="van-phong", what="Giấy | bút `*`", paid="chuyen-khoan")
        self.add(amount="9000000", kind_="rut-tien-mat", what="Rút về quỹ", payee="Ngân hàng")
        self.assertNotIn("tiền mặt cho cùng", self.text)
        self.add(amount="50000", day="2026-11-30")
        text = expenses.listing(self.root, "2026-12", self.task, TODAY)
        self.assertIn("Tổng chi phí: 1.000.000 đồng, gồm 2 khoản", text)
        self.assertIn("Còn thiếu giấy tờ: 2 khoản, tổng 1.000.000 đồng", text)
        self.assertIn("Rút tiền mặt về quỹ (không cộng vào chi phí) | 9.000.000 đồng", text)
        self.assertIn("| Giấy / bút '' |", text)
        self.assertNotIn("30/11/2026", text)
        book = dict(tables.load(tasks.folder(self.root, self.task) / expenses.BOOK))
        self.assertEqual([len(book["Chi phí"]), len(book["Theo loại"])], [4, 4])
        self.assertIn(Decimal(9_000_000), [row[5] for row in book["Chi phí"][1:]])
        self.assertIn("1.050.000 đồng, gồm 3 khoản", expenses.listing(self.root, today=TODAY))

    def test_nothing_recorded_and_wrong_month(self) -> None:
        self.assertIn("Chưa ghi khoản chi nào, tháng 12/2026", expenses.listing(self.root, "2026-12"))
        with self.assertRaises(ExpenseError):
            expenses.listing(self.root, "12/2026")

    def test_a_damaged_record_is_never_left_out_of_a_total_in_silence(self) -> None:
        one = self.add()
        (self.root / "expenses" / one / "expense.json").write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(ExpenseError, one):
            expenses.listing(self.root)


class Lists(Expenses):
    def test_each_shipped_list_can_be_used(self) -> None:
        self.assertGreaterEqual(len(list(LISTS.glob("*.md"))), 9)
        for path in LISTS.glob("*.md"):
            with self.subTest(path.name):
                one = expenses.kind(self.root, path.stem)
                self.assertTrue(one.when and tables.day(one.checked))
                self.assertFalse(one.approved)
                bullets = [line for line in path.read_text(encoding="utf-8").split("## Ghi chú")[0].splitlines() if line.startswith("- ")]
                self.assertEqual(len(bullets), len(one.needed) + len(one.sometimes))
                if one.counted:
                    self.assertFalse({"phieu-chi", "chung-tu-ngan-hang"} & {*one.needed, *one.sometimes})
        self.assertEqual([path.stem for path in LISTS.glob("*.md") if not expenses.kind(self.root, path.stem).counted], ["rut-tien-mat"])

    def test_an_approved_list_replaces_the_shared_one_until_that_is_looked_up_again(self) -> None:
        looked_up = expenses.kind(self.root, "xang-dau").checked
        text = "# Xăng, dầu\n\nDùng khi: đổ xăng.\nDuyệt: 02/01/2027\nTheo bản tra cứu: {}\n\n## Cần có\n\n- so-theo-doi-xe: Sổ theo dõi xe\n"
        self.assertIn("chưa được chủ duyệt", expenses.show_kinds(self.root, "xang-dau"))
        self.own("xang-dau", text.format(looked_up))
        self.assertEqual(expenses.missing(self.root, expenses.load(self.root, self.add(paid="chua-tra"))), ["Sổ theo dõi xe"])
        self.assertIn("không cần hỏi lại", self.text)
        self.own("xang-dau", text.format("01/01/2020"))
        self.assertIn("hỏi một lần", expenses.show_kinds(self.root, "xang-dau"))
        self.assertIn("(cần hỏi lại chủ)", expenses.show_kinds(self.root))

    def test_the_owner_can_add_a_kind_and_a_broken_list_is_named(self) -> None:
        self.own("kho-bai", "# Thuê kho\n\nDùng khi: thuê kho.\nDuyệt: 02/01/2027\n\n## Cần có\n\n- hop-dong: Hợp đồng thuê kho\n")
        self.assertIn("`kho-bai`: Thuê kho (đã duyệt)", expenses.show_kinds(self.root))
        self.own("kho-bai", "# Thuê kho\n")
        with self.assertRaisesRegex(ExpenseError, "kho-bai.md"):
            expenses.kind(self.root, "kho-bai")

    def test_a_list_is_never_a_fact_for_a_customer(self) -> None:
        self.own("kho-bai", "# Thuê kho\n\n## Cần có\n\n- hop-dong: Hợp đồng 99.000đ\n")
        self.assertNotIn("99.000", facts_blob(self.root))


class Forms(Expenses):
    def test_amounts_in_words(self) -> None:
        for amount, words in (
            (0, "Không đồng"), (5, "Năm đồng"), (10, "Mười đồng"), (15, "Mười lăm đồng"), (21, "Hai mươi mốt đồng"), (105, "Một trăm linh năm đồng"), (1_000, "Một nghìn đồng"),
            (1_005, "Một nghìn không trăm linh năm đồng"), (1_250_000, "Một triệu hai trăm năm mươi nghìn đồng"), (2_015_000, "Hai triệu không trăm mười lăm nghìn đồng"),
            (1_000_001, "Một triệu không trăm linh một đồng"), (3_000_000_000, "Ba tỷ đồng"), (12_345_678_900, "Mười hai tỷ ba trăm bốn mươi lăm triệu sáu trăm bảy mươi tám nghìn chín trăm đồng"),
            (1_000_000_000_000, "Một nghìn tỷ đồng"),
        ):
            self.assertEqual(forms.in_words(amount), words)

    def test_a_form_takes_its_figures_from_the_record_and_leaves_signing_blank(self) -> None:
        one = self.add(f"hoa-don={self.bill()}", what="Đổ xăng & <dầu>")
        text = expenses.form(self.root, one, "phieu-chi", self.task, company="Công ty Mình", person="Lan")
        path = tasks.folder(self.root, self.task) / f"phieu-chi-{one[4:]}.docx"
        self.assertIn(path.name, text)
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                ElementTree.fromstring(archive.read(name))
        words = read_document(path)
        for part in ("Đơn vị: Công ty Mình", "Địa chỉ: ....", "PHIẾU CHI", "Đổ xăng & <dầu>", "Lan", "1.080.000 đồng", "Một triệu không trăm tám mươi nghìn đồng", "Kèm theo: 1 chứng từ gốc (Hóa đơn điện tử của trạm xăng)",
                     "Ngày phát sinh: 28/12/2026", "Ngày ...... tháng ...... năm ....", "Thủ quỹ"):
            self.assertIn(part, words)
        self.assertNotIn("31/12/2026", words)

    def test_a_cash_slip_is_only_for_cash(self) -> None:
        one = self.add(paid="chuyen-khoan")
        with self.assertRaisesRegex(ExpenseError, "chỉ dùng khi trả tiền mặt"):
            expenses.form(self.root, one, "phieu-chi", self.task)
        expenses.form(self.root, one, "de-nghi-thanh-toan", self.task)
        self.assertIn(f"de-nghi-thanh-toan-{one[4:]}.docx", tasks.files(self.root, self.task))


class Commands(Expenses):
    def run_(self, *words: str) -> tuple[int, str]:
        shown = io.StringIO()
        with redirect_stdout(shown):
            code = main(["--root", str(self.root), "expense", *words])
        return code, shown.getvalue()

    def test_the_whole_way_through_the_commands(self) -> None:
        self.assertEqual(self.run_("kinds", "xang-dau")[0], 0)
        code, text = self.run_("add", "--kind", "xang-dau", "--date", "2026-12-01", "--amount", "1080000", "--what", "Đổ xăng", "--payee", "Trạm", "--paid", "tien-mat", "--company", US, "--paper", f"hoa-don={self.bill()}")
        one = re.search(r"chi-\d{8}-[0-9a-f]{4}", text)[0]
        self.assertEqual(code, 0)
        code, text = self.run_("change", one, "--payee", "Trạm A", "--paper", f"phieu-chi={self.file('ky.jpg')}")
        self.assertIn("đủ giấy tờ", text)
        self.assertIn("Trạm A", self.run_("show", one)[1])
        self.assertIn("phieu-chi", self.run_("form", one, "phieu-chi", "--task", self.task)[1])
        self.assertIn("1.080.000", self.run_("list", "--month", "2026-12", "--task", self.task)[1])
        self.assertEqual(self.run_("change", one, "--cancel", "nhầm")[0], 0)
        self.assertEqual(self.run_("show", "../../state")[0], 2)
        self.assertEqual(self.run_("show", "chi-20261201-0000")[0], 2)

    def test_rules(self) -> None:
        rules = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
        for one in ("Bash(.claude/run-factory expense *)", "PowerShell(.claude/run-factory.cmd expense *)"):
            self.assertIn(one, rules["allow"])
        self.assertIn("Edit(/expenses/**)", rules["deny"])
        self.assertIn("Edit(/knowledge/**)", rules["ask"])
        self.assertIn("expense", NOT_ALONE)  # a stranger's mail must not create an expense
        self.assertIn("/expenses", attachments.explain(["tasks/a/hd.xml"]))


class Skill(TestCase):
    def test_the_assistant_is_told_what_it_must_not_do(self) -> None:
        text = (REPO_ROOT / ".claude" / "skills" / "expenses" / "SKILL.md").read_text(encoding="utf-8")
        for part in ("không ghi lùi ngày", "không chia nhỏ một khoản", "Không ký thay", "không phải thứ tự bắt buộc"):
            self.assertIn(part, text)
