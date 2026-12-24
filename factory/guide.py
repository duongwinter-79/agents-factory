"""setup.cmd: prepare the machine in the owner's terminal, ask a few questions, then open the assistant."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from factory import assistant, connections
from factory.audit import append_event
from factory.folders import FolderError, allow_folder, allowed_folders, scan, usual_folders
from factory.init import ensure_local_skeleton
from factory.install import claude_install_command, machine_kind, setup_command
from factory.paths import KILL_SWITCH_FILE
from factory.setup import load_profile, save_profile
from factory.state import load_state, write_owner_state

COUNT_SECONDS = 4


class Terminal:
    def __init__(self, stdin=None, stdout=None, run=None):
        self.stdin, self.stdout = stdin or sys.stdin, stdout or sys.stdout
        self._run = run or subprocess.run

    def say(self, text: str = "") -> None:
        print(text, file=self.stdout, flush=True)

    def ask(self, prompt: str) -> str:
        self.stdout.write(prompt + " ")
        self.stdout.flush()
        return self.stdin.readline().strip()

    def yes(self, prompt: str) -> bool:
        return self.ask(prompt + " Gõ y rồi Enter để đồng ý, hoặc chỉ nhấn Enter để bỏ qua:").lower() in {"y", "yes", "c", "có"}

    def run(self, *command: str, cwd: Path | None = None) -> int:
        """The program talks to the owner directly, for example to sign in."""
        try:
            return self._run(list(command), cwd=cwd, check=False).returncode
        except OSError:
            return 1


def _install_claude(term: Terminal) -> bool:
    command = claude_install_command()
    term.say("Máy chưa có Claude Code, chương trình mà Trợ lý chạy trên đó.")
    if machine_kind() != "windows":
        term.say(f"Hãy chạy lệnh này rồi chạy lại {setup_command()}: {command}")
        return False
    if not term.yes("Cài Claude Code ngay bây giờ?"):
        term.say(f"Khi nào muốn cài, bạn chạy: {command}")
        return False
    term.run(*command.split())
    term.say("Hãy mở một cửa sổ terminal mới rồi chạy lại setup.cmd, để máy nhận ra Claude Code vừa cài.")
    return False


def _check_claude(term: Terminal) -> bool:
    term.say("\nBước 1/5: Kiểm tra máy")
    version = connections.claude_version()
    if version is None:
        return _install_claude(term)
    shown = ".".join(str(one) for one in version)
    if version < connections.WEB_ADD_VERSION:
        term.say(f"- Claude Code {shown} hơi cũ. Bản mới có thể mở thẳng trang kết nối Gmail và các dịch vụ khác.")
        if term.yes("  Cập nhật ngay bây giờ?"):
            term.run(shutil.which("claude") or "claude", "update")
    else:
        term.say(f"- Claude Code {shown}: đã có.")
    if not connections.signed_in():
        term.say("- Bạn chưa đăng nhập Claude. Trình duyệt sẽ mở trang đăng nhập.")
        term.run(shutil.which("claude") or "claude", "auth", "login")
        if not connections.signed_in():
            term.say(f"Chưa đăng nhập được. Hãy thử lại bằng cách chạy {setup_command()}.")
            return False
    term.say("- Tài khoản Claude: đã đăng nhập.")
    return True


def _ask_profile(root: Path, term: Terminal) -> None:
    term.say("\nBước 2/5: Giới thiệu ngắn")
    profile = load_profile(root)
    if profile.get("work"):
        term.say(f"- Công việc bạn đã cho biết: {profile['work']}")
        return
    term.say("Đừng nhập mật khẩu hay token vào đây.")
    while True:
        name = term.ask("Trợ lý nên gọi bạn là gì?")
        work = term.ask("Bạn làm công việc gì? Viết một câu theo cách của bạn:")
        try:
            save_profile(root, name=name, work=work)
            return
        except ValueError as exc:
            term.say(str(exc))


def _ask_folders(root: Path, term: Terminal) -> None:
    term.say("\nBước 3/5: Tài liệu công việc")
    current = allowed_folders(root)
    if current:
        term.say("- Trợ lý đang được xem: " + ", ".join(str(one) for one in current))
        if not term.yes("  Thêm thư mục khác?"):
            return
    term.say("Trợ lý chỉ xem những thư mục bạn chọn, và không sửa gì trong đó. Tài liệu nào được đọc thì nội dung sẽ được gửi đến Claude để xử lý.")
    options = usual_folders()
    for number, folder in enumerate(options, 1):
        found = scan(folder, seconds=COUNT_SECONDS)
        more = "" if found["finished"] else "hơn "
        term.say(f"  {number}. {folder} ({more}{found['documents']} tài liệu)")
    answer = term.ask("Gõ số thứ tự (ví dụ 1,3), hoặc dán đường dẫn thư mục khác. Nhấn Enter để bỏ qua:")
    parts = answer.split(",") if answer and all(one.strip().isdigit() for one in answer.split(",")) else [answer] if answer else []
    for part in parts:
        choice = part.strip()
        if choice.isdigit() and not 1 <= int(choice) <= len(options):
            term.say(f"- Không có số {choice} trong danh sách.")
            continue
        try:
            term.say(f"- Đã cho phép xem: {allow_folder(root, str(options[int(choice) - 1]) if choice.isdigit() else choice)}")
        except FolderError as exc:
            term.say(f"- {exc}")


def _ask_sending(root: Path, term: Terminal) -> None:
    term.say("\nBước 4/5: Thao tác thật")
    if not load_state(root).kill_switch_on:
        term.say("- Trợ lý đang được phép thao tác thật, sau khi bạn đồng ý từng lần.")
        return
    term.say("Trợ lý có thể gửi thư và thay đổi dữ liệu trong các dịch vụ bạn kết nối. Trước mỗi lần, Claude Code đều dừng lại để hỏi bạn.")
    if term.yes("Cho phép thao tác thật?"):
        write_owner_state(root, KILL_SWITCH_FILE, "off\n", "owner")
        append_event(root, {"kind": "kill_switch", "result": "off", "actor": "owner"})
        term.say("- Đã cho phép. Muốn dừng tất cả, chạy kill-switch.cmd --on hoặc ./kill-switch --on.")
    else:
        term.say("- Trợ lý sẽ chỉ đọc và soạn nháp. Bạn có thể đổi ý bằng cách chạy lại lệnh này.")


def _ask_icons(root: Path, term: Terminal) -> None:
    if machine_kind() != "windows":
        return
    term.say("\nBước 5/5: Mở Trợ lý hằng ngày")
    try:
        for kind, question, done in (
            ("icon", "Đặt biểu tượng Trợ lý ngoài màn hình và trong Start?", "- Đã đặt biểu tượng Trợ lý."),
            ("startup", "Tự mở Trợ lý mỗi khi bạn đăng nhập Windows?", "- Trợ lý sẽ tự mở. Muốn thôi, chạy tro-ly.cmd --startup off."),
        ):
            if assistant.has_links(kind):
                term.say(done)
            elif term.yes(question):
                assistant.set_links(root, kind, True)
                term.say(done)
    except (assistant.AssistantError, OSError) as exc:
        term.say(f"- {exc}")


def run_guide(root: Path, term: Terminal | None = None) -> int:
    term = term or Terminal()
    ensure_local_skeleton(root)
    term.say("Chào bạn. Phần này chuẩn bị máy và hỏi vài câu ngắn, sau đó Trợ lý sẽ hướng dẫn bạn từng bước còn lại.")
    if not _check_claude(term):
        return 2
    _ask_profile(root, term)
    _ask_folders(root, term)
    _ask_sending(root, term)
    _ask_icons(root, term)
    term.say("\nXong phần chuẩn bị. Trợ lý sẽ mở ra ngay bây giờ. Nếu Claude Code hỏi có tin tưởng thư mục này không, hãy chọn đồng ý.")
    try:
        return assistant.open_window(root, term, prompt="/setup")
    except assistant.AssistantError:  # an older Claude Code, without background sessions
        return term.run(shutil.which("claude") or "claude", "/setup", cwd=root)
