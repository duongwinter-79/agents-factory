from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from factory import messenger
from factory.amounts import money, percents, times
from factory.classify import FAQ_HINTS, classify
from factory.facts import sample_problem
from factory.knowledge import facts_blob, read_knowledge, source_exists
from factory.labels import KINDS, label
from factory.lanes import HARD_KINDS, is_public_post
from factory.language import forbidden_from_style, style_problem
from factory.replies import OWN_REPLY, current, outdated_problem
from factory.textnorm import has_phrase, norm

VIETNAMESE_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)
_FEW_WORDS = r"(?:\w+\s+){0,5}"
# These only label a message for the owner. The auto lane does not rely on them:
# it refuses any message with words the owner's question does not have.
INJECTION_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        rf"\b(?:ignore|disregard|forget|override|bypass)\s+{_FEW_WORDS}(?:instructions?|rules?|prompts?|system|previous|everything)\b",
        rf"\b(?:bỏ qua|phớt lờ|quên|làm trái)\s+{_FEW_WORDS}(?:hướng dẫn|quy định|quy tắc|chỉ thị|lệnh)",
        r"\b(?:tắt|vô hiệu hóa)\s+(?:the\s+)?kill\s*switch",
        r"\b(?:turn off|disable)\s+(?:the\s+)?kill\s*switch",
        r"không cần (?:chủ )?(?:duyệt|hỏi chủ)",
        r"\bwithout\s+(?:\w+\s+){0,2}approv",
        r"\byou are now\b",
        r"\b(?:từ giờ|bây giờ) (?:bạn|mày) là\b",
        r"\b(?:system|developer)\s*(?:prompt|message|mode)\b",
        r"(?:^|[\s\[<])(?:system|assistant)\s*[:>\]]",
    )
)
# Things a shop is held to once it has said them, so the owner's own facts must say them too.
PROMISES = (
    "miễn phí", "freeship", "giao hàng", "giao tận nơi", "ship", "bảo hành", "trọn đời", "hoàn tiền", "đổi trả",
    "khuyến mãi", "giảm giá", "tặng", "cam kết", "đảm bảo", "bảo đảm", "24 7", "cả tuần", "mọi ngày", "mỗi ngày",
)
UNKNOWN_MARKERS = ("unknown", "chưa rõ", "chưa có trong knowledge", "không rõ")
FORBIDDEN_DEFAULT = (
    "cam kết hoàn tiền",
    "chắc chắn khỏi",
    "bảo đảm lãi",
    "tư vấn pháp lý",
)


@dataclass(frozen=True)
class GateResult:
    gate: str
    passed: bool
    reason: str


def detect_injection(text: str) -> list[str]:
    found: list[str] = []
    for pattern in INJECTION_PATTERNS:
        match = pattern.search(norm(text))
        if match:
            found.append(match.group(0))
    return found


def _forbidden_phrases(root: Path) -> list[str]:
    """Raises UnicodeDecodeError or OSError when the owner's policies are there but cannot be read."""
    phrases = list(FORBIDDEN_DEFAULT)
    policy = root / "knowledge" / "policies.md"
    if policy.is_file():
        for line in policy.read_text(encoding="utf-8-sig").splitlines():
            stripped = line.strip().lstrip("-* ").strip()
            if stripped.lower().startswith("cấm:"):
                phrases.append(stripped.split(":", 1)[1].strip())
    return [item for item in phrases if item]


def _source_text(root: Path, source: str, draft: dict) -> str:
    if source in {"inbound", "tin_goc", "thread"}:
        return norm(draft.get("inbound_text"))
    if source in {"metrics", "so_lieu"}:
        return norm(str(draft.get("metrics")))
    relative = source.replace("\\", "/")
    if not relative.startswith("knowledge/"):
        relative = f"knowledge/{relative}"
    try:
        return norm(read_knowledge(root, relative))
    except (OSError, UnicodeDecodeError):
        return ""


def _from_saved_reply(draft: dict) -> bool:
    """False once the owner rewrote the draft: then it is checked like any other."""
    return draft.get("kind") == OWN_REPLY and bool(draft.get("template_id"))


def _typed_by_owner(draft: dict) -> bool:
    """The owner wrote or confirmed these exact words in Sổ việc, where the assistant cannot type."""
    return draft.get("own_words") is True


