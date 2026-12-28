from __future__ import annotations

import json
import re
from pathlib import Path

from factory.audit import append_event
from factory.clock import isoformat
from factory.knowledge import knowledge_blob

STYLE_PATH = "language/style.json"
CORRECTIONS_PATH = "language/corrections.jsonl"
PRICE_RE = re.compile(
    r"\b\d{1,3}(?:[.\s]\d{3})+(?:\s*(?:đ|vnd|đồng))?\b|\b\d+\s*(?:đ|vnd|đồng)\b",
    re.I,
)
FACT_FILES = (
    "knowledge/hours.md",
    "knowledge/prices.md",
    "knowledge/address.md",
    "knowledge/policies.md",
)


def style_path(root: Path) -> Path:
    return root / STYLE_PATH


def corrections_path(root: Path) -> Path:
    return root / CORRECTIONS_PATH


def default_style() -> dict:
    return {
        "industry": None,
        "audience": None,
        "tone": None,
        "approved_phrasing": [],
        "forbidden_words": [],
        "industry_terms": [],
        "sample": True,
        "note": "Đây là file mẫu. Chủ hiện tại sẽ điền ngành nghề, đối tượng khách hàng, giọng văn và cách diễn đạt. Đừng tự bịa ngành nghề.",
    }


STYLE_LISTS = ("approved_phrasing", "forbidden_words", "industry_terms")


def _read_style(root: Path) -> tuple[dict, str | None]:
    """(style, problem). A missing file is not a problem. One that is there but unusable is."""
    path = style_path(root)
    data = default_style()
    if not path.exists():
        return data, None
    problem = f"File {STYLE_PATH} bị lỗi, nên Trợ lý không biết những từ bạn không cho dùng. Hãy sửa file, hoặc xóa file rồi chạy lại phần cài đặt."
    try:
        parsed = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return data, problem
    if not isinstance(parsed, dict):
        return data, problem
    if any(not isinstance(parsed.get(key) or [], list) for key in STYLE_LISTS):
        return data, problem
    data.update(parsed)
    for key in STYLE_LISTS:
        data[key] = data[key] or []
    return data, None


def load_style(root: Path) -> dict:
    return _read_style(root)[0]


def style_problem(root: Path) -> str | None:
    return _read_style(root)[1]


