from __future__ import annotations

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

# Words that do not change what an FAQ question asks. Anything else sends the message to the owner.
FILLER = frozenset(
    """shop cửa hàng quán tiệm bên mình em anh chị bạn ad admin ơi ạ à vậy thế nhé nha nhỉ với cho
    hỏi xin chào hello hi dạ là có không ko thì của ở tại nằm gói dịch vụ các những như nào gì lúc
    giờ đến từ làm việc biết muốn được để cảm ơn xem báo""".split()
)
MAX_FAQ_WORDS = 20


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


def unfamiliar_words(kind: str, text: str, fact_text: str) -> list[str]:
    """Words the FAQ answer may not cover. Numbers always count: the customer means something specific."""
    known = set(FILLER)
    for source in (*FAQ_HINTS.get(kind, ()), fact_text):
        known.update(word for word in words(norm(source)) if not any(c.isdigit() for c in word))
    message = norm(text)
    if message == fold(text):
        known |= {fold(word) for word in known}
    return [word for word in words(message) if word not in known]
