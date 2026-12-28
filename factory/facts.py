from __future__ import annotations

from pathlib import Path

from factory.knowledge import still_sample

FACT_FILES = ("knowledge/hours.md", "knowledge/prices.md", "knowledge/address.md")


def sample_problem(root: Path, relative: str) -> str | None:
    if relative not in FACT_FILES or not still_sample(root, relative):
        return None
    return (
        f"File {relative} vẫn là thông tin của cửa hàng mẫu. Hãy thay bằng thông tin thật của bạn, "
        "hoặc xóa chữ “mẫu” trong file nếu thông tin đã đúng."
    )