def save_style(root: Path, style: dict, actor: str) -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được sửa file giọng văn.")
    problem = style_problem(root)
    if problem:  # Writing now would replace the owner's words with an empty list.
        raise ValueError(problem)
    path = style_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(style, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return style


def load_corrections(root: Path) -> list[dict]:
    path = corrections_path(root)
    if not path.is_file():
        return []
    items: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            items.append(item)
    return items


def _append_correction(root: Path, record: dict) -> None:
    path = corrections_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _fact_tokens(root: Path) -> set[str]:
    tokens: set[str] = set()
    blob = knowledge_blob(root)
    for match in PRICE_RE.findall(blob):
        digits = re.sub(r"\D", "", match)
        if digits:
            tokens.add(digits)
    for relative in FACT_FILES:
        path = root / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8-sig")
        for match in PRICE_RE.findall(text):
            digits = re.sub(r"\D", "", match)
            if digits:
                tokens.add(digits)
        for line in text.splitlines():
            stripped = line.strip().lstrip("-* ").strip()
            if stripped and not stripped.startswith("#"):
                tokens.add(stripped.lower())
    return tokens


def _facts_changed(root: Path, before: str, after: str) -> bool:
    before_prices = {re.sub(r"\D", "", item) for item in PRICE_RE.findall(before or "")}
    after_prices = {re.sub(r"\D", "", item) for item in PRICE_RE.findall(after or "")}
    known = _fact_tokens(root)
    if before_prices != after_prices and (before_prices | after_prices) & known:
        return True
    for fact in known:
        if len(fact) < 4:
            continue
        in_before = fact in (before or "").lower()
        in_after = fact in (after or "").lower()
        if in_before and not in_after:
            return True
    return False


def render_language(root: Path) -> str:
    style = load_style(root)
    corrections = load_corrections(root)
    lines = [
        "# Giọng văn tiếng Việt",
        "",
        f"- File giọng văn: `{STYLE_PATH}`",
        f"- File lưu các lần sửa nháp: `{CORRECTIONS_PATH}`",
        "- Nếu chưa có các file này, chủ hãy gõ `/setup` trong Claude Code.",
        f"- Nội dung: {'vẫn là dữ liệu mẫu' if style.get('sample') else 'đã thay bằng thông tin của chủ'}",
        f"- Ngành nghề: {style.get('industry') or 'chưa có (hỏi chủ hiện tại, không bịa)'}",
        f"- Đối tượng khách hàng: {style.get('audience') or 'chưa có (hỏi chủ hiện tại, không bịa)'}",
        f"- Giọng văn: {style.get('tone') or 'chưa có (hỏi chủ hiện tại)'}",
        f"- Số cách diễn đạt đã duyệt: {len(style.get('approved_phrasing') or [])}",
        f"- Số từ cấm: {len(style.get('forbidden_words') or [])}",
        f"- Số thuật ngữ trong ngành: {len(style.get('industry_terms') or [])}",
        f"- Số lần chủ đã sửa bản nháp: {len(corrections)}",
        "",
    ]
    missing = []
    if not style.get("industry"):
        missing.append("ngành nghề")
    if not style.get("audience"):
        missing.append("đối tượng khách hàng")
    if not style.get("tone"):
        missing.append("giọng văn")
    if not (style.get("approved_phrasing") or []):
        missing.append("cách diễn đạt")
    if missing:
        lines.append(
            "Cần hỏi chủ hiện tại về: " + ", ".join(missing) + ". Đừng dùng giọng văn của người dùng thử."
        )
        lines.append("")
    lines.extend(
        [
            "Giá, giờ mở cửa, địa chỉ và chính sách nằm trong `knowledge/`. Skill này không sửa các file đó.",
            "Câu trả lời cho khách luôn viết bằng tiếng Việt. Ở development, chủ phải duyệt trước khi gửi.",
            "",
        ]
    )
    return "\n".join(lines)


def set_profile(
    root: Path,
    *,
    actor: str,
    industry: str | None = None,
    audience: str | None = None,
    tone: str | None = None,
) -> dict:
    style = load_style(root)
    if industry is not None:
        value = industry.strip()
        if not value:
            raise ValueError("Chủ chưa cho biết ngành nghề.")
        style["industry"] = value
    if audience is not None:
        value = audience.strip()
        if not value:
            raise ValueError("Chủ chưa cho biết đối tượng khách hàng.")
        style["audience"] = value
    if tone is not None:
        value = tone.strip()
        if not value:
            raise ValueError("Chủ chưa cho biết giọng văn.")
        style["tone"] = value
    if industry is not None or audience is not None or tone is not None:
        style["sample"] = False
    return save_style(root, style, actor)


def add_list_item(root: Path, field: str, value: str, actor: str) -> dict:
    if field not in {"approved_phrasing", "forbidden_words", "industry_terms"}:
        raise ValueError("Mục giọng văn này không tồn tại.")
    text = (value or "").strip()
    if not text:
        raise ValueError("Chủ chưa cho biết nội dung cần thêm.")
    style = load_style(root)
    items = list(style.get(field) or [])
    if text not in items:
        items.append(text)
    style[field] = items
    style["sample"] = False
    return save_style(root, style, actor)


def record_correction(
    root: Path,
    *,
    before: str,
    after: str,
    actor: str,
    draft_id: str | None = None,
) -> dict:
    if actor != "owner":
        raise PermissionError("Chỉ chủ máy mới được ghi nhận chỉnh sửa bản nháp.")
    original = (before or "").strip()
    corrected = (after or "").strip()
    if not original or not corrected:
        raise ValueError("Cần có cả bản trước khi sửa và bản chủ đã sửa.")
    problem = style_problem(root)
    if problem:
        raise ValueError(problem)
    if original == corrected:
        raise ValueError("Bản đã sửa giống hệt bản cũ.")
    if _facts_changed(root, original, corrected):
        raise ValueError(
            "Chỉnh sửa này làm thay đổi thông tin trong knowledge/, như giá hoặc giờ mở cửa. Chủ cần tự sửa trong knowledge/, skill không ghi đè các thông tin đó."
        )
    record = {
        "at": isoformat(),
        "actor": "owner",
        "draft_id": draft_id,
        "before": original,
        "after": corrected,
    }
    _append_correction(root, record)
    style = load_style(root)
    phrasing = list(style.get("approved_phrasing") or [])
    if corrected not in phrasing:
        phrasing.append(corrected)
        style["approved_phrasing"] = phrasing
        style["sample"] = False
        save_style(root, style, actor)
    append_event(
        root,
        {
            "kind": "language_correction",
            "id": draft_id,
            "result": "recorded",
            "actor": "owner",
        },
    )
    return record


def apply_style(root: Path, body: str) -> str:
    text = body or ""
    for item in load_corrections(root):
        before = str(item.get("before") or "")
        after = str(item.get("after") or "")
        if before and after and before in text:
            candidate = text.replace(before, after)
            if not _facts_changed(root, text, candidate):
                text = candidate
    return text


def forbidden_from_style(root: Path) -> list[str]:
    style = load_style(root)
    return [str(item).strip().lower() for item in (style.get("forbidden_words") or []) if str(item).strip()]
