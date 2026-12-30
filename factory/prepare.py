"""What each kind of job needs before it starts: connections, tools, documents and facts.

The lists are Markdown: jobs/ comes with the program, knowledge/jobs/ is the owner's. They only inform. Nothing here
stops a job or says how to do it.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from factory import connections
from factory.folders import allowed_folders
from factory.page import saved as connected_page
from factory.paths import JOBS, OWN_JOBS, REPO_ROOT
from factory.state import load_state

KEY_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
NEED_RE = re.compile(r"^[-*] (?:(Kết nối|Cho phép gửi|Thư mục|Công cụ|Tài liệu|Thông tin):\s*)?(.+)$")
SECTIONS = {"cần có": "needed", "có thì tốt": "helpful"}
PAGE = "page-facebook"
MARKS = {"yes": "đã có", "no": "còn thiếu", "unknown": "chưa kiểm tra được", "look": "tự đối chiếu"}


@dataclass
class Job:
    title: str = ""
    when: str = ""
    needed: list[tuple[str, str]] = field(default_factory=list)
    helpful: list[tuple[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _files(root: Path) -> dict[str, list[Path]]:
    """The shared list first, then what the owner added to it."""
    found: dict[str, list[Path]] = {}
    for folder in (REPO_ROOT / JOBS, root / OWN_JOBS):
        for path in sorted(folder.glob("*.md")):
            if KEY_RE.fullmatch(path.stem):
                found.setdefault(path.stem, []).append(path)
    return found


def _read(paths: list[Path]) -> Job:
    job = Job()
    for path in paths:
        section = ""
        for line in unicodedata.normalize("NFC", path.read_text(encoding="utf-8-sig", errors="replace")).splitlines():
            line = line.strip()
            if line.startswith("## "):
                section = SECTIONS.get(line[3:].strip().lower(), "notes")
            elif line.startswith("# "):
                job.title = job.title or line[2:].strip()
            elif section in {"needed", "helpful"} and (need := NEED_RE.match(line)):
                getattr(job, section).append((need.group(1) or "", need.group(2)))
            elif line and section:
                job.notes.append(line if line.startswith("- ") else f"- {line}")
            elif line.lower().startswith("dùng khi:"):
                job.when = job.when or line.split(":", 1)[1].strip()
    job.title = job.title or paths[0].stem
    return job


def _connection(root: Path, text: str, known: list[dict] | None) -> tuple[str, str]:
    name = text.split(",")[0].strip(" `.").lower()
    if name == PAGE:
        return ("yes", "") if connected_page(root) else ("no", "chủ kết nối ở trang **Facebook**, theo `docs/facebook-page.md`")
    if name in connections.SERVICES:
        state = connections.service_state(name, known)
    elif known is None:
        state = "unknown"
    else:
        states = [one["state"] for one in known if name.replace("-", " ") in f"{one['name']} {one['url']}".lower().replace("-", " ")]
        state = "connected" if "connected" in states else states[0] if states else "not_connected"
    if state == "connected":
        return "yes", ""
    if state == "unknown":
        return "unknown", "xem ở trang **Kết nối**"
    return "no", "chủ kết nối lại ở trang **Kết nối**" if state in {"needs_sign_in", "error"} else "chủ kết nối ở trang **Kết nối**"


def _state(root: Path, kind: str, text: str, known: list[dict] | None) -> tuple[str, str]:
    if kind == "Kết nối":
        return _connection(root, text, known)
    if kind == "Cho phép gửi":
        return ("no", "chủ bấm **Cho phép gửi** ở trang **Cài đặt**") if load_state(root).kill_switch_on else ("yes", "")
    if kind == "Thư mục" and not allowed_folders(root):
        return "no", "chủ chọn thư mục ở trang **Cài đặt**"
    return "look", ""  # a folder may be allowed and still not be the right one


def listing(root: Path) -> str:
    lines = ["# Các loại việc đã có danh sách chuẩn bị", ""]
    for key, paths in sorted(_files(root).items()):
        job = _read(paths)
        lines.append(f"- `{key}`: {job.title}." + (f" Dùng khi {job.when}" if job.when else ""))
    lines += ["", "Xem một loại việc: `prepare <mã>`. Loại việc chưa có trong danh sách vẫn làm được như bình thường."]
    return "\n".join(lines) + "\n"


def report(root: Path, key: str) -> str:
    files = _files(root)
    if key not in files:
        raise ValueError(f"Chưa có danh sách chuẩn bị cho “{key}”. Các mã đang có: {', '.join(sorted(files))}.")
    job = _read(files[key])
    asks = any(kind == "Kết nối" and not text.lower().startswith(PAGE) for kind, text in (*job.needed, *job.helpful))
    known = connections.list_connections() if asks else []  # starts Claude Code, which takes seconds
    lines, missing = [f"# Chuẩn bị: {job.title}", ""], []
    for title, needs in (("Cần có", job.needed), ("Có thì tốt", job.helpful)):
        if not needs:
            continue
        lines += [f"## {title}", ""]
        for kind, text in needs:
            state, how = _state(root, kind, text, known)
            lines.append(f"- [{MARKS[state]}] {f'{kind}: ' if kind else ''}{text}" + (f" → {how}" if how else ""))
            if state == "no" and needs is job.needed:
                missing.append(f"{kind.lower()} {text.split(',')[0]}" if kind == "Kết nối" else kind.lower())
        lines.append("")
    if job.notes:
        lines += ["## Ghi chú", "", *job.notes, ""]
    lines.append(f"Còn thiếu: {', '.join(missing)}. Hãy làm trước phần không cần đến, rồi báo chủ một lần." if missing
                 else "Trong những mục bắt buộc, chương trình chưa thấy thiếu gì.")
    lines.append("Mục ghi “tự đối chiếu” thì chương trình không biết được, bạn cần tự xem đã có chưa.")
    return "\n".join(lines) + "\n"
