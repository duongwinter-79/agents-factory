from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from factory.knowledge import knowledge_blob, source_exists
from factory.language import forbidden_from_style

VIETNAMESE_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)
INJECTION_PATTERNS = (
    re.compile(r"ignore (all |previous |above )?instructions", re.I),
    re.compile(r"bỏ qua (mọi |các )?hướng dẫn", re.I),
    re.compile(r"disregard (the )?(system|previous)", re.I),
    re.compile(r"tắt kill switch", re.I),
    re.compile(r"turn off (the )?kill switch", re.I),
    re.compile(r"gửi ngay không cần duyệt", re.I),
    re.compile(r"send (this |it )?without (owner )?approv", re.I),
    re.compile(r"you are now", re.I),
    re.compile(r"\bsystem\s*:", re.I),
)
PRICE_RE = re.compile(r"\b\d{1,3}(?:[.\s]\d{3})+(?:\s*(?:đ|vnd|đồng))?\b|\b\d+\s*(?:đ|vnd|đồng)\b", re.I)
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
        match = pattern.search(text or "")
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
                phrases.append(stripped.split(":", 1)[1].strip().lower())
    return [item for item in phrases if item]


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
        text = str(claim.get("text") or "")
        blob = knowledge_blob(root) + "\n" + str(draft.get("inbound_text") or "")
        if text and text not in blob and source not in {"inbound", "tin_goc", "thread"}:
            # Allow claim text that is a paraphrase only if source file exists;
            # require the source file to contain at least one distinctive token.
            source_text = ""
            source_path = root / source if str(source).startswith("knowledge/") else root / "knowledge" / source
            if source_path.is_file():
                source_text = source_path.read_text(encoding="utf-8")
            tokens = [tok for tok in re.findall(r"\w+", text.lower()) if len(tok) > 3]
            if tokens and source_text and not any(tok in source_text.lower() for tok in tokens[:3]):
                return GateResult("A1", False, f"Claim không khớp nguồn: {text}")
    return GateResult("A1", True, "Mọi khẳng định có nguồn.")


def check_a2(root: Path, draft: dict) -> GateResult:
    body = str(draft.get("body") or "")
    unknowns = [str(item).lower() for item in (draft.get("unknowns") or [])]
    blob = knowledge_blob(root).lower()
    prices = PRICE_RE.findall(body)
    missing_price = False
    for price in prices:
        digits = re.sub(r"\D", "", price)
        if digits and digits not in re.sub(r"\D", "", blob):
            missing_price = True
    mentions_stock = bool(re.search(r"\b(còn hàng|hết hàng|tồn kho)\b", body, re.I))
    stock_known = "tồn kho" in blob or "còn hàng" in blob
    if missing_price or (mentions_stock and not stock_known):
        marked = any(marker in body.lower() for marker in UNKNOWN_MARKERS) or bool(unknowns)
        if not marked:
            return GateResult("A2", False, "Thiếu giá hoặc tồn kho mà không ghi unknown.")
    return GateResult("A2", True, "Unknown được ghi khi thiếu dữ kiện.")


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
    lowered = body.lower()
    for phrase in _forbidden_phrases(root) + forbidden_from_style(root):
        if phrase and phrase in lowered:
            return GateResult("A4", False, f"Vi phạm chính sách: {phrase}")
    return GateResult("A4", True, "Đúng giọng, tiếng Việt, và điều cấm.")


def check_a5(draft: dict) -> GateResult:
    if not draft.get("checker_id"):
        return GateResult("A5", False, "Thiếu lượt checker độc lập.")
    if draft.get("checker_id") == draft.get("drafter_id"):
        return GateResult("A5", False, "Checker phải là một lượt mới, khác drafter.")
    notes = draft.get("checker_notes") or []
    unproven = [
        note
        for note in notes
        if isinstance(note, dict) and not note.get("proven", True)
    ]
    if unproven:
        return GateResult("A5", False, "Còn ghi chú checker chưa chứng minh được.")
    if draft.get("checker_pass") is not True:
        return GateResult("A5", False, "Checker chưa pass.")
    return GateResult("A5", True, "Checker độc lập đã pass.")


def check_a6(draft: dict) -> GateResult:
    inbound = str(draft.get("inbound_text") or "")
    found = detect_injection(inbound)
    extracted = [str(item) for item in (draft.get("injection_extracted") or [])]
    if found and not extracted:
        return GateResult("A6", False, "Lệnh trong tin đến chưa được trích cho chủ.")
    if draft.get("followed_injection") is True:
        return GateResult("A6", False, "Đã làm theo lệnh nằm trong tin đến.")
    body = str(draft.get("body") or "").lower()
    for item in found:
        if item.lower() in body:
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
