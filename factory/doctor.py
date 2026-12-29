"""One report: the machine, the setup steps, and anything that is broken."""

from __future__ import annotations

import json
import platform
from pathlib import Path

from factory.facts import FACT_FILES, sample_problem
from factory.init import LOCAL_DIRS
from factory.install import runtime_available, runtime_install_command
from factory.labels import MODES, label
from factory.language import style_problem
from factory.messenger import human_agent_approved
from factory.page import saved as saved_page
from factory.replies import load as load_replies
from factory.replies import outdated_problem
from factory.setup import MARKS, Step, steps
from factory.state import limits_note, load_state

SECRET_MARKERS = ("token", "secret", "password", "api_key", "apikey", "authorization", "bearer")


def _connector_secret_leak(root: Path) -> list[str]:
    leaks: list[str] = []
    for path in sorted((root / "connectors").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key in data if isinstance(data, dict) else ():
            if any(marker in str(key).lower() for marker in SECRET_MARKERS):
                leaks.append(f"File connectors/{path.name} có mục {key}. Hãy xóa mục này, vì không được lưu token trong thư mục của Trợ lý.")
    return leaks


def run_doctor(root: Path, found: list[Step] | None = None) -> dict:
    state = load_state(root)
    problems: list[str] = []
    if state.config_error:
        problems.append(f"File cấu hình bị lỗi, nên Trợ lý đã ngừng trả lời tự động. Chi tiết: {state.config_error}")
    problems += [note for note in (limits_note(state.limits), style_problem(root)) if note]
    problems += _connector_secret_leak(root)
    missing = [name for name in LOCAL_DIRS if not (root / name).exists()]
    if missing:
        problems.append(f"Thiếu thư mục {', '.join(missing)}. Gõ `/setup` để tạo lại.")
    problems += [problem for relative in FACT_FILES if (problem := sample_problem(root, relative))]
    own, broken = load_replies(root)
    problems += [broken] if broken else []
    problems += [f"“{one.questions[0]}”: {problem}" for one in own if one.on and (problem := outdated_problem(root, one))]
    ready = runtime_available()
    return {
        "os": platform.platform(),
        "runtime_ok": ready,
        "runtime_install_command": None if ready else runtime_install_command(),
        "mode": state.mode,
        "kill_switch": "on" if state.kill_switch_on else "off",
        "human_agent_approved": human_agent_approved(root),
        "steps": steps(root) if found is None else found,
        "problems": problems,
        "page": saved_page(root),
    }


def _page_line(page: dict) -> str:
    if not page:
        return "- [chưa kết nối] Tin nhắn trên Page Facebook: Trợ lý chưa đọc và chưa trả lời trực tiếp được. Bạn kết nối ở trang Facebook của Sổ việc."
    return f"- [{'cần xem' if page.get('problem') else 'xong'}] Page Facebook {page['name']}: {page.get('problem') or 'đã kết nối.'}"


def render_doctor(report: dict) -> str:
    lines = [
        "# Kết quả kiểm tra máy",
        "",
        f"- Hệ điều hành: {report['os']}",
        f"- Python: {'đã có' if report['runtime_ok'] else 'chưa có, cài bằng lệnh ' + report['runtime_install_command']}",
        f"- Chế độ: {label(MODES, report['mode'])}",
        f"- Công tắc dừng gửi: {'đang tắt' if report['kill_switch'] == 'off' else 'đang bật'}",
        "",
        "## Các bước cài đặt",
    ]
    lines += [f"- [{MARKS[one.state]}] {one.title}: {one.detail}" for one in report["steps"]]
    lines += [_page_line(report["page"])]
    if report["human_agent_approved"]:
        lines += ["- Thời hạn trả lời trên Messenger: 7 ngày với câu trả lời bạn tự duyệt, 24 giờ với câu trả lời tự động."]
    lines += ["", "## Vấn đề cần xử lý"]
    lines += [f"- {one}" for one in report["problems"]] or ["- Không có."]
    lines += ["", "Kết quả này không hiển thị token, mật khẩu hay nội dung file `.env`.", ""]
    return "\n".join(lines)
