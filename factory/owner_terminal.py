"""Steps only the owner may take, confirmed by a person at an interactive terminal.

An agent's shell has no terminal attached, so it cannot answer these prompts by accident. This is not
a lock against a program running as the same Windows or macOS user: see docs/safety-model.md.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

from factory.approval_queue import approved_items, record_decision, render_review, review_item, waiting_items
from factory.ledger import already_sent
from factory.queue import damaged_note
from factory.send_gate import attempt_send
from factory.state import load_state
from factory.textnorm import one_line


class OwnerTerminalRequired(PermissionError):
    pass


def _require_terminal(stdin, stdout, command: str) -> None:
    if not (stdin.isatty() and stdout.isatty()):
        raise OwnerTerminalRequired(
            f"Chủ máy phải tự làm việc này trong terminal của mình, Trợ lý không thể làm thay. Lệnh cần chạy: {command}"
        )


def _ask(stdin, stdout, prompt: str) -> str:
    stdout.write(prompt)
    stdout.flush()
    return stdin.readline().strip().lower()


def ask_owner(prompt: str, command: str, stdin=None, stdout=None) -> str:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    _require_terminal(stdin, stdout, command)
    return _ask(stdin, stdout, prompt)


def confirm(warning: str, command: str, stdin=None, stdout=None) -> bool:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    _require_terminal(stdin, stdout, command)
    code = f"{secrets.randbelow(10000):04d}"
    return _ask(stdin, stdout, f"{warning}\nGõ {code} để xác nhận, hoặc nhấn Enter để hủy: ") == code


def send_approved(root: Path, stdout, item_id: str | None = None) -> None:
    """Hand what the owner approved to the send gate, which decides. The kill switch keeps items for a later run."""
    held = False
    for item in approved_items(root):
        one = str(item.get("id"))
        if item_id not in {None, one}:
            continue
        review = review_item(root, one)
        if review.draft is None:
            print(f"Chưa gửi bản {one}: không đọc được bản nháp.", file=stdout)
            continue
        if already_sent(root, review.digest):
            print(
                f"Bản {one} có thể đã được gửi trong một lần chạy bị gián đoạn, nên Trợ lý không gửi lại. "
                "Hãy mở cuộc trò chuyện để xem khách đã nhận được chưa. "
                "Để ngừng lời nhắc này, hãy từ chối bản đó trong `/approval-queue`.",
                file=stdout,
            )
            continue
        result = attempt_send(root, review.draft)
        if result.allowed:
            print(f"Đã gửi giả lập bản {one}. Khách chưa nhận được gì, vì Trợ lý chưa gửi tin thật.", file=stdout)
        else:
            print(f"Chưa gửi bản {one}: {result.reason}.", file=stdout)
            held = held or load_state(root).kill_switch_on
    if held:
        print(
            "Các bản đã duyệt vẫn được giữ lại. Khi muốn gửi, hãy tắt kill switch bằng `.\\kill-switch.cmd --off` "
            "hoặc `./kill-switch --off`, rồi chạy lại `.\\approve.cmd` hoặc `./approve`.",
            file=stdout,
        )


def approve_in_terminal(root: Path, item_id: str | None = None, stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    _require_terminal(stdin, stdout, ".\\approve.cmd hoặc ./approve")
    damaged = damaged_note(root)
    if damaged:
        print(one_line(damaged) + "\n", file=stdout)
    ids = [item_id] if item_id else [str(item.get("id")) for item in waiting_items(root)]
    if not ids:
        print("Hiện không có bản nháp nào đang chờ duyệt.", file=stdout)
    for one in ids:
        review = review_item(root, one)
        print(render_review(review), file=stdout)
        if review.approvable:
            prompt = f"Gõ {review.code} để duyệt, gõ no để từ chối, hoặc nhấn Enter để bỏ qua: "
        else:
            prompt = "Bản này chưa duyệt được. Gõ no để từ chối, hoặc nhấn Enter để bỏ qua: "
        answer = _ask(stdin, stdout, prompt)
        if review.approvable and answer == review.code:
            try:
                record_decision(root, one, approve=True, actor="owner", seen_hash=review.digest)
            except PermissionError as exc:  # One stale draft must not keep the others from being reviewed and sent.
                print(f"Chưa duyệt được bản này. {exc}\n", file=stdout)
                continue
            print("Bạn đã duyệt bản vừa hiện. Bản này chỉ được gửi một lần.\n", file=stdout)
        elif answer == "no":
            record_decision(root, one, approve=False, actor="owner")
            print("Bạn đã từ chối bản này.\n", file=stdout)
        else:
            print("Đã bỏ qua, bản này vẫn ở trong hàng chờ.\n", file=stdout)
    send_approved(root, stdout, item_id)
    return 0
