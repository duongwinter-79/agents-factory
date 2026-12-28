from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

ATTEMPTS = 50


def replace_file(source: Path, target: Path) -> None:
    """Windows refuses to replace a file while another job has it open, which lasts milliseconds."""
    for attempt in range(ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == ATTEMPTS - 1:
                raise
            time.sleep(0.02)


def read_json_lines(path: Path) -> tuple[list[dict], int]:
    """(records, damaged lines). Lines are split as bytes, so one bad byte or an odd separator costs one line only."""
    try:
        lines = path.read_bytes().split(b"\n")
    except OSError:
        return [], 0
    records: list[dict] = []
    damaged = 0
    for line in lines:
        if not line.strip():
            continue
        try:
            item = json.loads(line.decode("utf-8-sig"))
        except ValueError:
            item = None
        if isinstance(item, dict):
            records.append(item)
        else:
            damaged += 1
    return records, damaged


def write_whole(path: Path, text: str) -> None:
    """Readers see the old file or the new one, never half of either."""
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        replace_file(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
