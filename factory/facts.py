from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from factory.hashutil import digest
from factory.knowledge import read_knowledge, still_sample
from factory.replies import OWN_REPLY, current

# kind: (template id, fact file, placeholder the template must contain)
FAQ = {
    "faq_hours": ("faq-hours", "knowledge/hours.md", "{{hours}}"),
    "faq_price": ("faq-price", "knowledge/prices.md", "{{prices}}"),
    "faq_address": ("faq-address", "knowledge/address.md", "{{address}}"),
}
FACT_FILES = tuple(fact_file for _template, fact_file, _placeholder in FAQ.values())


@dataclass(frozen=True)
class FaqReply:
    template_id: str
    body: str = ""
    claims: list[dict] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    problem: str | None = None


def template_file(template_id: str) -> str:
    return f"knowledge/templates/{template_id}.md"


def _read(root: Path, relative: str) -> str:
    try:
        return read_knowledge(root, relative)
    except (OSError, UnicodeDecodeError):
        return ""


def fact_lines(root: Path, relative: str) -> list[str]:
    """Facts are the bullet lines. Headings and notes to the owner are not sent to customers."""
    lines = [line.strip() for line in _read(root, relative).splitlines()]
    return [line[2:].strip() for line in lines if line.startswith(("- ", "* ")) and line[2:].strip()]


def sample_problem(root: Path, relative: str) -> str | None:
    if relative not in FACT_FILES or not still_sample(root, relative):
        return None
    return (
        f"File {relative} vẫn là thông tin của cửa hàng mẫu. Hãy thay bằng thông tin thật của bạn, "
        "hoặc xóa chữ “mẫu” trong file nếu thông tin đã đúng."
    )


def template_version(root: Path, draft: dict) -> str | None:
    """Which template wording this draft is, or None when its body is not the current template plus facts."""
    kind = str(draft.get("kind") or "")
    if kind == OWN_REPLY:
        own = current(root, draft)
        return own.version if own else None
    if kind not in FAQ:
        return None
    reply = render_faq(root, kind)
    if not reply.body or (draft.get("template_id"), draft.get("body")) != (reply.template_id, reply.body):
        return None
    return current_template_version(root, kind)


def current_template_version(root: Path, kind: str) -> str:
    return digest(_read(root, template_file(FAQ[kind][0])).split())


def render_faq(root: Path, kind: str) -> FaqReply:
    """Build the reply from the current facts, so a changed price can never leave an old one in a template."""
    template_id, fact_file, placeholder = FAQ[kind]
    source = template_file(template_id)
    text = " ".join(
        line.strip()
        for line in _read(root, source).splitlines()
        if line.strip() and not line.strip().startswith("#")
    )
    facts = fact_lines(root, fact_file)
    if not text:
        return FaqReply(template_id, problem=f"Thiếu file câu trả lời mẫu {source}.")
    if placeholder not in text:
        return FaqReply(
            template_id,
            problem=f"File {source} chưa có chỗ điền {placeholder}, nên câu trả lời có thể không khớp với {fact_file}.",
        )
    sample = sample_problem(root, fact_file)
    if sample:
        return FaqReply(template_id, problem=sample)
    if not facts:
        return FaqReply(template_id, problem=f"File {fact_file} chưa có thông tin nào. Mỗi thông tin cần nằm trên một dòng bắt đầu bằng `- `.")
    body = text.replace(placeholder, "; ".join(facts))
    if "{{" in body:
        return FaqReply(template_id, problem=f"File {source} còn chỗ trống mà Trợ lý chưa điền được.")
    return FaqReply(
        template_id,
        body,
        [{"text": fact, "source": fact_file} for fact in facts],
        [fact_file, source],
    )
