"""Whole tables from Excel and CSV: every row, with numbers kept exact. And a plain Excel file to hand back."""

from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from factory.documents import ERRORS, MAX_FILE, DocumentError, decode, sheets
from factory.textnorm import fold

Cell = str | Decimal
HEADER_WITHIN = 30
SUMMARY = re.compile(r"(tong|cong|tong cong|tong tien|tong so|total|grand total)( \(.*\))?:?")


def number(value: object) -> Decimal | None:
    """1.234.567 and 1,234,567.5 both occur. One separator before exactly three digits separates thousands."""
    if isinstance(value, Decimal):
        return value
    text = re.sub(r"(?i)vnd|vnđ|đồng|[₫đ%\s\u00a0\u202f]", "", str(value or ""))
    negative = text.startswith("-") or (text.startswith("(") and text.endswith(")"))
    text = text.strip("()-+")
    if not re.fullmatch(r"\d[\d.,]*", text):
        return None
    marks = [one for one in text if one in ".,"]
    if len(set(marks)) == 2:
        decimal = marks[-1]
        if marks.count(decimal) > 1:
            return None
        text = text.replace("," if decimal == "." else ".", "").replace(decimal, ".")
    elif marks:
        groups = text.split(marks[0])
        if all(len(one) == 3 for one in groups[1:]) and 1 <= len(groups[0]) <= 3 and groups[0] != "0":
            text = "".join(groups)
        elif len(groups) == 2:
            text = ".".join(groups)
        else:
            return None
    try:
        found = Decimal(text)
    except InvalidOperation:
        return None
    return -found if negative else found


def day(value: object) -> date | None:
    try:
        if isinstance(value, Decimal):
            return date(1899, 12, 30) + timedelta(days=int(value)) if 20_000 < value < 80_000 else None
        text = str(value or "").strip()
        if match := re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text):
            return date(*map(int, match.groups()))
        if match := re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", text):
            return date(int(match[3]), int(match[2]), int(match[1]))
    except (ValueError, OverflowError):
        pass
    return None


def once(values: list[Decimal], goods: Decimal | None) -> Decimal | None:
    """The sum, unless each line of an order repeats the total of the whole order."""
    if len(values) > 1 and len(set(values)) == 1 and goods is not None and goods - 1 <= values[0] <= goods * Decimal("1.11"):
        return values[0]
    return sum(values, Decimal(0)) if values else None


def words(value: object) -> str:
    """A number stored as 1001.0 is the text 1001."""
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return " ".join(str(value or "").split())


def _csv(data: bytes) -> list[list[Cell]]:
    text = decode(data)
    lines = [line for line in text.splitlines() if line.strip()][:HEADER_WITHIN]

    def fits(mark: str) -> tuple[int, int]:
        """The separator splits most lines the same way. A title above the table has none."""
        counts = [line.count(mark) for line in lines]
        return max(((counts.count(one), one) for one in counts if one), default=(0, 0))

    mark = max(";\t,", key=fits)
    return [list(row) for row in csv.reader(io.StringIO(text), delimiter=mark)]


def load(path: Path) -> list[tuple[str, list[list[Cell]]]]:
    """[(sheet, rows)]. A CSV file is one sheet without a name."""
    kind = path.suffix.lower()
    try:
        if path.stat().st_size > MAX_FILE:
            raise DocumentError(f"File {path.name} quá lớn để đọc.")
        if kind == ".csv":
            return [("", _csv(path.read_bytes()))]
        if kind != ".xlsx":
            raise DocumentError(f"Bảng phải là file .xlsx hoặc .csv, không phải {path.name}.")
        with zipfile.ZipFile(path) as archive:
            return [(name, rows) for name, rows in sheets(archive)]
    except DocumentError:
        raise
    except (*ERRORS, csv.Error) as exc:
        raise DocumentError(f"Không mở được bảng {path.name}. File có thể bị hỏng hoặc đặt mật khẩu.") from exc


