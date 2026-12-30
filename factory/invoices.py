"""Vietnamese e-invoices: read the XML the seller issues, then recalculate every figure in it.

Tag names come from Quyết định 1450/QĐ-TCT (2021) and 1510/QĐ-TCT (2022). Only the program calculates here, never the
assistant, and a figure that cannot be read is reported, not guessed.
"""

from __future__ import annotations

import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from functools import cached_property, lru_cache
from pathlib import Path
from xml.etree import ElementTree

from factory import tables
from factory.textnorm import fold

MAX_XML = 10 * 1024 * 1024
MAX_INSIDE = 5000
MAX_ALL = 300 * 1024 * 1024
ZERO, ONE = Decimal(0), Decimal(1)
WRONG, LOOK = "sai", "xem"
PROMOTION, DISCOUNT, NOTE = "2", "3", "4"
NO_TAX = {"KCT": "không chịu thuế", "KKKNT": "không kê khai, tính nộp thuế"}

# Rules that change with the law. Each one tells the owner when it was last looked up.
CHECKED = "30/12/2026"
REDUCED_RATE, REDUCED_UNTIL = Decimal(8), date(2026, 12, 31)
CASH_LIMIT, CASH_FROM = Decimal(5_000_000), date(2025, 7, 1)


class InvoiceError(ValueError):
    pass


@dataclass
class Issue:
    level: str
    about: str
    text: str


@dataclass
class Line:
    name: str
    code: str = ""
    unit: str = ""
    kind: str = "1"
    qty: Decimal | None = None
    price: Decimal | None = None
    discount: Decimal = ZERO
    amount: Decimal | None = None
    rate: str = ""
    tax: Decimal | None = None


@dataclass(eq=False)
class Invoice:
    source: str
    symbol: str = ""
    form: str = ""
    number: str = ""
    day: date | None = None
    currency: str = "VND"
    exchange: Decimal = ONE
    payment: str = ""
    seller: str = ""
    seller_tax: str = ""
    buyer: str = ""
    buyer_tax: str = ""
    lines: list[Line] = field(default_factory=list)
    by_rate: list[tuple[str, Decimal | None, Decimal | None]] = field(default_factory=list)
    before: Decimal | None = None
    tax: Decimal | None = None
    total: Decimal | None = None
    fees: Decimal = ZERO
    discount: Decimal = ZERO
    other: Decimal = ZERO
    relation: str = ""  # "1" replaces and "2" adjusts the invoice in related
    related: tuple[str, str] = ("", "")
    coded: bool = False
    signed: bool = False
    table: bool = False  # from a list, so there is no original to look into
    texts: str = ""
    side: str = ""  # "bán" or "mua"
    replaced: bool = False
    doubt: bool = False  # its input tax may not be deductible
    notes: list[str] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)

    @cached_property
    def names(self) -> frozenset[str]:
        """What its goods are called, worked out once because each order is compared with many invoices."""
        return frozenset(fold(text) for line in self.lines for text in (line.name, line.code) if text)

    @property
    def key(self) -> tuple[str, str, str]:
        symbol = re.sub(r"^\d(?=[A-Z])", "", f"{self.form}{self.symbol}".upper())  # a list often leaves out the form digit
        return tax_id(self.seller_tax) or fold(self.seller), symbol, self.number.lstrip("0")

    @property
    def label(self) -> str:
        """Two sellers may use the same symbol and number, so a purchase also names its seller."""
        seller = f" của {self.seller[:60]}" if self.side != "bán" and self.seller else ""
        return f"Hóa đơn {self.form}{self.symbol} số {self.number or '(không rõ)'}{seller}".replace("  ", " ")

    @property
    def partner(self) -> str:
        return self.buyer if self.side == "bán" else self.seller

    @property
    def partner_tax(self) -> str:
        return self.buyer_tax if self.side == "bán" else self.seller_tax

    @property
    def net(self) -> Decimal | None:
        """Before tax. Sales invoices without VAT only have a total."""
        return self.before if self.before is not None else self.total

    @property
    def unit(self) -> Decimal:
        return ONE if self.currency == "VND" else Decimal("0.01")

    def in_dong(self, value: Decimal | None) -> Decimal:
        return ((value or ZERO) * self.exchange).quantize(ONE, ROUND_HALF_UP)


