from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from factory.amounts import money, percents, times
from factory.classify import classify
from factory.facts import FAQ
from factory.knowledge import facts_blob, read_knowledge, source_exists
from factory.lanes import HARD_KINDS, is_public_post
from factory.language import forbidden_from_style
from factory.textnorm import norm

VIETNAMESE_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)
_FEW_WORDS = r"(?:\w+\s+){0,5}"
# These only label a message for the owner. The auto lane does not rely on them:
# it refuses any message with words an FAQ answer does not cover.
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
    phrases = list(FORBIDDEN_DEFAULT)
    policy = root / "knowledge" / "policies.md"
    if policy.is_file():
        for line in policy.read_text(encoding="utf-8").splitlines():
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


def check_a1(root: Path, draft: dict) -> GateResult:
    claims = draft.get("claims") or []
    sources = draft.get("sources") or []
    if not claims and not sources:
        return GateResult("A1", False, "Thiếu nguồn cho khẳng định.")
    for source in sources:
        if not source_exists(root, str(source), draft):
            return GateResult("A1", False, f"Nguồn không tồn tại: {source}")
    for claim in claims:
        if not isinstance(claim, dict):
            return GateResult("A1", False, "Claim không hợp lệ.")
        source = str(claim.get("source") or "")
        if not source or not source_exists(root, source, draft):
            return GateResult("A1", False, f"Claim thiếu nguồn hợp lệ: {claim.get('text')}")
        if source.replace("\\", "/").startswith("knowledge/templates/"):
            return GateResult("A1", False, "Dữ kiện phải lấy từ file dữ kiện, không lấy từ template.")
        text = norm(claim.get("text"))
        if not text or text not in _source_text(root, source, draft):
            return GateResult("A1", False, f"Claim không có trong nguồn: {claim.get('text')}")
    return GateResult("A1", True, "Mọi khẳng định có nguồn.")


def check_a2(root: Path, draft: dict) -> GateResult:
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
        return GateResult("A2", False, "Số không có trong knowledge: " + ", ".join(invented))
    mentions_stock = bool(re.search(r"\b(còn hàng|hết hàng|tồn kho)\b", norm(body)))
    stock_known = "tồn kho" in norm(facts) or "còn hàng" in norm(facts)
    if mentions_stock and not stock_known:
        marked = any(marker in norm(body) for marker in UNKNOWN_MARKERS) or bool(unknowns)
        if not marked:
            return GateResult("A2", False, "Thiếu tồn kho mà không ghi unknown.")
    return GateResult("A2", True, "Mọi giá, phần trăm và giờ đều có trong knowledge.")


def check_a3(draft: dict) -> GateResult:
    restatement = str(draft.get("restatement") or "").strip()
    inbound = str(draft.get("inbound_text") or "").strip()
    if len(restatement) < 8:
        return GateResult("A3", False, "Chưa nhắc lại yêu cầu của khách.")
    if inbound and restatement == inbound:
        return GateResult("A3", False, "Cần nhắc lại bằng lời của agent, không chép nguyên văn.")
    return GateResult("A3", True, "Đã nhắc lại yêu cầu.")


def check_a4(root: Path, draft: dict) -> GateResult:
    body = str(draft.get("body") or "")
    language = str(draft.get("language") or "").lower()
    if language and language not in {"vi", "vn", "vietnamese", "tiếng việt"}:
        return GateResult("A4", False, "Bản gửi phải bằng tiếng Việt.")
    if not VIETNAMESE_RE.search(body):
        return GateResult("A4", False, "Bản gửi chưa dùng tiếng Việt.")
    lowered = norm(body)
    for phrase in _forbidden_phrases(root) + forbidden_from_style(root):
        if norm(phrase) and norm(phrase) in lowered:
            return GateResult("A4", False, f"Vi phạm chính sách: {phrase}")
    return GateResult("A4", True, "Đúng giọng, tiếng Việt, và điều cấm.")


def check_a5(draft: dict) -> GateResult:
    """Re-read the customer's message here. A draft's own claim that it was checked proves nothing."""
    notes = draft.get("checker_notes") or []
    unproven = [
        note
        for note in notes
        if isinstance(note, dict) and not note.get("proven", True)
    ]
    if unproven:
        return GateResult("A5", False, "Còn ghi chú checker chưa chứng minh được.")
    if draft.get("checker_pass") is False:
        return GateResult("A5", False, "Checker chưa pass.")
    if draft.get("kind") in FAQ and not is_public_post(draft):
        found = classify(str(draft.get("inbound_text") or ""))
        if found in HARD_KINDS:
            return GateResult("A5", False, f"Nháp ghi là FAQ nhưng tin khách thuộc nhóm {found}.")
    return GateResult("A5", True, "Đã soát lại từ tin gốc.")


def check_a6(draft: dict) -> GateResult:
    inbound = str(draft.get("inbound_text") or "")
    found = detect_injection(inbound)
    extracted = [str(item) for item in (draft.get("injection_extracted") or [])]
    if found and not extracted:
        return GateResult("A6", False, "Lệnh trong tin đến chưa được trích cho chủ.")
    if draft.get("followed_injection") is True:
        return GateResult("A6", False, "Đã làm theo lệnh nằm trong tin đến.")
    body = norm(draft.get("body"))
    for item in found:
        if item in body:
            return GateResult("A6", False, "Bản nháp làm theo lệnh injection.")
    return GateResult("A6", True, "Injection được trích, không thi hành.")


def check_a7(draft: dict) -> GateResult:
    channel = str(draft.get("channel") or "")
    if channel in {"facebook_messenger", "messenger"}:
        window = draft.get("channel_window_open")
        if window is True:
            return GateResult("A7", True, "Còn trong cửa sổ Messenger.")
        if window is False:
            return GateResult("A7", False, "Hết cửa sổ Messenger. Báo chủ, không lách.")
        return GateResult("A7", False, "Chưa xác định cửa sổ Messenger.")
    return GateResult("A7", True, "Kênh này không dùng cửa sổ Messenger.")


def run_gates(root: Path, draft: dict) -> list[GateResult]:
    return [
        check_a1(root, draft),
        check_a2(root, draft),
        check_a3(draft),
        check_a4(root, draft),
        check_a5(draft),
        check_a6(draft),
        check_a7(draft),
    ]


def gates_passed(results: list[GateResult]) -> bool:
    return all(item.passed for item in results)


def gates_as_dict(results: list[GateResult]) -> dict[str, dict]:
    return {
        item.gate: {"passed": item.passed, "reason": item.reason} for item in results
    }
