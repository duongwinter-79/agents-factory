"""Folders the owner lets the assistant look in, and a list of the work documents inside them."""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from factory.files import write_whole
from factory.paths import FOLDERS_FILE, INBOX, TASKS
from factory.textnorm import fold

DOCUMENTS = frozenset({
    ".docx", ".xlsx", ".pptx", ".pdf", ".doc", ".xls", ".ppt", ".txt", ".md", ".csv", ".rtf", ".html", ".htm", ".xml", ".zip",
})
SKIP_DIRS = frozenset({
    "node_modules", "appdata", "program files", "program files (x86)", "programdata", "windows", "$recycle.bin",
    "system volume information", "library", "__pycache__", "venv", "site-packages",
})
# Names that suggest passwords, identity papers or pay. They are counted, never listed or read.
PRIVATE_RE = re.compile(
    r"mat khau|password|passwd|credential|secret|private key|recovery code|\botp\b|\bpin\b|cccd|cmnd|can cuoc"
    r"|ho chieu|passport|so tai khoan|sao ke|bank statement|bang luong|payroll|benh an|medical record"
)
MAX_SECONDS = 20
MAX_LISTED = 150


class FolderError(ValueError):
    pass


def _windows_folders() -> list[Path]:
    """Desktop, Documents and Downloads as Windows has them, also when OneDrive moved them."""
    try:
        import winreg
    except ImportError:
        return []
    names = ("Desktop", "Personal", "{374DE290-123F-4565-9164-39C4925E467B}")
    found = []
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        ) as key:
            for name in names:
                try:
                    found.append(Path(os.path.expandvars(winreg.QueryValueEx(key, name)[0])))
                except OSError:
                    continue
    except OSError:
        return []
    return found


def usual_folders() -> list[Path]:
    home = Path.home()
    options = _windows_folders() + [home / "Desktop", home / "Documents", home / "Downloads"]
    if os.environ.get("OneDrive"):
        options.append(Path(os.environ["OneDrive"]))
    kept: list[Path] = []
    for path in options:
        if path.is_dir() and path.resolve() not in {one.resolve() for one in kept}:
            kept.append(path)
    return kept


def allowed_folders(root: Path) -> list[Path]:
    try:
        data = json.loads((root / FOLDERS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [Path(one) for one in data if isinstance(one, str)] if isinstance(data, list) else []


def allow_folder(root: Path, folder: str) -> Path:
    path = Path(os.path.expandvars(folder.strip().strip('"'))).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise FolderError(f"Không tìm thấy thư mục {folder}. Hãy nhập đường dẫn đầy đủ, ví dụ D:\\Cong viec.")
    path = path.resolve()
    if path == path.parent or path == Path.home().resolve():
        raise FolderError("Thư mục này quá rộng. Hãy chọn đúng thư mục chứa tài liệu công việc.")
    current = allowed_folders(root)
    if path not in current:
        current.append(path)
        target = root / FOLDERS_FILE
        target.parent.mkdir(parents=True, exist_ok=True)
        write_whole(target, json.dumps([str(one) for one in current], ensure_ascii=False, indent=2) + "\n")
    return path


def forbid_folder(root: Path, folder: str) -> None:
    kept = [str(one) for one in allowed_folders(root) if str(one) != folder]
    write_whole(root / FOLDERS_FILE, json.dumps(kept, ensure_ascii=False, indent=2) + "\n")


def is_private(path: Path, base: Path) -> bool:
    """Judged below the folder the owner chose, so their own choice of folder is respected."""
    return bool(PRIVATE_RE.search(re.sub(r"[_\-.]+", " ", fold(str(path.relative_to(base))))))


def check_allowed(root: Path, path: Path) -> Path:
    """The real path when it is inside a folder the owner chose and its name is not private."""
    real = path.expanduser().resolve()
    if any(real.is_relative_to((root / one).resolve()) for one in (INBOX, TASKS)):  # the owner handed these over
        return real
    bases = [one.resolve() for one in allowed_folders(root) if real.is_relative_to(one.resolve())]
    if not bases:
        raise FolderError(f"Bạn chưa cho phép Trợ lý xem thư mục chứa file này: {real.parent}")
    if all(is_private(real, base) for base in bases):
        raise FolderError("Tên file cho thấy đây có thể là thông tin riêng tư, nên Trợ lý không đọc.")
    return real


def scan(folder: Path, *, words: str = "", seconds: float = MAX_SECONDS) -> dict:
    """Names, sizes and dates only. No document is opened here."""
    deadline = time.monotonic() + seconds
    wanted = fold(words).split()
    files, private, finished = [], 0, True
    for base, dirs, names in os.walk(folder):
        if time.monotonic() > deadline:
            finished = False
            break
        here = Path(base)
        if ".git" in dirs and here != folder:  # source code, not the owner's documents
            dirs.clear()
            continue
        dirs[:] = [one for one in dirs if not one.startswith((".", "~")) and one.lower() not in SKIP_DIRS]
        for name in names:
            path = here / name
            if name.startswith(("~$", ".")) or path.suffix.lower() not in DOCUMENTS:
                continue
            if is_private(path, folder):
                private += 1
                continue
            if wanted and not all(word in fold(str(path)) for word in wanted):
                continue
            try:
                info = path.stat()
            except OSError:
                continue
            files.append((info.st_mtime, info.st_size, path))
    files.sort(key=lambda one: one[0], reverse=True)
    types: dict[str, int] = {}
    places: dict[str, int] = {}
    for _when, _size, path in files:
        types[path.suffix.lower()] = types.get(path.suffix.lower(), 0) + 1
        place = str(path.parent)
        places[place] = places.get(place, 0) + 1
    return {
        "folder": str(folder),
        "documents": len(files),
        "finished": finished,
        "private_skipped": private,
        "types": dict(sorted(types.items(), key=lambda one: -one[1])),
        "largest_folders": dict(sorted(places.items(), key=lambda one: -one[1])[:15]),
        "newest": [
            {"path": str(path), "changed": f"{datetime.fromtimestamp(when):%Y-%m-%d}", "kb": max(size // 1024, 1)}
            for when, size, path in files[:MAX_LISTED]
        ],
    }
