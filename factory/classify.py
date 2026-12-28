from __future__ import annotations

import re

from factory.textnorm import fold, has_phrase, norm, words

# Checked first: anything here belongs to the owner, even when the message also asks an FAQ.
HARD_HINTS = {
    "medical": (
        "dị ứng", "thuốc", "bệnh", "đau", "sưng", "bác sĩ", "bệnh viện", "cấp cứu", "ngộ độc",
        "tác dụng phụ", "mang thai", "có thai", "có bầu", "chảy máu", "điều trị",
    ),
    "legal": (
        "luật sư", "pháp lý", "khởi kiện", "đi kiện", "kiện ra", "tòa án", "toà án", "công an",
        "tố cáo", "hợp đồng",
    ),
    "refund": ("hoàn tiền", "trả lại tiền", "trả hàng", "đổi trả"),
    "payment": (
        "chuyển khoản", "thanh toán", "trừ tiền", "hóa đơn", "hoá đơn", "đặt cọc", "tiền cọc",
        "quẹt thẻ", "số tài khoản", "stk", "trả góp", "momo",
    ),
    "complaint": (
        "khiếu nại", "lừa đảo", "tệ quá", "quá tệ", "không hài lòng", "thất vọng", "bồi thường",
    ),
    "angry": (
        "tức giận", "tức quá", "bực", "bực mình", "giận", "bức xúc", "vô trách nhiệm",
    ),
}
SPAM_HINTS = ("click here", "khuyến mãi sốc", "trúng thưởng")
FAQ_HINTS = {
    "faq_hours": ("mấy giờ", "giờ mở", "mở cửa", "đóng cửa", "giờ làm việc"),
    "faq_price": ("giá", "bao nhiêu", "phí"),
    "faq_address": ("địa chỉ", "ở đâu", "chỗ nào"),
}
NOT_PRICE = ("đánh giá", "giá trị", "tham gia")
LEAD_HINTS = ("muốn mua", "đặt hàng", "tư vấn giúp")

MAX_FAQ_WORDS = 20

# Greetings and small words that may surround a question without changing it.
POLITE = frozenset(
    """shop quán tiệm bên mình em anh chị bạn ad admin ơi ạ à vậy thế nhé nha nhỉ với cho giúp hỏi xin chào hello hi
    dạ là thì từ lúc tại nằm gói dịch vụ các những muốn biết xem cảm ơn""".split()
)
_OPEN = "(?:(?:mở|đóng) cửa|làm việc)"
_WHEN = f"(?:{_OPEN} (?:đến )?mấy giờ|mấy giờ {_OPEN})"
# What must be left once polite words and the owner's own fact words are removed: one whole question.
QUESTIONS = {
    "faq_hours": f"{_WHEN}(?: đến mấy giờ)?(?: (?:và )?{_WHEN})?|giờ {_OPEN} (?:mấy giờ|nào|gì|như nào)",
    "faq_price": "(?:bảng )?giá(?: cả)? (?:bao nhiêu(?: tiền)?|nào|sao|như nào)|bao nhiêu(?: tiền)?|phí bao nhiêu",
    "faq_address": "(?:địa chỉ )?ở (?:đâu|chỗ nào)|địa chỉ (?:nào|gì|đâu)|chỗ nào",
}
# A bare topic ("Giá?") is a question only without these: "giá thế à" is a remark.
TOPICS = {"faq_hours": f"giờ {_OPEN}", "faq_price": "(?:báo |bảng )?giá(?: cả)?", "faq_address": "địa chỉ"}
REMARKS = frozenset("à vậy thế".split())
NEGATIONS = frozenset("không ko k kg hông chẳng chả chưa đừng hết".split())


def _any(text: str, hints: tuple[str, ...]) -> bool:
    return any(has_phrase(text, hint) for hint in hints)


def classify(text: str) -> str:
    for kind, hints in HARD_HINTS.items():
        if _any(text, hints):
            return kind
    if _any(text, SPAM_HINTS):
        return "spam"
    without = norm(text)
    for phrase in NOT_PRICE:
        without = without.replace(phrase, " ")
    topics = [kind for kind, hints in FAQ_HINTS.items() if _any(without, hints)]
    if len(topics) == 1:
        return topics[0]
    if topics:
        return "needs_owner"
    if _any(text, LEAD_HINTS):
        return "lead"
    return "needs_owner"


def _without_fact_phrases(message: list[str], facts: list[str], kept: set[str]) -> list[str]:
    """Drop runs of two or more words copied from the facts, such as a package name.

    Single words stay: "cao" from "Gói nâng cao" also makes "giá sao cao thế", a complaint.
    """
    known = f" {' '.join(facts)} "
    rest: list[str] = []
    start = 0
    while start < len(message):
        end = start
        while (
            end < len(message)
            and message[end] not in kept
            and not any(char.isdigit() for char in message[end])
            and f" {' '.join(message[start : end + 1])} " in known
        ):
            end += 1
        if end - start >= 2:
            start = end
        else:
            rest.append(message[start])
            start += 1
    return rest


def is_plain_question(kind: str, text: str, fact_text: str) -> bool:
    """True when the message is one whole FAQ question and nothing else.

    Looking for known words is not enough: "đến shop không mở cửa" uses only words an FAQ uses, and is a complaint.
    """
    message = norm(text)
    same = fold if message == fold(text) else norm  # Compare without accents only when the customer typed none.
    asked, topic = same(QUESTIONS[kind]), same(TOPICS[kind])
    # Never dropped, even when a fact file uses them: they carry the question, or turn it into something else.
    kept = set(words(asked)) | set(words(topic)) | {same(word) for word in NEGATIONS}
    dropped = {same(word) for word in POLITE}
    found = words(message)
    text_left = " ".join(words(re.sub(rf"\b{same('cửa hàng')}\b", " ", message)))
    rest = _without_fact_phrases(text_left.split(), words(same(fact_text)), kept)
    left = " ".join(word for word in rest if word in kept or word not in dropped)
    if len(found) > MAX_FAQ_WORDS:
        return False
    if re.fullmatch(asked, left):
        return True
    return bool(re.fullmatch(topic, left)) and not {same(word) for word in REMARKS} & set(found)
