"""Keeps a secret on this machine so that its file is useless to anyone else.

Windows ties it to the owner's account. That stops a copied file and a program that only reads files. It does not stop
a program running as the owner: see docs/safety-model.md.
"""

from __future__ import annotations

import ctypes
import os
from pathlib import Path

from factory.files import replace_file

PURPOSE = b"agents-factory page key"
NO_WINDOW = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("data", ctypes.POINTER(ctypes.c_char))]


def _blob(value: bytes) -> _Blob:
    return _Blob(len(value), ctypes.cast(ctypes.create_string_buffer(value, len(value)), ctypes.POINTER(ctypes.c_char)))


def _windows(name: str, value: bytes) -> bytes:
    given, purpose, out = _blob(value), _blob(PURPOSE), _Blob()
    done = getattr(ctypes.WinDLL("crypt32", use_last_error=True), name)(
        ctypes.byref(given), None, ctypes.byref(purpose), None, None, NO_WINDOW, ctypes.byref(out)
    )
    if not done:
        raise OSError(ctypes.get_last_error(), "Windows không khóa hoặc mở được khóa của Page.")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(out.data, ctypes.c_void_p))


def save(path: Path, secret: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = _windows("CryptProtectData", secret) if os.name == "nt" else secret
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.unlink(missing_ok=True)
    with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600), "wb") as handle:
        handle.write(kept)
    replace_file(temporary, path)


def load(path: Path) -> bytes:
    kept = path.read_bytes()
    return _windows("CryptUnprotectData", kept) if os.name == "nt" else kept
