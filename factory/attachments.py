"""Documents the owner gives with a message. They wait in inbox/<random>/, and those of a task move into its folder."""

from __future__ import annotations

import re
import secrets
import shutil
from pathlib import Path

from factory.paths import INBOX

MAX_BYTES = 30 * 1024 * 1024
MAX_FILES = 10
# What Claude can really read: through read-doc, or by itself.
READABLE = frozenset({".docx", ".xlsx", ".pptx", ".pdf", ".txt", ".md", ".csv", ".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".xml", ".zip"})
INVOICES = frozenset({".xml", ".zip"})
OLD_OFFICE = {".doc": ".docx", ".xls": ".xlsx", ".ppt": ".pptx", ".rtf": ".docx"}
REF_RE = re.compile(r"(?P<place>[0-9a-f]{16})/(?P<name>[^/\\]+)")
RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.I)


class AttachmentError(ValueError):
    pass


def clean_name(name: str) -> str:
    """A plain file name that Windows accepts, never a path."""
    name = re.sub(r'[<>:"|?*\x00-\x1f\x7f]', " ", re.split(r"[/\\]", name)[-1])
    stem, suffix = Path(name.strip(" .")).stem, Path(name.strip(" .")).suffix.lower()
    stem = " ".join(stem.split())[:100].strip(" .") or "tai-lieu"
    return f"_{stem}{suffix}" if RESERVED.match(stem) else f"{stem}{suffix}"


def save(root: Path, name: str, data: bytes) -> dict:
    name = clean_name(name)
    kind = Path(name).suffix
    if kind in OLD_OFFICE:
        raise AttachmentError(f"Trợ lý chưa đọc được file {kind}. Hãy lưu lại thành {OLD_OFFICE[kind]} rồi gửi.")
    if kind not in READABLE:
        raise AttachmentError(f"Trợ lý chưa đọc được file {kind or 'không có đuôi'}. Bạn gửi được Word, Excel, PowerPoint, PDF, ảnh, file chữ và hóa đơn điện tử (XML hoặc ZIP).")
    if not data:
        raise AttachmentError(f"File {name} đang trống.")
    if len(data) > MAX_BYTES:
        raise AttachmentError(f"File {name} lớn hơn {MAX_BYTES // 1024 // 1024} MB.")
    place = root / INBOX / secrets.token_hex(8)
    place.mkdir(parents=True)
    (place / name).write_bytes(data)
    return {"ref": f"{place.name}/{name}", "name": name}


def find(root: Path, refs: object) -> list[Path]:
    if refs in (None, []):
        return []
    if not isinstance(refs, list) or len(refs) > MAX_FILES:
        raise AttachmentError(f"Mỗi lần chỉ gửi được {MAX_FILES} tài liệu.")
    found = []
    for ref in refs:
        match = REF_RE.fullmatch(ref) if isinstance(ref, str) else None
        path = root / INBOX / match["place"] / match["name"] if match and match["name"] not in {".", ".."} else None
        if not path or not path.is_file():
            raise AttachmentError("Không còn thấy tài liệu gửi kèm. Hãy chọn lại.")
        found.append(path)
    return found


def explain(files: list[str]) -> str:
    """What Claude reads about them. It is told how to open each kind, or it writes a program for it and has to ask the owner."""
    if not files:
        return ""
    lines = ["", "", "Chủ gửi kèm tài liệu:"]
    for one in files:
        kind = Path(one).suffix
        how = f'đọc bằng `.claude/run-factory read-doc "{one}"`' if kind in {".docx", ".xlsx", ".pptx"} else "đọc bằng công cụ Read"
        lines.append(f"- {one} ({'hóa đơn điện tử, dùng skill `/accountant`, hoặc `/expenses` nếu là một khoản chi' if kind in INVOICES else how})")
    return "\n".join(lines)


def move(paths: list[Path], place: Path, taken: frozenset[str]) -> list[str]:
    """Never over a file that is already there, nor under a name the program uses itself."""
    names = []
    for path in paths:
        name, number = path.name, 2
        while name.lower() in taken or (place / name).exists():
            name, number = f"{path.stem} ({number}){path.suffix}", number + 1
        shutil.move(path, place / name)
        path.parent.rmdir()
        names.append(name)
    return names


def forget(root: Path, relative: str) -> None:
    """Deletes one waiting or sent document, given as inbox/<random>/<name> or without the first part."""
    match = REF_RE.fullmatch(relative.removeprefix(f"{INBOX}/"))
    if match:
        shutil.rmtree(root / INBOX / match["place"], ignore_errors=True)
