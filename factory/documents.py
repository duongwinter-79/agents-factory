"""Plain text from Word, Excel, PowerPoint and text files, without extra software."""

from __future__ import annotations

import re
import zipfile
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

MAX_PART = 40 * 1024 * 1024
MAX_FILE = 60 * 1024 * 1024
MAX_CHARS = 40_000
MAX_ROWS = 200
TEXT_TYPES = frozenset({".txt", ".md", ".csv"})
ERRORS = (OSError, zipfile.BadZipFile, KeyError, ElementTree.ParseError, ValueError, RuntimeError)


class DocumentError(ValueError):
    pass


def _name(node: ElementTree.Element) -> str:
    return node.tag.rsplit("}", 1)[-1]


def _part(archive: zipfile.ZipFile, name: str) -> ElementTree.Element:
    if archive.getinfo(name).file_size > MAX_PART:
        raise DocumentError("File này quá lớn để đọc.")
    data = archive.read(name)
    # Office files never declare a document type. One that does may expand without end.
    if b"<!DOCTYPE" in data[:4096] or b"<!ENTITY" in data[:4096]:
        raise DocumentError("File này có cấu trúc bất thường, nên Trợ lý không đọc.")
    return ElementTree.fromstring(data)


def _numbered(archive: zipfile.ZipFile, pattern: str) -> list[str]:
    found = [(int(match.group(1)), name) for name in archive.namelist() if (match := re.fullmatch(pattern, name))]
    return [name for _number, name in sorted(found)]


def _paragraph(node: ElementTree.Element) -> str:
    parts = []
    for one in node.iter():
        if _name(one) == "t":
            parts.append(one.text or "")
        elif _name(one) in {"tab", "br"}:
            parts.append(" ")
    return "".join(parts).strip()


def _docx(archive: zipfile.ZipFile) -> str:
    lines = []

    def walk(node: ElementTree.Element) -> None:
        for child in node:
            kind = _name(child)
            if kind == "p":
                lines.append(_paragraph(child))
            elif kind == "tr":
                cells = [_paragraph(cell) for cell in child if _name(cell) == "tc"]
                lines.append(" | ".join(cells))
            else:
                walk(child)

    walk(_part(archive, "word/document.xml"))
    return "\n".join(line for line in lines if line.strip(" |"))


def _pptx(archive: zipfile.ZipFile) -> str:
    lines = []
    for number, name in enumerate(_numbered(archive, r"ppt/slides/slide(\d+)\.xml"), 1):
        lines.append(f"[Trang chiếu {number}]")
        lines += [text for one in _part(archive, name).iter() if _name(one) == "p" and (text := _paragraph(one))]
    return "\n".join(lines)


def _xlsx(archive: zipfile.ZipFile) -> str:
    shared = []
    if "xl/sharedStrings.xml" in archive.namelist():
        shared = [
            "".join(one.text or "" for one in item.iter() if _name(one) == "t")
            for item in _part(archive, "xl/sharedStrings.xml")
        ]
    names = [
        one.get("name") or "" for one in _part(archive, "xl/workbook.xml").iter() if _name(one) == "sheet"
    ]
    lines = []
    for index, part in enumerate(_numbered(archive, r"xl/worksheets/sheet(\d+)\.xml")):
        lines.append(f"[Trang tính {names[index] if index < len(names) else index + 1}]")
        rows = [one for one in _part(archive, part).iter() if _name(one) == "row"]
        for row in rows[:MAX_ROWS]:
            cells = []
            for cell in row:
                value = next((one.text or "" for one in cell if _name(one) == "v"), "")
                if cell.get("t") == "s" and value.isdigit() and int(value) < len(shared):
                    value = shared[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = _paragraph(cell)
                cells.append(value.strip())
            if any(cells):
                lines.append(" | ".join(cells))
        if len(rows) > MAX_ROWS:
            lines.append(f"[Còn {len(rows) - MAX_ROWS} dòng chưa hiện]")
    return "\n".join(lines)


def _decode(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1258", errors="replace")


def _html(data: bytes) -> str:
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", _decode(data))
    text = unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<(?:br|/p|/tr|/li|/h\d|/div)[^>]*>", "\n", text)))
    return "\n".join(line for raw in text.splitlines() if (line := " ".join(raw.split())))


OFFICE = {".docx": _docx, ".xlsx": _xlsx, ".pptx": _pptx}


def read_document(path: Path) -> str:
    kind = path.suffix.lower()
    if kind == ".pdf":
        raise DocumentError("Đây là file PDF. Hãy đọc trực tiếp bằng công cụ Read.")
    if kind not in OFFICE and kind not in TEXT_TYPES and kind not in {".html", ".htm"}:
        raise DocumentError(f"Trợ lý chưa đọc được file {kind or 'không có đuôi'}. Nếu là file Word hay Excel đời cũ, hãy lưu lại thành .docx hoặc .xlsx.")
    try:
        if path.stat().st_size > MAX_FILE:
            raise DocumentError("File này quá lớn để đọc.")
        if kind in OFFICE:
            with zipfile.ZipFile(path) as archive:
                text = OFFICE[kind](archive)
        else:
            data = path.read_bytes()
            text = _html(data) if kind in {".html", ".htm"} else _decode(data)
    except DocumentError:
        raise
    except ERRORS as exc:
        raise DocumentError(f"Không mở được file này. File có thể bị hỏng, đặt mật khẩu hoặc đang ở trên đám mây. ({type(exc).__name__})") from exc
    if not text.strip():
        raise DocumentError("File này không có chữ. Có thể nội dung là hình ảnh.")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n[File dài hơn {MAX_CHARS} ký tự, phần còn lại chưa hiện]"
    return text