def records(path: Path, names: dict[str, tuple[str, ...]], needed: tuple[tuple[str, ...], ...], chosen: dict[str, str]) -> tuple[list[dict], list[str]]:
    """Rows as {field: cell} plus "_row", and what was understood of the columns.

    names: accepted headings of each field, without accents. needed: at least one field of each group must be there.
    chosen: headings the assistant names itself when a file uses other words.
    """
    wanted = {fold(heading).strip(): field for field, heading in chosen.items()}
    spelled = {heading: field for field, headings in names.items() for heading in headings}
    found, notes = [], []
    for sheet, rows in load(path):
        for start, row in enumerate(rows[:HEADER_WITHIN]):
            columns: dict[str, int] = {}
            for place, cell in enumerate(row):
                heading = re.sub(r"\s*\((vnd|dong|d|%)\)$", "", " ".join(fold(words(cell)).replace("*", " ").split()))
                field = wanted.get(heading) or (spelled.get(heading) if spelled.get(heading) not in chosen else None)
                if field and field not in columns:
                    columns[field] = place
            if all(any(field in columns for field in group) for group in needed):
                break
        else:
            continue
        where = path.name + (f", trang {sheet}" if sheet else "")
        unused = [words(cell) for place, cell in enumerate(row) if words(cell) and place not in columns.values()]
        notes.append(f"{where}: dùng các cột " + ", ".join(words(row[place]) for place in sorted(columns.values())) + (f". Không dùng: {', '.join(unused)}" if unused else ""))
        for number_, cells in enumerate(rows[start + 1:], start + 2):
            one = {field: cells[place] for field, place in columns.items() if place < len(cells) and words(cells[place])}
            if one and not any(isinstance(cell, str) and SUMMARY.fullmatch(" ".join(fold(cell).split())) for cell in cells):
                found.append({**one, "_row": number_, "_where": where})
    return found, notes


# --- an Excel file, written without extra software ------------------------------------------------

_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_LINKS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006"
_STYLES = (
    f'{_HEAD}<styleSheet xmlns="{_MAIN}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
    '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
    '<cellXfs count="3"><xf/><xf fontId="1" applyFont="1"/><xf numFmtId="4" applyNumberFormat="1"/></cellXfs></styleSheet>'
)


def _letters(place: int) -> str:
    text = ""
    while place >= 0:
        place, rest = place // 26 - 1, place % 26
        text = chr(65 + rest) + text
    return text


def _cell(place: str, value: object, bold: bool) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, (Decimal, int)) and not isinstance(value, bool):
        return f'<c r="{place}" s="2"><v>{value:f}</v></c>' if isinstance(value, Decimal) else f'<c r="{place}"><v>{value}</v></c>'
    text = value.strftime("%d/%m/%Y") if isinstance(value, date) else re.sub(r"[\x00-\x08\x0b-\x1f\ufffe\uffff]", " ", str(value))
    # Text stays text, so a name that starts with "=" is never run as a formula.
    return f'<c r="{place}" t="inlineStr"{" s=" + chr(34) + "1" + chr(34) if bold else ""}><is><t xml:space="preserve">{escape(text[:32_000])}</t></is></c>'


def workbook(pages: list[tuple[str, list[str], list[list[object]]]]) -> bytes:
    """pages: (name, headings, rows)."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        numbers = range(1, len(pages) + 1)
        archive.writestr("[Content_Types].xml", f'{_HEAD}<Types xmlns="{_PACKAGE}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                         '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                         + "".join(f'<Override PartName="/xl/worksheets/sheet{one}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for one in numbers) + "</Types>")
        archive.writestr("_rels/.rels", f'{_HEAD}<Relationships xmlns="{_PACKAGE}/relationships"><Relationship Id="rId1" Type="{_LINKS}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/workbook.xml", f'{_HEAD}<workbook xmlns="{_MAIN}" xmlns:r="{_LINKS}"><sheets>'
                         + "".join(f'<sheet name={quoteattr(name[:31])} sheetId="{one}" r:id="rId{one}"/>' for one, (name, _headings, _rows) in zip(numbers, pages)) + "</sheets></workbook>")
        archive.writestr("xl/_rels/workbook.xml.rels", f'{_HEAD}<Relationships xmlns="{_PACKAGE}/relationships">'
                         + "".join(f'<Relationship Id="rId{one}" Type="{_LINKS}/worksheet" Target="worksheets/sheet{one}.xml"/>' for one in numbers)
                         + f'<Relationship Id="rId{len(pages) + 1}" Type="{_LINKS}/styles" Target="styles.xml"/></Relationships>')
        archive.writestr("xl/styles.xml", _STYLES)
        for one, (_name, headings, rows) in zip(numbers, pages):
            wide = "".join(f'<col min="{place + 1}" max="{place + 1}" width="{min(60, max(12, *(len(words(row[place])) + 2 for row in [headings, *rows[:200]] if place < len(row)))):d}" customWidth="1"/>' for place in range(len(headings)))
            body = "".join(f'<row r="{line}">' + "".join(_cell(f"{_letters(place)}{line}", value, line == 1) for place, value in enumerate(row)) + "</row>" for line, row in enumerate([headings, *rows], 1))
            archive.writestr(f"xl/worksheets/sheet{one}.xml", f'{_HEAD}<worksheet xmlns="{_MAIN}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{wide}</cols><sheetData>{body}</sheetData></worksheet>')
    return out.getvalue()
