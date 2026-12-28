from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from factory.facts import FACT_FILES
from factory.knowledge import still_sample
from factory.labels import MODES, label
from factory.language import default_style, save_style
from factory.paths import REPO_ROOT
from factory.setup import TOKENISH_RE, confirm_facebook_page, confirm_gmail_mailbox

QUESTIONS = (
    ("industry", "Bạn kinh doanh trong ngành nào? (có thể để trống)"),
    ("audience", "Khách hàng của bạn là ai? (có thể để trống)"),
    ("tone", "Bạn muốn nói chuyện với khách bằng giọng văn như thế nào? (có thể để trống)"),
    ("gmail", "Địa chỉ Gmail bạn dùng cho công việc là gì? (có thể để trống)"),
    ("facebook_page", "Tên Page Facebook của bạn là gì? (có thể để trống)"),
)

LOCAL_DIRS = (
    "knowledge",
    "language",
    "state",
    "connectors",
    "queue",
    "queue/approvals",
    "drafts",
    "inbox/gmail",
    "inbox/facebook",
    "logs",
    "reports/daily",
    "reports/ads",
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
        raise ValueError("Đừng nhập token, mật khẩu hay thông tin bí mật vào đây.")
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
    print("Cài đặt Trợ lý. Bạn sẽ trả lời vài câu hỏi ngắn; câu nào chưa có câu trả lời thì nhấn Enter để bỏ qua. Đừng nhập token hay mật khẩu.", file=out)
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
        raise PermissionError("Chỉ chủ máy mới được chạy phần cài đặt.")
    style_path = root / "language" / "style.json"
    style = default_style()
    if style_path.is_file():
        try:
            parsed = json.loads(style_path.read_text(encoding="utf-8-sig"))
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
        style["note"] = "Giọng văn của chủ hiện tại. Đừng đưa file này lên git."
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
        "sample_facts": [relative for relative in FACT_FILES if still_sample(root, relative)],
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
            "ads/",
        ],
    }


def render_init(result: dict) -> str:
    answers = result.get("answers") or {}
    lines = [
        "# Đã cài đặt xong",
        "",
        "Trợ lý đã tạo các thư mục cần thiết. Dữ liệu của bạn chỉ nằm trên máy này, không đưa lên git.",
        f"- Ngành nghề: {answers.get('industry') or 'chưa có'}",
        f"- Đối tượng khách hàng: {answers.get('audience') or 'chưa có'}",
        f"- Giọng văn: {answers.get('tone') or 'chưa có'}",
        f"- Gmail công việc: {answers.get('gmail') or 'chưa có'}",
        f"- Page Facebook: {answers.get('facebook_page') or 'chưa có'}",
        f"- Chế độ: {label(MODES, answers.get('mode'))}",
        f"- Kill switch: {'đang tắt' if answers.get('kill_switch') == 'off' else 'đang bật'}",
        "",
        *(
            [
                "Việc cần làm trước khi soạn câu trả lời: thay thông tin của cửa hàng mẫu bằng thông tin thật trong "
                + ", ".join(f"`{one}`" for one in result["sample_facts"])
                + ". Khi chưa thay, Trợ lý sẽ không trả lời các câu hỏi về những thông tin này.",
                "",
            ]
            if result.get("sample_facts")
            else []
        ),
        "Bạn có thể chạy lại lệnh này bất cứ lúc nào để bổ sung phần còn trống.",
        "",
    ]
    return "\n".join(lines)
