"""What Claude Code says about the owner's plan: the models it offers and how much is used. No message is sent, so asking is free."""

from __future__ import annotations

import json
import re
from pathlib import Path

from factory.connections import run_claude
from factory.files import write_whole
from factory.paths import MODEL_FILE
from factory.usage import record_windows, windows_from_answer

MODEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._\[\]-]{0,79}")
NOTES = {
    "For complex work and everyday tasks": "Hợp với việc phức tạp và việc hằng ngày.",
    "Most efficient for simpler tasks": "Tiết kiệm nhất cho những việc đơn giản.",
    "For your toughest challenges": "Dành cho những việc khó nhất.",
    "Fastest for quick answers": "Nhanh nhất cho những câu hỏi ngắn.",
}


def load_model(root: Path) -> str:
    """Empty means the one Claude Code picks for this plan."""
    try:
        value = (root / MODEL_FILE).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""
    return value if MODEL_RE.fullmatch(value) else ""


def save_model(root: Path, value: object) -> None:
    if value and not (isinstance(value, str) and MODEL_RE.fullmatch(value)):
        raise ValueError("Tên mô hình không đúng.")
    path = root / MODEL_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, f"{value or ''}\n")


def _models(answer: dict) -> list[dict]:
    found = []
    for one in answer.get("models") or []:
        value = str(one.get("value") or "")
        if one.get("overflow") or not MODEL_RE.fullmatch(value):  # older versions, which Claude Code also keeps apart
            continue
        note = str(one.get("description") or "")
        if value == "default":
            found.insert(0, {"value": "", "name": "Để Claude tự chọn", "note": f"Hiện là {note.split(' · ')[0]}." if " · " in note else ""})
        else:
            found.append({"value": value, "name": str(one.get("displayName") or value), "note": NOTES.get(note, note)})
    return found


def ask(root: Path) -> dict:
    """Empty lists when Claude Code is missing, too old or not signed in."""
    wanted = {"models": "initialize", "usage": "get_usage"}
    lines = "".join(json.dumps({"type": "control_request", "request_id": key, "request": {"subtype": what}}) + "\n" for key, what in wanted.items())
    done = run_claude(
        "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--no-session-persistence",
        "--strict-mcp-config", "--setting-sources", "user", timeout=30, words=lines,
    )
    answers: dict = {}
    for line in done.stdout.splitlines() if done else []:
        try:
            given = json.loads(line)["response"]
            answers[given["request_id"]] = given.get("response") or {}
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    limits = windows_from_answer((answers.get("usage") or {}).get("rate_limits"))
    record_windows(root, {"rate_limits": limits})
    return {"models": _models(answers.get("models") or {}), "usage": limits}