def money(value: Decimal | None, currency: str = "VND") -> str:
    if value is None:
        return "không rõ"
    whole = value == value.to_integral_value()
    text = f"{value:,.0f}" if whole else f"{value:,.2f}"
    return text.translate(str.maketrans(",.", ".,")) + (" đồng" if currency == "VND" else f" {currency}")


def plain(value: Decimal | None) -> str:
    return "không rõ" if value is None else (f"{value:,.6f}".rstrip("0").rstrip(".")).translate(str.maketrans(",.", ".,"))


@lru_cache(8192)
def tax_id(value: object) -> str:
    return re.sub(r"[\s.\-]", "", str(value or ""))


def business(value: str) -> str:
    """A branch has the ten digits of its company and three more."""
    digits = tax_id(value)
    return digits[:10] if len(digits) == 13 else digits


def tax_id_problem(value: str) -> str:
    """Only the form and the check digit. Whether the business still operates is on the tax department's site."""
    digits = tax_id(value)
    if not digits.isdigit() or len(digits) not in {10, 12, 13}:
        return "không đúng dạng 10, 12 hoặc 13 chữ số"
    if len(digits) == 12:  # a person's identity number
        return ""
    total = sum(weight * int(one) for weight, one in zip((31, 29, 23, 19, 17, 13, 7, 5, 3), digits))
    return "" if int(digits[9]) == 10 - total % 11 else "có chữ số kiểm tra không khớp, có thể bị gõ nhầm"


def rate_of(text: str) -> Decimal | None:
    """10% -> 10. None when no rate applies (KCT, KKKNT, empty)."""
    match = re.fullmatch(r"(?:KHAC:)?\s*(\d+(?:[.,]\d+)?)\s*%?", text.strip().upper())
    if not match:
        return None
    value = Decimal(match[1].replace(",", "."))
    return value * 100 if ZERO < value < ONE and "%" not in text else value


def rate_text(text: str) -> str:
    value = rate_of(text)
    return f"{plain(value)}%" if value is not None else NO_TAX.get(text.strip().upper(), text.strip())


# --- reading --------------------------------------------------------------------------------------


def _name(node: ElementTree.Element) -> str:
    return node.tag.rsplit("}", 1)[-1] if isinstance(node.tag, str) else ""


def _child(node: ElementTree.Element | None, *path: str) -> ElementTree.Element | None:
    for wanted in path:
        node = next((one for one in node if _name(one) == wanted), None) if node is not None else None
    return node


def _text(node: ElementTree.Element | None, *path: str) -> str:
    found = _child(node, *path)
    return " ".join((found.text or "").split()) if found is not None else ""


def _figure(invoice: Invoice, node: ElementTree.Element | None, tag: str, title: str) -> Decimal | None:
    text = _text(node, tag)
    if not text:
        return None
    if re.fullmatch(r"[+-]?\d+(\.\d+)?", text):  # the format allows only a dot before decimals
        return Decimal(text)
    invoice.unreadable.append(f"{title} ghi là “{text[:40]}”")
    return None


