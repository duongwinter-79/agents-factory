"""The steps from a fresh copy of the project to a working assistant, and which one comes next."""

from __future__ import annotations

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from factory import connections
from factory.files import write_whole
from factory.folders import allowed_folders
from factory.install import setup_command
from factory.learning import coverage
from factory.page import saved as connected_page
from factory.paths import LEARNING, PROFILE_FILE, SKIPPED_FILE, WORK
from factory.state import load_state

TOKENISH_RE = re.compile(r"(token|secret|password|bearer|api[_-]?key)", re.I)
MARKS = {"done": "xong", "todo": "cần làm", "optional": "không bắt buộc", "skipped": "đã bỏ qua", "unknown": "chưa kiểm tra được"}


@dataclass(frozen=True)
class Step:
    key: str
    title: str
    state: str
    detail: str


def _read(path: Path, default: object) -> object:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def load_profile(root: Path) -> dict:
    return _read(root / PROFILE_FILE, {})


def save_profile(root: Path, **answers: str | None) -> dict:
    profile = load_profile(root)
    for key, value in answers.items():
        text = (value or "").strip()
        if TOKENISH_RE.search(text):
            raise ValueError("Đừng nhập token, mật khẩu hay thông tin bí mật vào đây.")
        if text:
            profile[key] = text
    _write(root / PROFILE_FILE, profile)
    return profile


def skip(root: Path, key: str) -> None:
    if key not in connections.SERVICES:
        raise ValueError(f"Không thể bỏ qua bước {key}.")
    skipped = _read(root / SKIPPED_FILE, [])
    if key not in skipped:
        _write(root / SKIPPED_FILE, [*skipped, key])


def _claude_step(version: tuple[int, ...] | None, signed_in: bool) -> Step:
    title = "Claude Code"
    if version is None:
        return Step("claude", title, "todo", f"Máy chưa có Claude Code. Chạy `{setup_command()}` để được hướng dẫn cài.")
    if os.environ.get("ANTHROPIC_API_KEY"):
        return Step("claude", title, "todo", "Biến ANTHROPIC_API_KEY đang được đặt, nên Claude Code không dùng gói của bạn và không thấy các dịch vụ đã kết nối. Hãy bỏ biến này.")
    if not signed_in:
        return Step("claude", title, "todo", f"Bạn chưa đăng nhập Claude. Chạy `{setup_command()}` để đăng nhập.")
    return Step("claude", title, "done", "Phiên bản " + ".".join(str(one) for one in version))


def _learn_step(root: Path) -> Step:
    title = "Tìm hiểu công việc của bạn"
    if (root / WORK).is_dir():
        found = coverage(root / WORK)
        if found.ready:
            return Step("learn", title, "done", "Trợ lý đã đủ hiểu biết để bắt đầu.")
        return Step("learn", title, "todo", "Trợ lý đã biết một phần nhưng vẫn còn thiếu. Gõ `/learn` để bổ sung.")
    if (root / LEARNING).is_dir():
        return Step("learn", title, "todo", "Đang tìm hiểu dở, chưa được bạn xác nhận. Gõ `/learn` để tiếp tục.")
    return Step("learn", title, "todo", "Gõ `/learn` để Trợ lý đọc tài liệu, hỏi bạn và tóm tắt lại.")


def steps(root: Path) -> list[Step]:
    profile = load_profile(root)
    folders = allowed_folders(root)
    with ThreadPoolExecutor() as pool:  # each question starts Claude Code, which takes seconds
        asked = [pool.submit(one) for one in (connections.claude_version, connections.signed_in, connections.list_connections)]
        version, signed_in, known = (one.result() for one in asked)
    skipped = _read(root / SKIPPED_FILE, [])
    found = [
        _claude_step(version, signed_in),
        Step("profile", "Giới thiệu về bạn", "done" if profile.get("work") else "todo",
             profile.get("work") or "Bạn chưa cho biết mình làm công việc gì."),
        Step("folders", "Thư mục tài liệu", "done" if folders else "todo",
             ", ".join(str(one) for one in folders) or "Bạn chưa chọn thư mục nào cho Trợ lý xem."),
    ]
    for key, service in connections.SERVICES.items():
        state = connections.service_state(key, known)
        detail = {
            "connected": f"Đã kết nối, dùng để {service.use}.",
            "needs_sign_in": "Cần đăng nhập lại trên trang kết nối.",
            "error": "Kết nối đang bị lỗi.",
            "unknown": "Không chạy được `claude mcp list`.",
        }.get(state, f"Dùng để {service.use}.")
        if state == "connected":
            mark = "done"
        elif key in skipped:
            mark = "skipped"
        elif state == "unknown":
            mark = "unknown"
        else:
            mark = "todo" if key == "gmail" or state != "not_connected" else "optional"
        found.append(Step(key, service.title, mark, detail))
    found.append(_learn_step(root))
    off = not load_state(root).kill_switch_on
    found.append(Step(
        "sending", "Cho phép thao tác thật", "done" if off else "todo",
        "Trợ lý được gửi và thay đổi, sau khi bạn đồng ý từng lần." if off
        else "Công tắc dừng gửi đang bật, nên Trợ lý chỉ đọc và soạn nháp. Để cho phép, bạn tự bấm "
        "**Cho phép gửi** ở trang **Cài đặt** của Sổ việc.",
    ))
    return found


def render_steps(found: list[Step]) -> str:
    done = sum(one.state in {"done", "skipped"} for one in found)
    lines = ["# Các bước cài đặt Trợ lý", ""]
    lines += [f"{number}. [{MARKS[one.state]}] {one.title} (`{one.key}`): {one.detail}" for number, one in enumerate(found, 1)]
    following = next((one for one in found if one.state in {"todo", "unknown"}), None)
    lines += ["", f"Đã xong {done}/{len(found)} bước."]
    lines.append(f"Bước tiếp theo: {following.title} (`{following.key}`)." if following else "Mọi thứ đã sẵn sàng. Bạn có thể bắt đầu làm việc với Trợ lý.")
    return "\n".join(lines) + "\n"


def confirm_facebook_page(
    root: Path, page: str, actor: str = "owner", human_agent_approved: bool | None = None
) -> dict:
    """human_agent_approved: what the owner says Meta decided. None keeps the earlier answer for the same Page."""
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được ghi thông tin kết nối.")
    value = (page or "").strip()
    if not value:
        raise ValueError("Chủ chưa cho biết tên Page Facebook.")
    if TOKENISH_RE.search(value):
        raise ValueError("Đừng nhập token của Page vào đây. Chủ sẽ tự cấp quyền trên máy.")
    page_now = connected_page(root)
    if page_now and page_now["name"] != value:
        raise ValueError(f"Trợ lý đang kết nối với Page {page_now['name']}. Hãy đổi Page ở trang Facebook của Sổ việc.")
    connected = bool(page_now)
    if human_agent_approved is None:
        known = _read(root / "connectors" / "facebook.json", {})
        human_agent_approved = known.get("page") == value and known.get("human_agent_approved") is True
    data = {
        "status": "connected" if connected else "named_paste",
        "network": "facebook",
        "ingest": "paste_or_csv",
        "page": value,
        "human_agent_approved": human_agent_approved,
        "note": "File này không lưu token." if connected else "Chủ đã khai báo Page, nhưng chưa kết nối. File này không lưu token.",
    }
    _write(root / "connectors" / "facebook.json", data)
    return data
