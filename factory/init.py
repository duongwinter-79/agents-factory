from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from factory.language import default_style, save_style
from factory.paths import REPO_ROOT
from factory.setup import TOKENISH_RE, confirm_facebook_page, confirm_gmail_mailbox

QUESTIONS = (
    ("industry", "Ngành của bạn là gì? (để trống nếu chưa nêu)"),
    ("audience", "Bạn phục vụ ai? (để trống nếu chưa nêu)"),
    ("tone", "Giọng nói với khách thế nào? (để trống nếu chưa nêu)"),
    ("gmail", "Hộp Gmail việc, chỉ nếu bạn muốn nêu (để trống nếu chưa nêu)"),
    ("facebook_page", "Tên Page Facebook, chỉ nếu bạn muốn nêu (để trống nếu chưa nêu)"),
)

LOCAL_DIRS = (
    "knowledge",
    "language",
    "state",
    "connectors",
    "queue",
    "queue/approvals",
    "drafts",
    "logs",
    "reports/daily",
    "reports/ads",
    "inbox",
    "ads",
)


def sample_root(repo: Path | None = None) -> Path:
    return (repo or REPO_ROOT) / "samples"


def _copy_missing_tree(src: Path, dest: Path) -> None:
    if not src.exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.rglob("*"):
        relative = path.relative_to(src)
        target = dest / relative
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def _copy_file_if_missing(src: Path, dest: Path) -> None:
    if dest.exists() or not src.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def ensure_local_skeleton(root: Path, repo: Path | None = None) -> list[str]:
    samples = sample_root(repo)
    created: list[str] = []
    for relative in LOCAL_DIRS:
        path = root / relative
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created.append(relative + "/")
    _copy_missing_tree(samples / "knowledge", root / "knowledge")
    _copy_file_if_missing(samples / "language" / "style.json", root / "language" / "style.json")
    _copy_file_if_missing(
        samples / "language" / "corrections.jsonl",
        root / "language" / "corrections.jsonl",
    )
    for name in ("mode", "kill_switch", "limits.json", "lane_config.json"):
        _copy_file_if_missing(samples / "state" / name, root / "state" / name)
    for name in ("gmail.json", "facebook.json", "ads.json"):
        _copy_file_if_missing(samples / "connectors" / name, root / "connectors" / name)
    if not (root / "language" / "style.json").is_file():
        (root / "language").mkdir(parents=True, exist_ok=True)
        (root / "language" / "style.json").write_text(
            json.dumps(default_style(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if not (root / "language" / "corrections.jsonl").is_file():
        (root / "language" / "corrections.jsonl").write_text("", encoding="utf-8")
    if not (root / "state" / "mode").is_file():
        (root / "state" / "mode").write_text("development\n", encoding="utf-8")
    if not (root / "state" / "kill_switch").is_file():
        (root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")
    return created


def _clean_answer(value: str | None) -> str | None:
    text = (value or "").strip()
    if not text:
        return None
    if TOKENISH_RE.search(text):
        raise ValueError("Không nhận token, mật khẩu, hay secret. Chỉ ghi những gì chủ nêu.")
    return text


def ask_answers(
    *,
    interactive: bool,
    provided: dict[str, str | None] | None = None,
    stdin=None,
    stdout=None,
) -> dict[str, str | None]:
    answers = {key: None for key, _prompt in QUESTIONS}
    given = provided or {}
    for key, _prompt in QUESTIONS:
        if key in given and given[key] is not None:
            answers[key] = _clean_answer(given[key])
    if not interactive:
        return answers
    out = stdout or sys.stdout
    inp = stdin or sys.stdin
    print("Init nhà máy agent local. Không hỏi token hay mật khẩu. Không bịa câu trả lời.", file=out)
    for key, prompt in QUESTIONS:
        if answers.get(key):
            continue
        print(prompt, file=out)
        raw = inp.readline()
        if raw == "":
            break
        answers[key] = _clean_answer(raw)
    return answers


def apply_answers(root: Path, answers: dict[str, str | None], actor: str = "owner") -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy được chạy init.")
    style_path = root / "language" / "style.json"
    style = default_style()
    if style_path.is_file():
        try:
            parsed = json.loads(style_path.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                style.update(parsed)
        except (OSError, json.JSONDecodeError):
            pass
    changed = False
    for key in ("industry", "audience", "tone"):
        value = answers.get(key)
        if value:
            style[key] = value
            changed = True
    if changed:
        style["sample"] = False
        style["note"] = "Giọng local của chủ hiện tại. Không đẩy file này lên git."
    save_style(root, style, actor)
    gmail = None
    page = None
    if answers.get("gmail"):
        gmail = confirm_gmail_mailbox(root, answers["gmail"], actor=actor)
    if answers.get("facebook_page"):
        page = confirm_facebook_page(root, answers["facebook_page"], actor=actor)
    return {
        "industry": style.get("industry"),
        "audience": style.get("audience"),
        "tone": style.get("tone"),
        "gmail": None if not gmail else gmail.get("mailbox"),
        "facebook_page": None if not page else page.get("page"),
        "mode": (root / "state" / "mode").read_text(encoding="utf-8").strip()
        if (root / "state" / "mode").is_file()
        else "development",
        "kill_switch": (root / "state" / "kill_switch").read_text(encoding="utf-8").strip()
        if (root / "state" / "kill_switch").is_file()
        else "on",
    }


def run_init(
    root: Path,
    *,
    actor: str = "owner",
    interactive: bool | None = None,
    industry: str | None = None,
    audience: str | None = None,
    tone: str | None = None,
    gmail: str | None = None,
    facebook_page: str | None = None,
    stdin=None,
    stdout=None,
    repo: Path | None = None,
) -> dict:
    if interactive is None:
        stream = stdin or sys.stdin
        interactive = bool(getattr(stream, "isatty", lambda: False)())
    created = ensure_local_skeleton(root, repo=repo)
    answers = ask_answers(
        interactive=interactive,
        provided={
            "industry": industry,
            "audience": audience,
            "tone": tone,
            "gmail": gmail,
            "facebook_page": facebook_page,
        },
        stdin=stdin,
        stdout=stdout,
    )
    applied = apply_answers(root, answers, actor=actor)
    return {
        "created": created,
        "answers": applied,
        "local_paths": [
            "knowledge/",
            "language/style.json",
            "language/corrections.jsonl",
            "state/",
            "connectors/",
            "queue/",
            "drafts/",
            "logs/",
            "reports/",
            "inbox/",
            "ads/",
        ],
    }


def render_init(result: dict) -> str:
    answers = result.get("answers") or {}
    lines = [
        "# Init local",
        "",
        "Đã tạo khung local. File theo chủ máy không đưa lên git.",
        f"- Ngành: {answers.get('industry') or 'chưa nêu'}",
        f"- Đối tượng: {answers.get('audience') or 'chưa nêu'}",
        f"- Giọng: {answers.get('tone') or 'chưa nêu'}",
        f"- Gmail việc: {answers.get('gmail') or 'chưa nêu'}",
        f"- Page Facebook: {answers.get('facebook_page') or 'chưa nêu'}",
        f"- Mode: {answers.get('mode')}",
        f"- Kill switch: {answers.get('kill_switch')}",
        "",
        "Không hỏi token hay mật khẩu. Không bịa câu trả lời.",
        "",
    ]
    return "\n".join(lines)