def _one(root: ElementTree.Element, source: str) -> Invoice:
    data = root if _name(root) == "DLHDon" else _child(root, "DLHDon")
    general, content = _child(data, "TTChung"), _child(data, "NDHDon")
    totals, related = _child(content, "TToan"), _child(general, "TTHDLQuan")
    found = Invoice(
        source, symbol=_text(general, "KHHDon"), form=_text(general, "KHMSHDon"), number=_text(general, "SHDon"),
        day=tables.day(_text(general, "NLap")), currency=_text(general, "DVTTe").upper() or "VND", payment=_text(general, "HTTToan"),
        seller=_text(content, "NBan", "Ten"), seller_tax=_text(content, "NBan", "MST"),
        buyer=_text(content, "NMua", "Ten") or _text(content, "NMua", "HVTNMHang"), buyer_tax=_text(content, "NMua", "MST"),
        relation=_text(related, "TCHDon"), related=(_text(related, "KHMSHDCLQuan") + _text(related, "KHHDCLQuan"), _text(related, "SHDCLQuan").lstrip("0")),
        coded=bool(_text(root, "MCCQT")), signed=any(_name(one) == "Signature" for one in root.iter()),
    )
    if found.currency != "VND":
        rate = _figure(found, general, "TGia", "tỷ giá")
        if rate:
            found.exchange = rate
        else:
            found.unreadable.append("không có tỷ giá, nên chưa đổi được ra tiền Việt")
    for node in _child(content, "DSHHDVu") if _child(content, "DSHHDVu") is not None else ():
        if _name(node) != "HHDVu":
            continue
        name = _text(node, "THHDVu")
        title = f"dòng “{name[:60]}”"
        discount = _figure(found, node, "STCKhau", f"chiết khấu ở {title}")
        found.lines.append(Line(
            name, _text(node, "MHHDVu"), _text(node, "DVTinh"), _text(node, "TChat") or "1",
            _figure(found, node, "SLuong", f"số lượng ở {title}"), _figure(found, node, "DGia", f"đơn giá ở {title}"), discount or ZERO,
            _figure(found, node, "ThTien", f"thành tiền ở {title}"), _text(node, "TSuat"),
        ))
    for one in _child(totals, "THTTLTSuat") if _child(totals, "THTTLTSuat") is not None else ():
        found.by_rate.append((_text(one, "TSuat"), _figure(found, one, "ThTien", "tiền hàng theo thuế suất"), _figure(found, one, "TThue", "tiền thuế theo thuế suất")))
    found.before = _figure(found, totals, "TgTCThue", "tổng tiền chưa thuế")
    found.tax = _figure(found, totals, "TgTThue", "tổng tiền thuế")
    found.total = _figure(found, totals, "TgTTTBSo", "tổng thanh toán")
    found.discount = _figure(found, totals, "TTCKTMai", "chiết khấu thương mại") or ZERO
    found.other = _figure(found, totals, "TGTKhac", "khoản giảm trừ khác") or ZERO
    for one in _child(totals, "DSLPhi") if _child(totals, "DSLPhi") is not None else ():
        found.fees += _figure(found, one, "TPhi", "tiền phí") or ZERO
    # Where a seller may have written the order number: free fields, notes and names of goods.
    found.texts = " \n ".join(text for one in (data.iter() if data is not None else ()) if _name(one) in {"DLieu", "GChu", "THHDVu", "SBKe"} and (text := " ".join((one.text or "").split())))
    return found


def from_xml(data: bytes, source: str) -> list[Invoice]:
    if len(data) > MAX_XML:
        raise InvoiceError(f"{source}: file quá lớn.")
    # An invoice never declares a document type. One that does may expand without end or read other files.
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data or b"\x00" in data[:400]:
        raise InvoiceError(f"{source}: file có cấu trúc bất thường, nên Trợ lý không đọc.")
    try:
        root = ElementTree.fromstring(data)
    except (ElementTree.ParseError, ValueError) as exc:
        raise InvoiceError(f"{source}: file XML bị hỏng.") from exc
    nodes = [one for one in root.iter() if _name(one) == "HDon" and _child(one, "DLHDon", "TTChung") is not None]
    if not nodes and _name(root) == "DLHDon":
        nodes = [root]
    if not nodes:
        raise InvoiceError(f"{source}: đây không phải hóa đơn điện tử theo mẫu của cơ quan thuế.")
    return [_one(one, source) for one in nodes]


