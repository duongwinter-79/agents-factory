from __future__ import annotations

from pathlib import Path

INBOX = "inbox"
ADS_DROP = "ads"


def list_drop_files(folder: Path, suffix: str) -> list[Path]:
    if not folder.is_dir():
        return []
    wanted = suffix.lower()
    files = [
        path
        for path in folder.iterdir()
        if path.is_file()
        and path.suffix.lower() == wanted
        and path.name.lower() != "readme.md"
        and not path.name.startswith(".")
    ]
    files.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return files


def resolve_drop_file(
    root: Path,
    folder_name: str,
    suffix: str,
    given: str | None,
) -> tuple[Path | None, str | None]:
    folder = root / folder_name
    if given:
        raw = Path(given)
        candidates = []
        if raw.is_absolute():
            candidates.append(raw)
        else:
            candidates.append(folder / raw.name)
            candidates.append(root / raw)
            candidates.append(raw)
        for path in candidates:
            if path.is_file():
                return path, None
        return None, "missing"
    files = list_drop_files(folder, suffix)
    if not files:
        return None, "empty"
    return files[0], None
