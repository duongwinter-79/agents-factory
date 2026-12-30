"""Papers to print and sign, as Word files written without extra software.

Dates and signatures stay blank: whoever signs fills them in on the day they sign, so no paper is ever backdated here.
"""

from __future__ import annotations

import io
import re
import zipfile
from xml.sax.saxutils import escape

DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
BLANK = "." * 60
SIGN_DATE = "Ngày ...... tháng ...... năm ............"


def _group(value: int, full: bool) -> str:
    """Three digits. full: digits came before, so the hundreds are read even when they are zero."""
    hundreds, tens, ones = value // 100, value // 10 % 10, value % 10
    words = [DIGITS[hundreds], "trăm"] if hundreds or full else []
    if tens > 1:
        words += [DIGITS[tens], "mươi"]
    elif tens == 1:
        words.append("mười")
    elif ones and words:
        words.append("linh")
    if ones:
        words.append("mốt" if ones == 1 and tens > 1 else "lăm" if ones == 5 and tens else DIGITS[ones])
    return " ".join(words)


def _read(value: int, full: bool = False) -> str:
    words = []
    if value >= 10**9:
        words += [_read(value // 10**9, full), "tỷ"]
        value, full = value % 10**9, True
    for size, name in ((10**6, "triệu"), (1000, "nghìn"), (1, "")):
        if part := value // size % 1000:
            words += [_group(part, full), name]
        full = full or bool(part)
    return " ".join(one for one in words if one)


def in_words(amount: int) -> str:
    """1.250.000 is "Một triệu hai trăm năm mươi nghìn đồng"."""
    text = _read(amount) or DIGITS[0]
    return f"{text[0].upper()}{text[1:]} đồng"


# --- Word -----------------------------------------------------------------------------------------

_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006"
_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _line(text: str, *, bold: bool = False, middle: bool = False, size: int = 26) -> str:
    clean = escape(re.sub(r"[\x00-\x1f\ufffe\uffff]", " ", text))
    look = f'<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>{"<w:b/>" if bold else ""}<w:sz w:val="{size}"/></w:rPr>'
    place = f'<w:pPr><w:spacing w:after="120"/>{"<w:jc w:val=" + chr(34) + "center" + chr(34) + "/>" if middle else ""}</w:pPr>'
    return f'<w:p>{place}<w:r>{look}<w:t xml:space="preserve">{clean}</w:t></w:r></w:p>'


def _signatures(people: list[str]) -> str:
    wide = 9600 // len(people)
    cells = "".join(
        f'<w:tc><w:tcPr><w:tcW w:w="{wide}" w:type="dxa"/></w:tcPr>{_line(one, bold=True, middle=True, size=22)}{_line("(Ký, họ tên)", middle=True, size=20)}{_line("") * 3}</w:tc>'
        for one in people
    )
    grid = f'<w:gridCol w:w="{wide}"/>' * len(people)
    return f'<w:tbl><w:tblPr><w:tblW w:w="9600" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid><w:tr>{cells}</w:tr></w:tbl>'


def document(company: list[str], title: str, lines: list[str], people: list[str]) -> bytes:
    body = "".join(_line(one, bold=not place) for place, one in enumerate(company))
    body += _line("") + _line(title, bold=True, middle=True, size=32) + _line(SIGN_DATE, middle=True) + _line("")
    body += "".join(_line(one) for one in lines) + _line("") + _signatures(people) + _line("")
    page = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", f'{_HEAD}<Types xmlns="{_PACKAGE}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                         '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", f'{_HEAD}<Relationships xmlns="{_PACKAGE}/relationships"><Relationship Id="rId1" Type="{_OFFICE}/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml", f'{_HEAD}<w:document xmlns:w="{_W}"><w:body>{body}{page}</w:body></w:document>')
    return out.getvalue()
