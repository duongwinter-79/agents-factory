"""Steps only the owner may take, confirmed by a person at an interactive terminal.

An agent's shell has no terminal attached, so it cannot answer these prompts by accident. This is not
a lock against a program running as the same Windows or macOS user: see docs/safety-model.md.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

from factory.approval_queue import record_decision, render_review, review_item, waiting_items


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


def approve_in_terminal(root: Path, item_id: str | None = None, stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    _require_terminal(stdin, stdout, "approve.cmd hoặc ./approve")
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
            record_decision(root, one, approve=True, actor="owner", seen_hash=review.digest)
            print("Bạn đã duyệt bản vừa hiện. Bản này chỉ được gửi một lần.\n", file=stdout)
        elif answer == "no":
            record_decision(root, one, approve=False, actor="owner")
            print("Bạn đã từ chối bản này.\n", file=stdout)
        else:
            print("Đã bỏ qua, bản này vẫn ở trong hàng chờ.\n", file=stdout)
    return 0