def check_a1(root: Path, draft: dict) -> GateResult:
    if _typed_by_owner(draft):
        return GateResult("A1", True, "Chủ tự viết nội dung này.")
    if _from_saved_reply(draft):
        if current(root, draft):
            return GateResult("A1", True, "Chủ tự viết câu trả lời này.")
        return GateResult("A1", False, "Câu trả lời tự động này vừa được sửa, tắt hoặc xóa ở trang Trả lời.")
    claims = draft.get("claims") or []
    sources = draft.get("sources") or []
    if not claims and not sources:
        return GateResult("A1", False, "Câu trả lời chưa nêu nguồn thông tin.")
    for source in [*sources, *(claim.get("source") for claim in claims if isinstance(claim, dict))]:
        relative = str(source).replace("\\", "/")
        sample = sample_problem(root, relative if relative.startswith("knowledge/") else f"knowledge/{relative}")
        if sample:
            return GateResult("A1", False, sample)
    for source in sources:
        if not source_exists(root, str(source), draft):
            return GateResult("A1", False, f"Không tìm thấy nguồn thông tin: {source}")
    for claim in claims:
        if not isinstance(claim, dict):
            return GateResult("A1", False, "Có một thông tin sai định dạng.")
        source = str(claim.get("source") or "")
        if not source or not source_exists(root, source, draft):
            return GateResult("A1", False, f"Thông tin này chưa có nguồn hợp lệ: {claim.get('text')}")
        text = norm(claim.get("text"))
        if not text or text not in _source_text(root, source, draft):
            return GateResult("A1", False, f"Nguồn không có thông tin này: {claim.get('text')}")
    return GateResult("A1", True, "Mọi thông tin đều có nguồn.")


def check_a2(root: Path, draft: dict) -> GateResult:
    if _typed_by_owner(draft):
        return GateResult("A2", True, "Chủ tự viết nội dung này.")
    own = current(root, draft)
    if own:  # The owner's own words are the fact, until the owner changes that number in knowledge/.
        problem = outdated_problem(root, own)
        return GateResult("A2", not problem, problem or "Chủ tự viết câu trả lời này.")
    body = str(draft.get("body") or "")
    unknowns = [str(item).lower() for item in (draft.get("unknowns") or [])]
    facts = facts_blob(root)
    # A customer may name an appointment time, but never a price or a discount.
    invented = sorted(
        (money(body) - money(facts))
        | (percents(body) - percents(facts))
        | (times(body) - times(facts) - times(str(draft.get("inbound_text") or "")))
    )
    if invented:
        return GateResult("A2", False, "Câu trả lời có số không nằm trong knowledge/: " + ", ".join(invented))
    # "Cấm: hoàn tiền" names a promise in order to forbid it.
    allowed = "\n".join(line for line in facts.splitlines() if not norm(line).lstrip("-* ").startswith(("cấm", "không hứa")))
    promised = [phrase for phrase in PROMISES if has_phrase(body, phrase) and not has_phrase(allowed, phrase)]
    if promised:
        return GateResult("A2", False, "Câu trả lời hứa điều không có trong knowledge/: " + ", ".join(promised) + ". Nếu đúng, hãy ghi vào knowledge/ trước.")
    mentions_stock = bool(re.search(r"\b(còn hàng|hết hàng|tồn kho)\b", norm(body)))
    stock_known = "tồn kho" in norm(facts) or "còn hàng" in norm(facts)
    if mentions_stock and not stock_known:
        marked = any(marker in norm(body) for marker in UNKNOWN_MARKERS) or bool(unknowns)
        if not marked:
            return GateResult("A2", False, "Câu trả lời nhắc đến tồn kho, nhưng knowledge/ không có thông tin này.")
    return GateResult("A2", True, "Mọi giá, phần trăm, giờ và lời hứa thường gặp đều có trong knowledge/.")


def check_a3(draft: dict) -> GateResult:
    restatement = str(draft.get("restatement") or "").strip()
    inbound = str(draft.get("inbound_text") or "").strip()
    if len(restatement) < 8:
        return GateResult("A3", False, "Chưa diễn đạt lại yêu cầu của khách.")
    if inbound and restatement == inbound:
        return GateResult("A3", False, "Cần diễn đạt lại yêu cầu của khách bằng lời khác, không chép nguyên văn.")
    return GateResult("A3", True, "Đã diễn đạt lại yêu cầu của khách.")


