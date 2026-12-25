"""What the assistant knows about the owner's work, and whether that is enough to start."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from factory.audit import append_event
from factory.clock import now
from factory.files import write_whole
from factory.paths import GUIDELINES_FILE, LEARNING, WORK


@dataclass(frozen=True)
class Area:
    title: str
    needed: int  # facts from the owner, their documents or their mail; 0 means optional
    ask: str


AREAS = {
    "business": Area("Công việc và tổ chức", 3, "Bạn làm nghề gì, ở đâu, giữ vai trò nào?"),
    "offers": Area("Sản phẩm và dịch vụ", 2, "Bạn cung cấp sản phẩm hay dịch vụ gì, giá và điều kiện ra sao?"),
    "people": Area("Người bạn làm việc cùng", 2, "Khách hàng, đối tác hay đồng nghiệp thường gặp là ai, họ hay cần gì?"),
    "process": Area("Quy trình làm việc", 3, "Một việc điển hình diễn ra thế nào, từ lúc bắt đầu đến lúc xong?"),
    "tasks": Area("Việc cần Trợ lý làm", 2, "Việc nào lặp lại nhiều hoặc mất thời gian nhất?"),
    "rules": Area("Quy định và giới hạn", 1, "Điều gì Trợ lý không được tự làm hoặc không được nói?"),
    "voice": Area("Cách viết và xưng hô", 2, "Bạn xưng hô với từng nhóm người như thế nào?"),
    "tools": Area("Công cụ và nơi lưu tài liệu", 0, "Bạn dùng phần mềm nào và lưu tài liệu ở đâu?"),
}
REHEARSAL = "rehearsal"
REHEARSALS_NEEDED = 3
FACT_RE = re.compile(r"^- (?P<text>.+?)\s*\[nguồn:\s*(?P<source>[^\]]+)\]\s*$")
OPEN_RE = re.compile(r"^- Chưa rõ:\s*(.+)$", re.I)
LATER_RE = re.compile(r"^- Hỏi sau:\s*(.+)$", re.I)
RESULT_RE = re.compile(r"^- (Đạt|Chưa đạt):\s*(.+)$", re.I)
WEB_RE = re.compile(r"^https?://", re.I)
OWNER_SOURCES = ("chủ", "email", "thư")


@dataclass
class AreaState:
    own: int = 0
    web: int = 0
    open: list[str] = field(default_factory=list)
    later: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def enough(self, area: Area) -> bool:
        return self.own >= area.needed and not self.open and not self.problems


@dataclass
class Coverage:
    areas: dict[str, AreaState]
    rehearsed: int
    failed: list[str]

    @property
    def problems(self) -> list[str]:
        return [f"{AREAS[key].title}: {one}" for key, state in self.areas.items() for one in state.problems]

    @property
    def empty(self) -> bool:
        return not any(state.own or state.web for state in self.areas.values())

    @property
    def ready(self) -> bool:
        complete = all(state.enough(AREAS[key]) for key, state in self.areas.items() if AREAS[key].needed)
        return complete and not self.problems and self.rehearsed >= REHEARSALS_NEEDED and not self.failed


def _lines(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return []
    return [line.strip() for line in text.splitlines() if line.strip().startswith("- ")]


def _area_state(path: Path) -> AreaState:
    state = AreaState()
    for line in _lines(path):
        if match := OPEN_RE.match(line):
            state.open.append(match.group(1))
            continue
        if match := LATER_RE.match(line):
            state.later.append(match.group(1))
            continue
        match = FACT_RE.match(line)
        if not match:
            state.problems.append(f"chưa ghi nguồn cho “{line[2:80]}”")
            continue
        source = match.group("source").strip()
        if WEB_RE.match(source):
            state.web += 1
        elif source.lower().startswith(OWNER_SOURCES) or Path(source).is_file():
            state.own += 1
        else:
            state.problems.append(f"không tìm thấy nguồn {source}")
    return state


def coverage(folder: Path) -> Coverage:
    results = [match for line in _lines(folder / f"{REHEARSAL}.md") if (match := RESULT_RE.match(line))]
    return Coverage(
        areas={key: _area_state(folder / f"{key}.md") for key in AREAS},
        rehearsed=len(results),
        failed=[one.group(2) for one in results if one.group(1).lower() != "đạt"],
    )


def read_lines(path: Path) -> list[dict]:
    """Every line the assistant works from, as the owner reads and corrects it."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return []
    found = []
    for line in (one.strip() for one in text.splitlines()):
        if not line or line.startswith("#"):
            continue
        fact = FACT_RE.match(line)
        if match := OPEN_RE.match(line):
            found.append({"kind": "open", "text": match.group(1), "line": line})
        elif match := LATER_RE.match(line):
            found.append({"kind": "later", "text": match.group(1), "line": line})
        elif fact:
            found.append({"kind": "fact", "text": fact["text"], "source": fact["source"].strip(), "line": line})
        else:
            found.append({"kind": "other", "text": line.removeprefix("- "), "line": line})
    return found