def read(path: Path) -> tuple[list[Invoice], list[str]]:
    """(invoices, what could not be read). A zip is read in memory and never unpacked on the disk."""
    if path.suffix.lower() == ".xml":
        parts = [(path.name, path)]
        archive = None
    else:
        try:
            archive = zipfile.ZipFile(path)
        except (OSError, zipfile.BadZipFile):
            return [], [f"{path.name}: không mở được file nén."]
        inside = [one for one in archive.infolist() if one.filename.lower().endswith(".xml") and not one.is_dir()]
        if len(inside) > MAX_INSIDE or sum(one.file_size for one in inside) > MAX_ALL:
            archive.close()
            return [], [f"{path.name}: file nén chứa quá nhiều dữ liệu. Hãy chia nhỏ ra."]
        parts = [(f"{path.name}, {one.filename.rsplit('/', 1)[-1]}", one) for one in inside]
        if not parts:
            archive.close()
            return [], [f"{path.name}: trong file nén không có hóa đơn XML nào."]
    found, problems = [], []
    for source, part in parts:
        try:
            if archive is None:
                data = part.read_bytes() if part.stat().st_size <= MAX_XML else b" " * (MAX_XML + 1)
            else:
                with archive.open(part) as stream:
                    data = stream.read(MAX_XML + 1)
            found += from_xml(data, source)
        except InvoiceError as exc:
            problems.append(str(exc))
        except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError):
            problems.append(f"{source}: không mở được. File có thể bị hỏng hoặc đặt mật khẩu.")
    if archive is not None:
        archive.close()
    return found, problems


TABLE_COLUMNS = {
    "symbol": ("ky hieu", "ky hieu hoa don", "ky hieu hd", "so seri"),
    "form": ("ky hieu mau so", "mau so", "mau so hoa don"),
    "invoice": ("so hoa don", "so hd", "invoice no", "invoice number", "hoa don so", "hoa don"),
    "date": ("ngay", "ngay lap", "ngay hoa don", "ngay lap hoa don", "ngay hd", "invoice date"),
    "seller": ("nguoi ban", "ten nguoi ban", "ben ban", "don vi ban", "ten nguoi ban/ten nguoi xuat hang"),
    "seller_tax": ("mst nguoi ban", "ma so thue nguoi ban", "mst nguoi ban/mst nguoi xuat hang"),
    "buyer": ("nguoi mua", "ten nguoi mua", "ben mua", "don vi mua", "ten nguoi mua/ten nguoi nhan hang"),
    "buyer_tax": ("mst nguoi mua", "ma so thue nguoi mua", "mst nguoi mua/mst nguoi nhan hang"),
    "partner": ("khach hang", "ten khach hang", "nha cung cap", "ten nha cung cap", "doi tac", "ten doi tac"),
    "tax_id": ("mst", "ma so thue", "mst doi tac"),
    "code": ("ma hang", "ma hang hoa", "ma san pham", "sku", "ma vat tu"),
    "item": ("ten hang", "ten hang hoa", "ten hang hoa dich vu", "hang hoa", "san pham", "ten san pham", "mat hang", "dien giai"),
    "unit": ("dvt", "don vi tinh", "don vi"),
    "qty": ("so luong", "sl"),
    "price": ("don gia", "gia", "don gia chua thue"),
    "discount": ("chiet khau", "tien chiet khau"),
    "rate": ("thue suat", "thue suat gtgt", "% thue", "vat"),
    "amount": ("thanh tien", "tien hang", "tong tien chua thue", "tien chua thue", "thanh tien chua thue", "doanh so chua thue"),
    "tax": ("tien thue", "tong tien thue", "tien thue gtgt", "thue gtgt"),
    "total": ("tong cong", "tong tien", "tong tien thanh toan", "tong thanh toan", "tong tien da co thue"),
    "status": ("trang thai", "trang thai hoa don"),
}


def tax_cell(value: object) -> str:
    """Excel drops the leading zero of a tax code it takes for a number."""
    if isinstance(value, Decimal):
        text = tables.words(value)
        return text.zfill(10) if len(text) in {8, 9} else text.zfill(12) if len(text) == 11 else text
    return tables.words(value)


