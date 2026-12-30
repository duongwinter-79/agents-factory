"""Orders from the owner's own tables, and which invoices belong to them."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from functools import cached_property, lru_cache
from decimal import Decimal
from pathlib import Path

from factory import tables
from factory.invoices import LOOK, NOTE, ONE, PROMOTION, WRONG, ZERO, Invoice, InvoiceError, Issue, Line, money, plain, rate_of, rate_text, tax_cell, tax_id
from factory.textnorm import fold

COLUMNS = {
    "order": ("so don", "so don hang", "ma don", "ma don hang", "don hang", "so po", "ma po", "po", "so hop dong", "order", "order no", "order number", "order id"),
    "date": ("ngay", "ngay dat", "ngay dat hang", "ngay don hang", "ngay ban", "ngay mua", "order date", "date"),
    "partner": ("khach hang", "ten khach hang", "ten khach", "khach", "nha cung cap", "ten nha cung cap", "doi tac", "ten doi tac", "cong ty", "ten cong ty", "customer", "supplier"),
    "tax_id": ("mst", "ma so thue", "mst khach hang", "ma so thue khach hang", "mst nha cung cap", "tax code"),
    "code": ("ma hang", "ma hang hoa", "ma san pham", "ma sp", "sku", "ma vat tu"),
    "item": ("ten hang", "ten hang hoa", "ten hang hoa dich vu", "hang hoa", "san pham", "ten san pham", "mat hang", "dich vu", "dien giai", "noi dung", "item", "product", "description"),
    "unit": ("dvt", "don vi tinh", "don vi", "unit"),
    "qty": ("so luong", "sl", "so luong dat", "quantity", "qty"),
    "price": ("don gia", "gia", "gia ban", "gia mua", "don gia chua thue", "unit price", "price"),
    "discount": ("chiet khau", "tien chiet khau", "giam gia", "discount"),
    "rate": ("thue suat", "thue suat gtgt", "% thue", "vat"),
    "amount": ("thanh tien", "tien hang", "tien chua thue", "thanh tien chua thue", "tong tien chua thue", "amount"),
    "tax": ("tien thue", "tien thue gtgt", "thue gtgt"),
    "total": ("tong cong", "tong tien", "tong thanh toan", "tong tien thanh toan", "thanh tien sau thue", "total"),
    "invoice": ("so hoa don", "so hd", "hoa don", "hoa don so", "invoice no", "invoice"),
}
NEEDED = (("order", "partner", "tax_id"), ("amount", "total", "price"))
FORMS = re.compile(r"\b(cong ty|cty|ctcp|tnhh|trach nhiem huu han|co phan|cp|mtv|mot thanh vien|1 thanh vien|chi nhanh|doanh nghiep tu nhan|dntn)\b")


@dataclass(eq=False)
class Order:
    number: str
    source: str
    day: date | None = None
    partner: str = ""
    partner_tax: str = ""
    lines: list[Line] = field(default_factory=list)
    total: Decimal | None = None  # with tax, when the table says so
    totals: list[Decimal] = field(default_factory=list)
    invoices: str = ""
    problems: list[Issue] = field(default_factory=list)

    @property
    def label(self) -> str:
        return f"Đơn hàng {self.number}"

    @cached_property
    def names(self) -> frozenset[str]:
        """What its goods are called, worked out once because each order is compared with many invoices."""
        return frozenset(fold(text) for line in self.lines for text in (line.name, line.code) if text)

    @cached_property
    def goods(self) -> Decimal | None:
        amounts = [line.amount for line in self.lines]
        return sum(amounts, ZERO) if amounts and None not in amounts else None

    @property
    def value(self) -> Decimal | None:
        return self.goods if self.goods is not None else self.total


@dataclass
class Match:
    orders: list[Order]
    invoices: list[Invoice]
    how: str  # "ghi rõ" when a file names the other one, "suy ra" when the program inferred it

    @property
    def about(self) -> str:
        return ", ".join(order.label if place == 0 else order.number for place, order in enumerate(self.orders)) + " và " + ", ".join(_low(invoice.label) for invoice in self.invoices)


def _low(text: str) -> str:
    return text[0].lower() + text[1:]


@lru_cache(4096)
def name_key(text: str) -> str:
    return " ".join(re.sub(r"[^\w ]", " ", FORMS.sub(" ", re.sub(r"[^\w ]", " ", fold(text)))).split())


def read(path: Path, chosen: dict[str, str]) -> tuple[list[Order], list[str]]:
    rows, notes = tables.records(path, COLUMNS, NEEDED, chosen)
    if not notes:
        raise InvoiceError(f"{path.name}: không tìm thấy bảng đơn hàng. Bảng cần có cột số đơn hoặc khách hàng, và cột tiền hoặc đơn giá.")
    found: dict[tuple[str, str], Order] = {}
    current: Order | None = None
    for row in rows:
        get = lambda name: tables.words(row.get(name))  # noqa: E731
        has_line = bool(get("item") or get("code") or row.get("qty"))
        # In many tables only the first row of an order repeats the order number and the customer.
        if get("order"):
            number = get("order")
        elif current and has_line and not get("partner") and not get("tax_id"):
            number = current.number
        else:
            number = f"dòng {row['_row']}"
        key = (row["_where"], number)
        order = found.get(key)
        partner, partner_tax = get("partner"), tax_cell(row.get("tax_id"))
        if order is None:
            order = found[key] = Order(number, f"{row['_where']}, dòng {row['_row']}", tables.day(row.get("date")), partner, partner_tax)
        elif partner and order.partner and name_key(partner) != name_key(order.partner):
            order.problems.append(Issue(WRONG, order.label, f"Cùng một số đơn nhưng ghi hai đối tác: “{order.partner}” và “{partner}” (dòng {row['_row']})."))
        order.partner, order.partner_tax, order.day = order.partner or partner, order.partner_tax or partner_tax, order.day or tables.day(row.get("date"))
        if get("invoice") and get("invoice") not in order.invoices:
            order.invoices = f"{order.invoices} {get('invoice')}".strip()
        current = order
        value = {}
        for name, title in (("qty", "số lượng"), ("price", "đơn giá"), ("discount", "chiết khấu"), ("amount", "thành tiền"), ("tax", "tiền thuế"), ("total", "tổng cộng")):
            if name in row:
                value[name] = tables.number(row[name])
                if value[name] is None:
                    order.problems.append(Issue(WRONG, order.label, f"Không đọc được {title} ở dòng {row['_row']}: “{get(name)[:40]}”."))
        qty, price, amount, discount = value.get("qty"), value.get("price"), value.get("amount"), value.get("discount") or ZERO
        title = f"Dòng “{(get('item') or get('code'))[:80]}”" if has_line else f"Dòng {row['_row']}"
        if qty is not None and price is not None:
            right = qty * price - discount
            if "amount" not in row:
                amount = right
                if any(isinstance(row.get(name), str) and re.fullmatch(r"\d{1,3}[.,]\d{3}", row[name].strip()) for name in ("qty",)):
                    order.problems.append(Issue(LOOK, order.label, f"{title}: số lượng “{get('qty')}” được hiểu là {plain(qty)}. Nếu đây là số lẻ thập phân, hãy sửa lại trong bảng."))
            elif amount is not None and abs(right - amount) > ONE:
                order.problems.append(Issue(WRONG, order.label, f"{title}: {plain(qty)} × {money(price)}{f' trừ chiết khấu {money(discount)}' if discount else ''} = {money(right)}, nhưng đơn ghi {money(amount)}. Lệch {money(abs(right - amount))}."))
        rate = row.get("rate")
        rate = f"{tables.words(rate * 100 if rate < 1 else rate)}%" if isinstance(rate, Decimal) else get("rate")
        if has_line or amount is not None:
            order.lines.append(Line(get("item") or get("code"), get("code"), get("unit"), "1", qty, price, discount, amount, rate, value.get("tax")))
        if value.get("total") is not None:
            order.totals.append(value["total"])
    for order in found.values():
        order.total = tables.once(order.totals, order.goods)
    return list(found.values()), notes


# --- matching -------------------------------------------------------------------------------------


def same_partner(order: Order, one: Invoice) -> bool | None:
    """None when there is nothing to compare."""
    if order.partner_tax and one.partner_tax:
        return tax_id(order.partner_tax) == tax_id(one.partner_tax)
    first, second = name_key(order.partner), name_key(one.partner)
    if not first or not second:
        return None
    return first == second or f" {first} " in f" {second} " or f" {second} " in f" {first} "


def _same_money(order: Order, one: Invoice) -> bool:
    slack = Decimal(max(1, len(one.lines)))
    return any(mine is not None and theirs is not None and abs(mine - theirs) <= slack for mine in (order.goods, order.total) for theirs in (one.net, one.total))


def _named_in_order(order: Order, found: list[Invoice]) -> list[Invoice]:
    result = []
    for text in re.findall(r"(?<![\w])0*(\d+)(?![\w])", order.invoices):
        same = [one for one in found if one.number.lstrip("0") == text]
        if len(same) > 1:  # each seller counts from one, so the symbol or the partner decides
            same = [one for one in same if one.symbol and one.symbol.upper() in order.invoices.upper()] or [one for one in same if same_partner(order, one)]
        result += same if len(same) == 1 else []
    return result


def _naming(order: Order, found: list[Invoice], texts: list[str]) -> list[int]:
    """Places of the invoices whose text names this order."""
    number = order.number.casefold()
    if number.startswith("dòng ") or len(number) < 3 or (number.isdigit() and len(number) < 5):  # "100" is in many texts
        return []
    whole = re.compile(rf"(?<![\w-]){re.escape(number)}(?![\w-])")
    return [index for index, text in enumerate(texts) if number in text and whole.search(text) and same_partner(order, found[index]) is not False]


def _share_goods(order: Order, one: Invoice) -> bool:
    return not order.names.isdisjoint(one.names)


def match(orders: list[Order], found: list[Invoice]) -> tuple[list[Match], list[Order], list[Invoice]]:
    """(matches, orders without an invoice, invoices without an order)."""
    usable = [one for one in found if one.side and not one.replaced]
    links: list[tuple[int, int]] = []
    texts = [one.texts.casefold() for one in usable]
    at = {id(one): index for index, one in enumerate(usable)}
    for place, order in enumerate(orders):
        named = _named_in_order(order, usable)
        links += [(place, at[id(one)]) for one in named]
        links += [(place, index) for index in _naming(order, usable, texts)]
    # An adjustment goes with the invoice it adjusts.
    for index, one in enumerate(usable):
        if one.relation == "2" and one.related[1]:
            for place, other in list(links):
                if usable[other].number.lstrip("0") == one.related[1] and tax_id(usable[other].seller_tax) == tax_id(one.seller_tax):
                    links.append((place, index))
    how = dict.fromkeys(links, "ghi rõ")

    def infer(test) -> None:
        """Only when each side has exactly one candidate, so nothing is picked by chance."""
        used_orders, used = {one for one, _other in how}, {other for _one, other in how}
        free_orders = [place for place in range(len(orders)) if place not in used_orders]
        free = [index for index in range(len(usable)) if index not in used]
        fits = [(place, index) for place in free_orders for index in free if test(orders[place], usable[index])]
        per_order, per_invoice = Counter(one for one, _other in fits), Counter(other for _one, other in fits)
        for place, index in fits:
            if per_order[place] == 1 and per_invoice[index] == 1:
                how[place, index] = "suy ra"

    infer(lambda order, one: same_partner(order, one) is True and _same_money(order, one))
    infer(lambda order, one: same_partner(order, one) is True and _share_goods(order, one))

    linked_orders, linked = {one for one, _other in how}, {other for _one, other in how}
    parent = {("o", place): ("o", place) for place in range(len(orders))} | {("i", index): ("i", index) for index in range(len(usable))}

    def top(node):
        while parent[node] != node:
            node = parent[node]
        return node

    for place, index in how:
        parent[top(("i", index))] = top(("o", place))
    groups: dict[tuple, tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
    for kind, place in parent:
        groups[top((kind, place))][kind == "i"].append(place)
    matches = [
        Match([orders[place] for place in mine], [usable[index] for index in theirs], "suy ra" if any(how.get((place, index)) == "suy ra" for place in mine for index in theirs) else "ghi rõ")
        for mine, theirs in groups.values() if mine and theirs
    ]
    return (
        matches,
        [one for place, one in enumerate(orders) if place not in linked_orders],
        [one for index, one in enumerate(usable) if index not in linked],
    )


@dataclass
class _Sum:
    name: str
    unit: str = ""
    qty: Decimal | None = ZERO
    amount: Decimal | None = ZERO
    rates: set[str] = field(default_factory=set)

    def add(self, line: Line) -> None:
        self.qty = None if self.qty is None or line.qty is None else self.qty + line.qty
        self.amount = None if self.amount is None or line.amount is None else self.amount + line.amount
        self.unit = self.unit or line.unit
        if line.rate:
            self.rates.add(rate_text(line.rate))

    @property
    def price(self) -> Decimal | None:
        return self.amount / self.qty if self.qty and self.amount is not None else None


def _by_item(lines: list[Line], known: dict[str, _Sum] | None = None) -> dict[str, _Sum]:
    """Same code or same name is the same item. known: the other side, whose keys are used when they fit."""
    result: dict[str, _Sum] = {}
    for line in lines:
        if line.kind in {PROMOTION, NOTE} or not line.name:
            continue
        code, name = f"mã {fold(line.code)}" if line.code else "", fold(line.name)
        key = next((one for one in (code, name) if one and known and one in known), None)
        if key is None and known:
            close = [one for one, other in known.items() if f" {name} " in f" {fold(other.name)} " or f" {fold(other.name)} " in f" {name} "]
            key = close[0] if len(close) == 1 else None
        key = key or code or name
        result.setdefault(key, _Sum(line.name)).add(line)
    return result


def compare(one: Match) -> list[Issue]:
    issues: list[Issue] = []

    def add(level: str, text: str) -> None:
        issues.append(Issue(level, one.about, text))

    if one.how == "suy ra":
        add(LOOK, "Hai bên không ghi số của nhau. Trợ lý ghép theo khách hàng, số tiền hoặc tên hàng, nên bạn cần xác nhận.")
    for order in one.orders:
        for invoice in one.invoices:
            if same_partner(order, invoice) is False:
                add(WRONG, f"{order.label} là của “{order.partner or order.partner_tax}”, nhưng {_low(invoice.label)} ghi “{invoice.partner}” (mã số thuế {invoice.partner_tax or 'không có'}).")
            if order.day and invoice.day and invoice.day < order.day:
                add(LOOK, f"{invoice.label} lập ngày {invoice.day:%d/%m/%Y}, trước ngày đặt hàng {order.day:%d/%m/%Y}.")
    if any(invoice.currency != "VND" for invoice in one.invoices):
        add(LOOK, "Hóa đơn dùng ngoại tệ, nên Trợ lý chưa so số tiền với đơn hàng.")
        return issues

    ordered = _by_item([line for order in one.orders for line in order.lines])
    # An adjustment that changes only money must not count as goods delivered again.
    invoiced = _by_item([line for invoice in one.invoices for line in invoice.lines if line.kind != "3"], ordered)
    goods = [order.goods for order in one.orders]
    mine = sum(goods, ZERO) if goods and None not in goods else None
    totals = [order.total for order in one.orders]
    mine_total = sum(totals, ZERO) if totals and None not in totals else None
    net = sum((invoice.net or ZERO for invoice in one.invoices), ZERO)
    total = sum((invoice.total or ZERO for invoice in one.invoices), ZERO)
    slack = Decimal(max(1, sum(len(invoice.lines) for invoice in one.invoices)))
    taxed = _prices_with_tax(ordered, invoiced, mine, net, total, slack)
    found = False
    if ordered and invoiced and any(key in ordered for key in invoiced):
        for key, want in ordered.items():
            have = invoiced.get(key)
            if have is None:
                add(LOOK, f"“{want.name}” có trong đơn ({plain(want.qty)} {want.unit}".rstrip() + ") nhưng chưa có trên hóa đơn.")
                found = True
                continue
            if want.unit and have.unit and fold(want.unit) != fold(have.unit):
                add(LOOK, f"“{want.name}”: đơn tính theo {want.unit}, hóa đơn tính theo {have.unit}, nên Trợ lý không so số lượng.")
                found = True
                continue
            if want.qty is not None and have.qty is not None and want.qty != have.qty:
                more = have.qty > want.qty
                add(WRONG if more else LOOK, f"“{want.name}”: đơn đặt {plain(want.qty)}, hóa đơn ghi {plain(have.qty)}. " + ("Hóa đơn ghi thừa " + plain(have.qty - want.qty) if more else "Còn thiếu " + plain(want.qty - have.qty) + ", có thể do giao nhiều lần") + ".")
                found = True
            if want.price is not None and have.price is not None:
                theirs = have.price * (1 + _percent(have) / 100) if taxed else have.price
                if abs(want.price - theirs) * min(abs(want.qty), abs(have.qty)) > slack and abs(want.price - theirs) > Decimal("0.5"):
                    note = " đã gồm thuế" if taxed else ""
                    add(WRONG, f"“{want.name}”: đơn giá trong đơn là {money(want.price.quantize(ONE))}{note}, trên hóa đơn là {money(theirs.quantize(ONE))}{note}.")
                    found = True
            if want.rates and have.rates and want.rates != have.rates:
                add(LOOK, f"“{want.name}”: thuế suất trong đơn là {', '.join(sorted(want.rates))}, trên hóa đơn là {', '.join(sorted(have.rates))}.")
        for key, have in invoiced.items():
            if key not in ordered:
                add(WRONG, f"“{have.name}” có trên hóa đơn ({plain(have.qty)} {have.unit}".rstrip() + f", {money(have.amount)}) nhưng không có trong đơn.")
                found = True
    if not found:
        pairs = [(left, right) for left, right in ((mine, total if taxed else net), (mine_total, total)) if left is not None]
        if pairs and not any(abs(left - right) <= slack for left, right in pairs):
            left, right = pairs[0]
            add(WRONG, f"Tổng tiền trong đơn là {money(left)}, trên hóa đơn là {money(right)}. Lệch {money(abs(left - right))}.")
        elif not pairs:
            add(LOOK, "Đơn không có đủ số tiền để so với hóa đơn.")
        if ordered and invoiced and not any(key in ordered for key in invoiced):
            add(LOOK, "Tên hàng trong đơn và trên hóa đơn khác nhau, nên Trợ lý chỉ so được tổng tiền.")
    return issues


def _percent(one: _Sum) -> Decimal:
    return next((value for text in one.rates if (value := rate_of(text)) is not None), ZERO) if len(one.rates) == 1 else ZERO


def _prices_with_tax(ordered: dict[str, _Sum], invoiced: dict[str, _Sum], mine: Decimal | None, net: Decimal, total: Decimal, slack: Decimal) -> bool:
    """Whether the order's prices already include VAT. Read from the figures, because tables rarely say so."""
    if mine is not None and net != total:
        if abs(mine - net) <= slack:
            return False
        if abs(mine - total) <= slack:
            return True
    both = [(ordered[key].price, one.price, _percent(one)) for key, one in invoiced.items() if key in ordered and ordered[key].price and one.price]
    without = sum(abs(want - have) <= 1 for want, have, _rate in both)
    within = sum(rate > 0 and abs(want - have * (1 + rate / 100)) <= 1 for want, have, rate in both)
    return within > without