def _owner_line(text: str) -> str:
    return f"- {' '.join(text.split())} [nguồn: chủ, {now():%d/%m/%Y}]"


def _areas(root: Path, key: str) -> list[Path]:
    """What is in use and, while the assistant is learning, its working copy, so saving that later keeps the owner's change."""
    if key not in AREAS:
        raise ValueError("Không có phần hiểu biết này.")
    return [root / WORK / f"{key}.md", *([root / LEARNING / f"{key}.md"] if (root / LEARNING).is_dir() else [])]


def add_facts(root: Path, key: str, text: str) -> None:
    lines = [_owner_line(one) for one in text.splitlines() if one.strip()]
    if not lines:
        raise ValueError("Hãy viết nội dung trước.")
    for path in _areas(root, key):
        path.parent.mkdir(parents=True, exist_ok=True)
        before = path.read_text(encoding="utf-8-sig").rstrip() if path.is_file() else f"# {AREAS[key].title}\n"
        write_whole(path, "\n".join([before, *lines]) + "\n")
    append_event(root, {"kind": "knowledge_changed", "result": "added", "area": AREAS[key].title, "actor": "owner"})


def change_line(root: Path, key: str, line: str, text: str) -> None:
    """The owner's own words replace a line, also an open question. No words remove it."""
    changed = False
    for path in _areas(root, key):
        rows = path.read_text(encoding="utf-8-sig").splitlines() if path.is_file() else []
        at = next((index for index, one in enumerate(rows) if one.strip() == line), None)
        if at is None:
            continue
        rows[at:at + 1] = [_owner_line(text)] if text.strip() else []
        write_whole(path, "\n".join(rows) + "\n")
        changed = True
    if not changed:
        raise ValueError("Nội dung này vừa thay đổi. Hãy xem lại rồi sửa.")
    append_event(root, {"kind": "knowledge_changed", "result": "changed" if text.strip() else "removed", "area": AREAS[key].title, "actor": "owner"})


def save_guidelines(root: Path, text: str) -> None:
    if not text.strip():
        raise ValueError("Hướng dẫn làm việc không được để trống.")
    for path in (root / GUIDELINES_FILE, *([root / LEARNING / "guidelines.md"] if (root / LEARNING).is_dir() else [])):
        path.parent.mkdir(parents=True, exist_ok=True)
        write_whole(path, text.replace("\r\n", "\n").rstrip() + "\n")
    append_event(root, {"kind": "knowledge_changed", "result": "changed", "area": "Hướng dẫn làm việc", "actor": "owner"})


def draft(root: Path) -> dict | None:
    """What the assistant wants to save, compared with what it uses now. None when there is nothing to decide."""
    folder = root / LEARNING
    if not folder.is_dir():
        return None
    areas = []
    for key, area in AREAS.items():
        old, new = ([one["line"] for one in read_lines(place / f"{key}.md")] for place in (root / WORK, folder))
        areas.append({
            "title": area.title, "added": [one for one in read_lines(folder / f"{key}.md") if one["line"] not in old],
            "removed": [one for one in read_lines(root / WORK / f"{key}.md") if one["line"] not in new],
        })
    areas = [one for one in areas if one["added"] or one["removed"]]
    texts = [path.read_text(encoding="utf-8-sig").strip() if path.is_file() else "" for path in (folder / "guidelines.md", root / GUIDELINES_FILE)]
    if not areas and texts[0] == texts[1]:
        return None
    return {"areas": areas, "guidelines": texts[0] if texts[0] != texts[1] else "", "ready": coverage(folder).ready}


