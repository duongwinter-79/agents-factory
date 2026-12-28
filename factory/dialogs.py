"""Windows of the system itself, for what a web page must not decide or cannot do."""

from __future__ import annotations

import ctypes
import subprocess
import sys

from factory.install import machine_kind

SECONDS = 120
# Yes and No, a warning sign, No chosen beforehand, in front of every other window.
LOOK = 0x4 | 0x30 | 0x100 | 0x1000 | 0x10000 | 0x40000
YES = 6
PICK = """
import sys, tkinter
from tkinter import filedialog
root = tkinter.Tk()
root.withdraw()
root.attributes("-topmost", True)
sys.stdout.reconfigure(encoding="utf-8")
print(filedialog.askdirectory(parent=root, title=sys.argv[1], mustexist=True))
"""


class DialogError(ValueError):
    pass


def confirm_box(title: str, text: str) -> bool:
    """True only when a person at this machine pressed Yes in time."""
    if machine_kind() != "windows":
        raise DialogError("Phần này hiện chỉ có trên Windows.")
    ask = ctypes.WinDLL("user32").MessageBoxTimeoutW
    ask.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_ushort, ctypes.c_uint]
    return ask(None, text, title, LOOK, 0, SECONDS * 1000) == YES


def pick_folder(title: str) -> str:
    """The folder the owner picked, or an empty text."""
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if machine_kind() == "windows" else {}
    try:
        done = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", PICK, title], capture_output=True, encoding="utf-8", errors="replace",
            timeout=SECONDS * 3, stdin=subprocess.DEVNULL, check=False, **options,
        )
    except subprocess.TimeoutExpired:
        return ""
    except OSError as exc:
        raise DialogError("Không mở được hộp chọn thư mục. Hãy dán đường dẫn vào ô bên cạnh.") from exc
    if done.returncode:
        raise DialogError("Không mở được hộp chọn thư mục. Hãy dán đường dẫn vào ô bên cạnh.")
    return done.stdout.strip()
