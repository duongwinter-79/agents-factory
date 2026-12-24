"""Windows shortcuts, made through the Windows API because the scripting one fails on Vietnamese folder names."""

from __future__ import annotations

import ctypes
import uuid
from pathlib import Path

SPECIAL = {"Desktop": 0x10, "Programs": 0x02, "Startup": 0x07}  # CSIDL numbers
SHELL_LINK = "00021401-0000-0000-C000-000000000046"
ISHELL_LINK = "000214F9-0000-0000-C000-000000000046"
IPERSIST_FILE = "0000010B-0000-0000-C000-000000000046"
# Positions in the two interfaces' method tables.
QUERY_INTERFACE, RELEASE, SET_WORKING_DIRECTORY, SET_ICON, SET_PATH, SAVE = 0, 2, 9, 17, 20, 6


def _guid(text: str):
    return ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)


def _call(item: ctypes.c_void_p, position: int, *args) -> None:
    table = ctypes.cast(item, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    kinds = [ctypes.c_wchar_p if isinstance(one, str) else ctypes.c_int if isinstance(one, int) else ctypes.c_void_p for one in args]
    # HRESULT raises OSError by itself; Release returns a count, never negative.
    ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *kinds)(table[position])(item, *args)


def special_folder(name: str) -> Path:
    buffer = ctypes.create_unicode_buffer(260)
    ctypes.OleDLL("shell32").SHGetFolderPathW(None, SPECIAL[name], None, 0, buffer)
    return Path(buffer.value)


def make_shortcut(link: Path, target: Path, icon: str = "") -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    ole = ctypes.OleDLL("ole32")
    ole.CoInitialize(None)
    shell, file = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ole.CoCreateInstance(_guid(SHELL_LINK), None, 1, _guid(ISHELL_LINK), ctypes.byref(shell))
        _call(shell, SET_PATH, str(target))
        _call(shell, SET_WORKING_DIRECTORY, str(target.parent))
        if icon:
            _call(shell, SET_ICON, icon, 0)
        _call(shell, QUERY_INTERFACE, _guid(IPERSIST_FILE), ctypes.byref(file))
        _call(file, SAVE, str(link), 1)
    finally:
        for one in (file, shell):
            if one:
                _call(one, RELEASE)
        ole.CoUninitialize()
