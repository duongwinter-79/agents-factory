from __future__ import annotations

from pathlib import Path

from factory.facebook import draft_from_paste, parse_paste
from factory.init import ensure_local_skeleton
from factory.owner_files import INBOX, resolve_drop_file
from factory.paths import DRAFTS
from factory.state import load_state

PASTE_FORMAT = """Kênh: Facebook Messenger (dán tay, chưa nối connector)
Người gửi: tên-khách
Thread: mã-hội-thoại
Cửa sổ: mở
Nội dung: tin khách gửi"""


def paste_problems(text: str) -> list[str]:
    parsed = parse_paste(text)
    problems: list[str] = []
    if not (parsed.get("channel_label") or "").strip():
        problems.append(
            "Thiếu dòng `Kênh:`. Ghi `Kênh: Facebook Messenger (dán tay, chưa nối connector)` "
            "hoặc `Kênh: Facebook comment (dán tay, chưa nối connector)`."
        )
    if not (parsed.get("inbound_from") or "").strip():
        problems.append("Thiếu dòng `Người gửi:`. Ghi tên khách sau dấu hai chấm.")
    if not (parsed.get("thread_id") or "").strip():
        problems.append(
            "Thiếu dòng `Thread:`. Ghi một mã hội thoại ngắn, ví dụ `thread-1`."
        )
    if not (parsed.get("inbound_text") or "").strip():
        problems.append("Thiếu dòng `Nội dung:`. Dán tin khách gửi sau dấu hai chấm.")
    if parsed.get("channel") == "facebook_messenger" and parsed.get("channel_window_open") is None:
        problems.append(
            "Tin Messenger cần dòng `Cửa sổ:`. Ghi `mở` nếu còn trong thời gian trả lời. "
            "Ghi `đóng` nếu đã hết thời gian."
        )
    if not problems and "Nội dung" not in text and "nội dung" not in text.lower():
        problems.append("File chưa đúng dạng nhà máy đọc. Cần các dòng Kênh, Người gửi, Thread, Nội dung.")
    return problems


def render_paste_help(reason: str, *, filename: str | None = None) -> str:
    lines = ["# Soạn nháp từ chat Facebook", ""]
    if reason == "empty":
        lines += [
            "Chưa thấy file chat trong thư mục `inbox/`.",
            "",
            "Việc cần làm:",
            "1. Tạo một file chữ `.txt`. Dùng Notepad trên Windows, hoặc TextEdit trên máy Mac.",
            "2. Gõ đúng các dòng dưới đây. Thay phần sau dấu hai chấm bằng nội dung thật.",
            "3. Lưu file vào thư mục `inbox/` trong thư mục nhà máy.",
            "4. Chạy lại lệnh soạn nháp.",
            "",
            "Mẫu:",
            "```text",
            PASTE_FORMAT,
            "```",
            "",
            "Thư mục `samples/inbox/` chỉ để xem mẫu. Không lưu chat thật vào đó.",
        ]
    elif reason == "missing":
        name = filename or "file bạn nêu"
        lines += [
            f"Không thấy file `{name}`.",
            "",
            "Việc cần làm:",
            "1. Kiểm tra tên file đã gõ đúng chưa.",
            "2. Lưu file `.txt` vào thư mục `inbox/`.",
            "3. Chạy lại lệnh soạn nháp.",
        ]
    elif reason == "not_txt":
        name = filename or "file này"
        lines += [
            f"File `{name}` không phải file chữ `.txt`.",
            "",
            "Việc cần làm:",
            "1. Mở file bằng Notepad hoặc TextEdit.",
            "2. Lưu lại thành file `.txt`.",
            "3. Để file đó vào thư mục `inbox/`.",
            "4. Chạy lại lệnh soạn nháp.",
        ]
    elif reason == "unreadable":
        lines += [
            "Không đọc được file chat.",
            "",
            "Việc cần làm:",
            "1. Mở file bằng Notepad hoặc TextEdit.",
            "2. Lưu lại thành file chữ thường, không phải Word hay PDF.",
            "3. Để file vào thư mục `inbox/`.",
            "4. Chạy lại lệnh soạn nháp.",
        ]
    elif reason == "need_setup":
        lines += [
            "Nhà máy chưa có khung local, hoặc chưa có file kiến thức để soạn nháp.",
            "",
            "Việc cần làm:",
            "1. Windows: gõ `setup.cmd`. Máy Mac: gõ `./setup`.",
            "2. Trả lời các câu trên màn hình. Để trống nếu chưa biết.",
            "3. Để file chat vào thư mục `inbox/`.",
            "4. Chạy lại lệnh soạn nháp.",
        ]
    else:
        lines.append(reason)
    lines.append("")
    return "\n".join(lines)