def discard(root: Path) -> None:
    if (root / LEARNING).is_dir():
        shutil.rmtree(root / LEARNING)


def begin(root: Path) -> Path:
    """A working copy. What the assistant already uses stays as it is until the owner accepts."""
    folder = root / LEARNING
    folder.mkdir(parents=True, exist_ok=True)
    for key, area in AREAS.items():
        target = folder / f"{key}.md"
        accepted = root / WORK / f"{key}.md"
        if target.exists():
            continue
        if accepted.is_file():
            shutil.copyfile(accepted, target)
        else:
            target.write_text(f"# {area.title}\n", encoding="utf-8")
    guide = folder / "guidelines.md"
    if not guide.exists() and (root / GUIDELINES_FILE).is_file():
        shutil.copyfile(root / GUIDELINES_FILE, guide)
    return folder


def accept(root: Path) -> Coverage:
    folder = root / LEARNING
    if not folder.is_dir():
        raise ValueError("Chưa có nội dung nào để lưu. Hãy bắt đầu bằng /learn.")
    found = coverage(folder)
    if found.empty:
        raise ValueError("Phần tìm hiểu công việc vẫn còn trống.")
    if found.problems:
        raise ValueError("Có thông tin chưa rõ nguồn, nên chưa lưu được:\n- " + "\n- ".join(found.problems))
    if not (folder / "guidelines.md").is_file():
        raise ValueError("Chưa có learning/guidelines.md, bản hướng dẫn cách làm việc với chủ.")
    target = root / WORK
    target.mkdir(parents=True, exist_ok=True)
    for name in (*AREAS, REHEARSAL):
        if (folder / f"{name}.md").is_file():
            shutil.copyfile(folder / f"{name}.md", target / f"{name}.md")
    shutil.copyfile(folder / "guidelines.md", root / GUIDELINES_FILE)
    shutil.rmtree(folder)
    append_event(root, {"kind": "knowledge_accepted", "result": "ready" if found.ready else "has_gaps", "actor": "owner"})
    return found


def render_coverage(found: Coverage) -> str:
    lines = ["# Trợ lý đã hiểu công việc của bạn đến đâu", "", "| Nội dung | Từ bạn và tài liệu của bạn | Từ Internet | Tình trạng |", "|---|---|---|---|"]
    for key, area in AREAS.items():
        state = found.areas[key]
        if not area.needed and not state.open and not state.problems:
            status = "không bắt buộc" if not state.own else "đủ"
        elif state.enough(area):
            status = "đủ"
        elif not state.own and not state.web:
            status = "chưa có"
        else:
            status = "còn thiếu"
        need = f"/{area.needed}" if area.needed else ""
        lines.append(f"| {area.title} (`{key}.md`) | {state.own}{need} | {state.web} | {status} |")
    lines += ["", f"- Việc đã làm thử: {found.rehearsed}/{REHEARSALS_NEEDED}"]
    lines += [f"- Làm thử chưa đạt: {one}" for one in found.failed]
    for key, area in AREAS.items():
        state = found.areas[key]
        lines += [f"- Cần hỏi về {area.title.lower()}: {one}" for one in state.open]
        if area.needed and state.own < area.needed and not state.open:
            lines.append(f"- Cần hỏi về {area.title.lower()}: {area.ask}")
    lines += [f"- Cần sửa: {one}" for one in found.problems]
    lines += [f"- Có thể hỏi sau, về {AREAS[key].title.lower()}: {one}" for key, state in found.areas.items() for one in state.later]
    lines += ["", "Kết luận: " + ("Trợ lý đã đủ hiểu biết để bắt đầu." if found.ready else "Trợ lý chưa đủ hiểu biết, cần bổ sung những điểm ở trên."), ""]
    return "\n".join(lines)