def from_table(path: Path, company: str, side: str, chosen: dict[str, str]) -> tuple[list[Invoice], list[str]]:
    """A list of invoices, one row per invoice or per line. side says whose invoices they are when the columns do not."""
    rows, notes = tables.records(path, TABLE_COLUMNS, (("invoice",), ("amount", "total")), chosen)
    if not notes:
        raise InvoiceError(f"{path.name}: không tìm thấy bảng có cột số hóa đơn và cột tiền.")
    grouped: dict[tuple, Invoice] = {}
    seen: dict[tuple, list[tuple]] = defaultdict(list)
    sums: dict[tuple, dict[str, list[Decimal]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        get = lambda name: tables.words(row.get(name))  # noqa: E731
        seller_tax, buyer_tax = tax_cell(row.get("seller_tax")), tax_cell(row.get("buyer_tax"))
        seller, buyer = get("seller"), get("buyer")
        if get("partner") or row.get("tax_id"):
            if side == "bán":
                buyer, buyer_tax, seller_tax = get("partner") or buyer, tax_cell(row.get("tax_id")) or buyer_tax, seller_tax or company
            elif side == "mua":
                seller, seller_tax, buyer_tax = get("partner") or seller, tax_cell(row.get("tax_id")) or seller_tax, buyer_tax or company
        if side == "bán":
            seller_tax = seller_tax or company
        elif side == "mua":
            buyer_tax = buyer_tax or company
        symbol, form, number = get("symbol"), get("form"), get("invoice")
        key = (tax_id(seller_tax) or fold(seller), form + symbol, number.lstrip("0"))
        if key not in grouped:
            grouped[key] = Invoice(row["_where"] + f", dòng {row['_row']}", symbol, form, number, tables.day(row.get("date")), seller=seller, seller_tax=seller_tax, buyer=buyer, buyer_tax=buyer_tax, table=True, texts=get("status"))
        invoice = grouped[key]
        values = {}
        for name, title in (("qty", "số lượng"), ("price", "đơn giá"), ("discount", "chiết khấu"), ("amount", "thành tiền"), ("tax", "tiền thuế"), ("total", "tổng cộng")):
            if name in row:
                values[name] = tables.number(row[name])
                if values[name] is None:
                    invoice.unreadable.append(f"{title} ở dòng {row['_row']} ghi là “{get(name)[:40]}”")
        rate = row.get("rate")
        rate = f"{tables.words(rate * 100 if rate < 1 else rate)}%" if isinstance(rate, Decimal) else get("rate")
        amounts = tuple(values.get(name) for name in ("amount", "tax", "total"))
        if not get("item") and not get("code"):
            if (rate, *amounts) in seen[key]:
                invoice.notes.append(f"Có hai dòng giống hệt nhau trong bảng (dòng {row['_row']}). Trợ lý chỉ tính một lần.")
                continue
            seen[key].append((rate, *amounts))
            if rate:
                invoice.by_rate.append((rate, values.get("amount"), values.get("tax")))
        else:
            invoice.lines.append(Line(get("item") or get("code"), get("code"), get("unit"), "1", values.get("qty"), values.get("price"), values.get("discount") or ZERO, values.get("amount"), rate, values.get("tax")))
        for name in ("amount", "tax", "total"):
            if values.get(name) is not None:
                sums[key][name].append(values[name])
    for key, invoice in grouped.items():
        invoice.before, invoice.tax = (sum(sums[key][name], ZERO) if sums[key][name] else None for name in ("amount", "tax"))
        invoice.total = tables.once(sums[key]["total"], invoice.before)
        if invoice.total is None and invoice.before is not None and invoice.tax is not None:
            invoice.total = invoice.before + invoice.tax
    return list(grouped.values()), notes


# --- checking -------------------------------------------------------------------------------------


def settle(found: list[Invoice], company: str) -> tuple[list[Invoice], list[Issue]]:
    """Counts each invoice once, says whose it is, and leaves out those another invoice replaced."""
    issues: list[Issue] = []
    own = business(company)
    sells, buys = (lambda one: business(one.seller_tax) == own), (lambda one: business(one.buyer_tax) == own)
    for one in found:
        one.side = "bán" if sells(one) else "mua" if buys(one) else ""
    kept: dict[tuple, Invoice] = {}
    for one in sorted(found, key=lambda one: one.table):  # originals first, because they say more than a list
        old = kept.get(one.key) if one.number else None
        if one.table and not old and not one.symbol and one.number:
            same = [other for other in kept.values() if other.number.lstrip("0") == one.number.lstrip("0") and other.key[0] == one.key[0]]
            old = same[0] if len(same) == 1 else None
        if old is None:
            kept[one.key if one.number else (one.source, id(one))] = one
        elif (old.total, old.day) == (one.total, one.day):
            issues.append(Issue(LOOK, one.label, f"Có mặt hai lần, trong “{old.source}” và “{one.source}”. Trợ lý chỉ tính một lần."))
        else:
            issues.append(Issue(WRONG, one.label, f"Có hai bản khác nhau: “{old.source}” ghi {money(old.total, old.currency)}, “{one.source}” ghi {money(one.total, one.currency)}. Trợ lý chỉ tính bản đầu. Hãy tra bản gốc trên trang của cơ quan thuế."))
    result = list(kept.values())
    for one in result:
        if not one.side:
            issues.append(Issue(WRONG, one.label, f"Không ghi mã số thuế {company} của công ty ở bên bán hay bên mua (bên bán: {one.seller or 'không rõ'}, {one.seller_tax or 'không có mã'}; bên mua: {one.buyer or 'không rõ'}, {one.buyer_tax or 'không có mã'}). Trợ lý không cộng hóa đơn này."))
        elif sells(one) and buys(one):
            issues.append(Issue(LOOK, one.label, "Bên bán và bên mua cùng là công ty của bạn."))
    for one in result:
        if one.relation in {"1", "2"} and one.related[1]:
            old = next((other for other in result if other is not one and tax_id(other.seller_tax) == tax_id(one.seller_tax) and other.number.lstrip("0") == one.related[1]
                        and (not one.related[0] or f"{other.form}{other.symbol}".upper().endswith(one.related[0].upper()))), None)
            what = f"số {one.related[1]}" + (f" ký hiệu {one.related[0]}" if one.related[0] else "")
            if one.relation == "1":
                if old:
                    old.replaced = True
                issues.append(Issue(LOOK, one.label, f"Thay thế hóa đơn {what}. " + ("Trợ lý đã bỏ hóa đơn cũ ra khỏi tổng." if old else "Hóa đơn cũ không có trong các file đã đọc. Hãy chắc chắn nó không còn được tính ở nơi khác.")))
            else:
                issues.append(Issue(LOOK, one.label, f"Điều chỉnh hóa đơn {what}. " + ("Trợ lý cộng cả hai." if old else "Hóa đơn gốc không có trong các file đã đọc, nên số tiền ở đây chỉ là phần điều chỉnh.")))
    return result, issues


def _near(first: Decimal, second: Decimal, slack: Decimal) -> bool:
    return abs(first - second) <= slack


def _check_line(one: Invoice, line: Line) -> list[Issue]:
    title = f"Dòng “{line.name[:80]}”"
    if line.kind == NOTE or line.amount is None or line.qty is None or line.price is None:
        return []
    if line.kind == PROMOTION and line.amount == 0:
        return []
    right = line.qty * line.price - line.discount
    gap = abs(right - line.amount)
    if line.kind == DISCOUNT:
        gap = min(gap, abs(abs(right) - abs(line.amount)))
    if gap <= one.unit:
        return []
    if line.discount and abs(line.qty * line.price - line.amount) <= one.unit:
        return [Issue(LOOK, one.label, f"{title}: thành tiền {money(line.amount, one.currency)} chưa trừ chiết khấu {money(line.discount, one.currency)} ghi trên cùng dòng.")]
    # A unit price is often rounded from the amount, which is no mistake in what is paid.
    decimals = max(0, -line.price.as_tuple().exponent)
    if gap <= abs(line.qty) * Decimal(5) * Decimal(10) ** (-decimals - 1) + one.unit and gap <= abs(line.amount) / 100:
        return [Issue(LOOK, one.label, f"{title}: số lượng nhân đơn giá lệch {money(gap, one.currency)} so với thành tiền. Mức lệch này thường do làm tròn đơn giá.")]
    less = f" trừ chiết khấu {money(line.discount, one.currency)}" if line.discount else ""
    return [Issue(WRONG, one.label, f"{title}: {plain(line.qty)} × {money(line.price, one.currency)}{less} = {money(right, one.currency)}, nhưng hóa đơn ghi {money(line.amount, one.currency)}. Lệch {money(gap, one.currency)}.")]


def check(one: Invoice, today: date) -> list[Issue]:
    issues: list[Issue] = []

    def add(level: str, text: str) -> None:
        issues.append(Issue(level, one.label, text))

    for text in one.notes:
        add(LOOK, text)
    for text in dict.fromkeys(one.unreadable):
        add(WRONG, f"Có số không đọc được: {text}.")
    if not one.number:
        add(WRONG, "Không có số hóa đơn.")
    if one.day is None:
        add(WRONG, "Không đọc được ngày lập.")
    elif one.day > today:
        add(WRONG, f"Ngày lập là {one.day:%d/%m/%Y}, tức là ở tương lai.")
    for title, value in (("bên bán", one.seller_tax), ("bên mua", one.buyer_tax)):
        if value and (problem := tax_id_problem(value)):
            add(WRONG, f"Mã số thuế {title} {value} {problem}.")
    if one.side == "mua" and not one.seller_tax:
        add(WRONG, "Không có mã số thuế bên bán.")
    if one.table:
        add(LOOK, "Chỉ có trong bảng, chưa có file XML gốc để đối chiếu.")
        if re.search(r"huy|thay the|dieu chinh", fold(one.texts)):
            add(WRONG, f"Bảng ghi trạng thái “{one.texts[:80]}”. Trợ lý vẫn đang cộng hóa đơn này. Hãy kiểm tra xem có được tính hay không.")
    else:
        if one.symbol.upper().startswith("C") and not one.coded:
            add(LOOK, "Ký hiệu cho biết đây là hóa đơn có mã của cơ quan thuế, nhưng trong file không có mã.")
        if not one.signed:
            add(LOOK, "Trong file không có chữ ký số. File có thể là bản nháp hoặc đã bị sửa.")

    for line in one.lines:
        issues += _check_line(one, line)
    counted = [line for line in one.lines if line.kind != NOTE]
    slack = one.unit * max(1, len(counted))  # each line may be rounded once
    lines_total = None
    if counted and all(line.amount is not None for line in counted):
        lines_total = sum((-abs(line.amount) if line.kind == DISCOUNT else line.amount for line in counted), ZERO)
        if one.net is not None:
            # Fees and a discount on the whole invoice may be inside or outside the total, depending on the software.
            accepted = {one.net, one.net + one.discount, one.net - one.fees, one.net + one.discount - one.fees, one.net + one.other}
            if not any(_near(lines_total, value, slack) for value in accepted):
                add(WRONG, f"Cộng các dòng được {money(lines_total, one.currency)}, nhưng tổng tiền hàng ghi {money(one.net, one.currency)}. Lệch {money(abs(lines_total - one.net), one.currency)}.")

    rates = one.by_rate
    if not rates and one.tax is not None and one.before is not None and one.lines:
        groups: dict[str, Decimal] = defaultdict(Decimal)
        for line in counted:
            groups[line.rate] += (-abs(line.amount) if line.kind == DISCOUNT else line.amount) if line.amount is not None else ZERO
        if len(groups) == 1 or all(rate_of(rate) is not None or rate.upper() in NO_TAX for rate in groups):
            expected = sum((base * (rate_of(rate) or ZERO) / 100 for rate, base in groups.items()), ZERO)
            if any(rate_of(rate) is not None for rate in groups) and not _near(expected, one.tax, slack):
                add(WRONG, f"Thuế tính lại là {money(expected.quantize(one.unit, ROUND_HALF_UP), one.currency)}, nhưng hóa đơn ghi {money(one.tax, one.currency)}.")
    for rate, base, tax in rates:
        percent = rate_of(rate)
        if base is None or tax is None:
            continue
        expected = base * (percent or ZERO) / 100
        if (percent is not None or rate.upper() in NO_TAX) and not _near(expected, tax, slack):
            add(WRONG, f"Thuế suất {rate_text(rate)} trên {money(base, one.currency)} phải là {money(expected.quantize(one.unit, ROUND_HALF_UP), one.currency)}, nhưng hóa đơn ghi {money(tax, one.currency)}. Lệch {money(abs(expected - tax), one.currency)}.")
    if rates and one.tax is not None and all(tax is not None for _rate, _base, tax in rates):
        summed = sum((tax for _rate, _base, tax in rates), ZERO)
        if not _near(summed, one.tax, slack):
            add(WRONG, f"Cộng tiền thuế các mức được {money(summed, one.currency)}, nhưng tổng tiền thuế ghi {money(one.tax, one.currency)}.")
    if one.total is None:
        add(WRONG, "Không có tổng thanh toán.")
    elif one.before is not None and one.tax is not None:
        plain_total = one.before + one.tax
        accepted = {plain_total + fees - discount - other for fees in (ZERO, one.fees) for discount in (ZERO, one.discount) for other in (ZERO, one.other)}
        if not any(_near(value, one.total, one.unit) for value in accepted):
            add(WRONG, f"Tiền hàng {money(one.before, one.currency)} cộng thuế {money(one.tax, one.currency)} là {money(plain_total, one.currency)}, nhưng tổng thanh toán ghi {money(one.total, one.currency)}. Lệch {money(abs(plain_total - one.total), one.currency)}.")

    used = {rate_of(rate) for rate in (*(rate for rate, _base, _tax in rates), *(line.rate for line in one.lines))}
    if REDUCED_RATE in used and one.day and one.day > REDUCED_UNTIL and one.relation != "2":
        add(LOOK, f"Dùng thuế suất 8% sau ngày {REDUCED_UNTIL:%d/%m/%Y}. Theo thông tin tra ngày {CHECKED}, mức giảm này chỉ áp dụng đến hết ngày đó. Hãy xác nhận quy định mới nhất.")
    if one.side == "mua" and one.day and one.day >= CASH_FROM and _cash(one) and one.in_dong(one.total) >= CASH_LIMIT:
        one.doubt = True
        add(LOOK, f"Trả bằng tiền mặt, tổng {money(one.in_dong(one.total))}. Theo thông tin tra ngày {CHECKED}, hàng mua từ 5 triệu đồng phải thanh toán không dùng tiền mặt thì mới được khấu trừ thuế GTGT.")
    one.doubt = one.doubt or any(issue.level == WRONG for issue in issues)
    return issues


def _cash(one: Invoice) -> bool:
    paid = fold(one.payment)
    return bool(re.search(r"\btm\b|tien mat", paid)) and not re.search(r"\bck\b|chuyen khoan", paid)


def check_together(found: list[Invoice]) -> list[Issue]:
    issues: list[Issue] = []
    twins: dict[tuple, list[Invoice]] = defaultdict(list)
    cash: dict[tuple, list[Invoice]] = defaultdict(list)
    for one in found:
        if one.replaced or not one.side:
            continue
        if one.total and one.partner_tax and not one.relation:
            twins[one.side, tax_id(one.partner_tax), one.day, one.total].append(one)
        if one.side == "mua" and one.day and one.day >= CASH_FROM and _cash(one) and one.in_dong(one.total) < CASH_LIMIT:
            cash[tax_id(one.seller_tax), one.day].append(one)
    for same in twins.values():
        if len(same) > 1:
            issues.append(Issue(LOOK, same[0].label, f"Cùng ngày, cùng đối tác và cùng số tiền {money(same[0].total, same[0].currency)} với " + ", ".join(one.label[0].lower() + one.label[1:] for one in same[1:]) + ". Có thể đã xuất trùng cho một lần mua bán."))
    for same in cash.values():
        paid = sum((one.in_dong(one.total) for one in same), ZERO)
        if len(same) > 1 and paid >= CASH_LIMIT:
            for one in same:
                one.doubt = True
            issues.append(Issue(LOOK, same[0].label, f"Trong ngày {same[0].day:%d/%m/%Y} có {len(same)} hóa đơn trả tiền mặt của cùng một bên bán, cộng lại {money(paid)}. Khi cộng lại từ 5 triệu đồng, phần thuế này có thể không được khấu trừ (thông tin tra ngày {CHECKED})."))
    return issues