def render_format_help(problems: list[str], path: Path) -> str:
    lines = [
        "# Soạn nháp từ chat Facebook",
        "",
        f"File `{path.name}` chưa đúng dạng nhà máy đọc.",
        "",
        "Cần sửa:",
    ]
    for item in problems:
        lines.append(f"- {item}")
    lines += [
        "",
        "Mẫu đúng:",
        "```text",
        PASTE_FORMAT,
        "```",
        "",
        "Với bình luận trên bài, dòng `Kênh:` có chữ `comment`. Không bắt buộc dòng `Cửa sổ:`.",
        "Sửa file trong thư mục `inbox/`, rồi chạy lại lệnh soạn nháp.",
        "",
    ]
    return "\n".join(lines)


def render_owner_draft(draft: dict, state_mode: str, kill_on: bool) -> str:
    checker = "đạt" if draft.get("checker_pass") else "chưa đạt"
    window = draft.get("channel_window_open")
    if window is True:
        window_text = "mở"
    elif window is False:
        window_text = "đóng"
    else:
        window_text = "không rõ"
    lines = [
        "# Nháp trả lời Facebook",
        "",
        f"- Việc: `{draft.get('id')}`",
        f"- Người nhận: {draft.get('recipient') or 'không rõ'}",
        f"- Kênh: {draft.get('channel')}",
        f"- Cửa sổ trả lời: {window_text}",
        f"- Loại tin: {draft.get('kind')}",
        f"- Kiểm tra: {checker}",
        f"- Mode: {state_mode}",
        f"- Kill switch: {'bật' if kill_on else 'tắt'}",
        "",
        "## Tin khách",
        "",
        draft.get("inbound_text") or "(trống)",
        "",
        "## Ý khách",
        "",
        draft.get("restatement") or "",
        "",
        "## Nháp trả lời",
        "",
        draft.get("body") or "",
        "",
        "Nhà máy chưa gửi tin này.",
        "Ở chế độ đang xây, bạn phải đồng ý đúng bản nháp này.",
        "Gửi hiện là gửi giả. Gửi giả nghĩa là máy ghi nhận, nhưng không gửi ra ngoài.",
        "Kill switch đang bật thì nhà máy không gửi.",
        "Gõ `/approval-queue` để xem việc chờ, rồi nói yes hoặc no.",
        "Nếu muốn trả lời khách thật lúc này, bạn tự gửi trên Inbox.",
        "",
    ]
    if draft.get("injection_extracted"):
        lines.insert(
            -8,
            "Tin khách có câu giống lệnh. Nhà máy không làm theo câu đó.",
        )
        lines.insert(-8, "")
    return "\n".join(lines)


def write_owner_draft_markdown(root: Path, draft: dict) -> Path:
    state = load_state(root)
    folder = root / DRAFTS
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{draft['id']}.md"
    path.write_text(
        render_owner_draft(draft, state.mode, state.kill_switch_on),
        encoding="utf-8",
    )
    return path


def render_paste_success(draft: dict, markdown_path: Path, source: Path) -> str:
    rel_md = markdown_path.name
    lines = [
        "# Soạn nháp từ chat Facebook",
        "",
        f"- Đã đọc file: `{source.name}`",
        f"- Đã ghi nháp tiếng Việt: `drafts/{rel_md}`",
        f"- Việc chờ bạn: `{draft.get('id')}`",
        "- Nhà máy chưa gửi.",
        "- Ở chế độ đang xây, bạn phải đồng ý đúng bản nháp này.",
        "- Gửi hiện là gửi giả.",
        "- Kill switch bật thì nhà máy không gửi.",
        "",
        "Mở file nháp trong thư mục `drafts/`.",
        "Gõ `/approval-queue` để đồng ý hoặc từ chối.",
        "",
        "## Nháp trả lời",
        "",
        draft.get("body") or "",
        "",
    ]
    return "\n".join(lines)


def run_owner_paste(root: Path, filename: str | None = None) -> tuple[int, str]:
    ensure_local_skeleton(root)
    inbox = root / INBOX
    inbox.mkdir(parents=True, exist_ok=True)
    knowledge = root / "knowledge"
    if not knowledge.is_dir() or not any(knowledge.glob("*.md")):
        return 2, render_paste_help("need_setup")

    path, reason = resolve_drop_file(root, INBOX, ".txt", filename)
    if reason == "empty":
        return 2, render_paste_help("empty")
    if reason == "missing" or path is None:
        given = filename or ""
        suffix = Path(given).suffix.lower() if given else ""
        if given and suffix and suffix != ".txt":
            return 2, render_paste_help("not_txt", filename=Path(given).name)
        return 2, render_paste_help("missing", filename=given or None)

    if path.suffix.lower() != ".txt":
        return 2, render_paste_help("not_txt", filename=path.name)

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 2, render_paste_help("unreadable")

    problems = paste_problems(text)
    if problems:
        return 2, render_format_help(problems, path)

    draft = draft_from_paste(root, path)
    markdown_path = write_owner_draft_markdown(root, draft)
    return 0, render_paste_success(draft, markdown_path, path)