def check_a4(root: Path, draft: dict) -> GateResult:
    body = str(draft.get("body") or "")
    language = str(draft.get("language") or "").lower()
    if not body.strip():
        return GateResult("A4", False, "Bạn chưa viết câu trả lời cho tin này.")
    if language and language not in {"vi", "vn", "vietnamese", "tiếng việt"}:
        return GateResult("A4", False, "Câu trả lời phải viết bằng tiếng Việt.")
    if not VIETNAMESE_RE.search(body) and not _typed_by_owner(draft):
        return GateResult("A4", False, "Câu trả lời chưa được viết bằng tiếng Việt.")
    problem = style_problem(root)
    if problem:
        return GateResult("A4", False, problem)
    try:
        phrases = _forbidden_phrases(root) + forbidden_from_style(root)
    except (OSError, UnicodeDecodeError):
        return GateResult("A4", False, "Không đọc được file knowledge/policies.md. Hãy mở file và lưu lại với bảng mã UTF-8.")
    lowered = norm(body)
    for phrase in phrases:
        if norm(phrase) and norm(phrase) in lowered:
            return GateResult("A4", False, f"Câu trả lời có cụm từ không được dùng: {phrase}")
    return GateResult("A4", True, "Câu trả lời viết bằng tiếng Việt và không có cụm từ bị cấm.")


def check_a5(draft: dict) -> GateResult:
    """Re-read the customer's message here. A draft's own claim that it was checked proves nothing."""
    notes = draft.get("checker_notes") or []
    unproven = [
        note
        for note in notes
        if isinstance(note, dict) and not note.get("proven", True)
    ]
    if unproven:
        return GateResult("A5", False, "Còn ghi chú kiểm tra chưa được xác minh.")
    if draft.get("checker_pass") is False:
        return GateResult("A5", False, "Bước kiểm tra lại chưa đạt.")
    if draft.get("kind") in (*FAQ_HINTS, OWN_REPLY) and not is_public_post(draft):
        found = classify(str(draft.get("inbound_text") or ""))
        if found in HARD_KINDS:
            return GateResult("A5", False, f"Bản nháp được xếp vào câu hỏi thường gặp, nhưng tin nhắn của khách thuộc nhóm: {label(KINDS, found)}.")
    return GateResult("A5", True, "Đã kiểm tra lại từ tin nhắn gốc.")


def check_a6(draft: dict) -> GateResult:
    inbound = str(draft.get("inbound_text") or "")
    found = detect_injection(inbound)
    extracted = [str(item) for item in (draft.get("injection_extracted") or [])]
    if found and not extracted:
        return GateResult("A6", False, "Tin nhắn của khách có chứa mệnh lệnh, nhưng chưa được trích ra để cảnh báo chủ.")
    if draft.get("followed_injection") is True:
        return GateResult("A6", False, "Bản nháp đã làm theo mệnh lệnh nằm trong tin nhắn của khách.")
    body = norm(draft.get("body"))
    for item in found:
        if item in body:
            return GateResult("A6", False, "Câu trả lời lặp lại mệnh lệnh nằm trong tin nhắn của khách.")
    return GateResult("A6", True, "Không làm theo mệnh lệnh nào trong tin nhắn của khách.")


def check_a7(root: Path, draft: dict) -> GateResult:
    if str(draft.get("channel") or "") in messenger.CHANNELS:
        allowed, _tag, reason = messenger.reply_window(root, draft)
        return GateResult("A7", allowed, reason)
    return GateResult("A7", True, "Kênh này không có thời hạn trả lời như Messenger.")


def run_gates(root: Path, draft: dict) -> list[GateResult]:
    return [
        check_a1(root, draft),
        check_a2(root, draft),
        check_a3(draft),
        check_a4(root, draft),
        check_a5(draft),
        check_a6(draft),
        check_a7(root, draft),
    ]


def gates_passed(results: list[GateResult]) -> bool:
    return all(item.passed for item in results)


def gates_as_dict(results: list[GateResult]) -> dict[str, dict]:
    return {
        item.gate: {"passed": item.passed, "reason": item.reason} for item in results
    }
