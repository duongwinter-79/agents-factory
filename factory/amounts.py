from __future__ import annotations

import re

from factory.textnorm import norm

_SCALE = {"k": 10**3, "nghìn": 10**3, "ngàn": 10**3, "tr": 10**6, "triệu": 10**6, "tỷ": 10**9, "tỉ": 10**9}
_MULT = "nghìn|ngàn|triệu|tr|tỷ|tỉ|k"
_NUM = r"\d{1,3}(?:[., ]\d{3})+(?!\d)|\d+(?:[.,]\d+)?"
_SPLIT_RE = re.compile(rf"(?<![\d.,])(\d+)\s*({_MULT})\s*(\d{{1,3}})(?!\w|\s*(?:{_MULT})\b)")
_MONEY_RE = re.compile(
    rf"(?<![\w.,])(\$)?\s*({_NUM})\s*({_MULT})?\s*(đồng|vnđ|vnd|đ|₫|usd|\$)?(?!\w)"
)
_PERCENT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:%|phần trăm)")
_TIME_RE = re.compile(r"(?<!\d)(\d{1,2})\s*(?::|h|giờ)\s*(\d{2})?(?!\d)")


def _value(raw: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:[., ]\d{3})+", raw):
        return float(re.sub(r"\D", "", raw))
    return float(raw.replace(",", "."))


def money(text: str) -> set[str]:
    found: set[str] = set()

    def split(match: re.Match) -> str:
        scale = _SCALE[match.group(2)]
        value = float(f"{match.group(1)}.{match.group(3)}") * scale
        found.add(f"{int(round(value))} đồng")
        return " "

    rest = _SPLIT_RE.sub(split, norm(text))
    for dollar, number, mult, unit in _MONEY_RE.findall(rest):
        grouped = re.fullmatch(r"[1-9]\d{0,2}(?:[.,]\d{3})+", number)
        bare = re.fullmatch(r"[1-9]\d{4,8}", number)
        if not (dollar or mult or unit or grouped or bare):
            continue
        value = int(round(_value(number) * _SCALE.get(mult, 1)))
        found.add(f"{value} {'usd' if dollar or unit in {'usd', '$'} else 'đồng'}")
    return found


def percents(text: str) -> set[str]:
    return {f"{_value(item):g}%" for item in _PERCENT_RE.findall(norm(text))}


def times(text: str) -> set[str]:
    return {f"{int(hour)}:{minute or '00'}" for hour, minute in _TIME_RE.findall(norm(text))}
