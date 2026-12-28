"""The assistant as something installed on this machine: its icon, and starting with Windows."""

from __future__ import annotations

import shutil
from pathlib import Path

from factory import shortcut
from factory.install import machine_kind

NAME = "Trợ lý"
# Where each icon goes, as Windows names the folder.
PLACES = {"icon": ("Desktop", "Programs"), "startup": ("Startup",)}


class AssistantError(ValueError):
    pass


def command(option: str = "") -> str:
    launcher = ".\\tro-ly.cmd" if machine_kind() == "windows" else "./tro-ly"
    return f"{launcher} {option}".strip()


# --- icons and starting with Windows -------------------------------------------------------------


def _links(kind: str) -> list[Path]:
    if machine_kind() != "windows":
        raise AssistantError(f"Phần này hiện chỉ có trên Windows. Trên máy này, hãy mở Trợ lý bằng {command()}.")
    return [shortcut.special_folder(one) / f"{NAME}.lnk" for one in PLACES[kind]]


def set_links(root: Path, kind: str, on: bool) -> list[Path]:
    links = _links(kind)
    program = shutil.which("claude") or ""
    for link in links:
        if on:
            shortcut.make_shortcut(link, root / "tro-ly.cmd", program if program.lower().endswith(".exe") else "")
        else:
            link.unlink(missing_ok=True)
    return links


def has_links(kind: str) -> bool:
    return all(one.exists() for one in _links(kind))


def status() -> str:
    if machine_kind() != "windows":
        return ""
    return "\n".join([
        f"- Biểu tượng ngoài màn hình: {'có' if has_links('icon') else 'chưa có'}",
        f"- Tự mở khi đăng nhập Windows: {'có' if has_links('startup') else 'không'}",
    ])
