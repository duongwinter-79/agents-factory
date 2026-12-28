from __future__ import annotations

import platform
import shutil


def runtime_available() -> bool:
    return bool(shutil.which("python3") or shutil.which("python"))


def machine_kind() -> str:
    system = platform.system().lower()
    if system.startswith("win"):
        return "windows"
    if system == "darwin":
        return "macos"
    return "linux"


def runtime_install_command(kind: str | None = None) -> str:
    machine = kind or machine_kind()
    if machine == "windows":
        return "winget install --id Python.Python.3.12 -e"
    if machine == "macos":
        return "brew install python"
    return "sudo apt-get install -y python3"


def claude_install_command(kind: str | None = None) -> str:
    if (kind or machine_kind()) == "windows":
        return "winget install --id Anthropic.ClaudeCode -e"
    return "curl -fsSL https://claude.ai/install.sh | bash"


def setup_command(kind: str | None = None) -> str:
    machine = kind or machine_kind()
    if machine == "windows":
        return ".\\setup.cmd"
    return "./setup"


def doctor_command(kind: str | None = None) -> str:
    machine = kind or machine_kind()
    if machine == "windows":
        return ".\\doctor.cmd"
    return "./doctor"


def render_missing_runtime(kind: str | None = None) -> str:
    command = runtime_install_command(kind)
    return (
        "Máy chưa có Python, phần mềm mà Trợ lý cần để chạy. "
        f"Hãy mở terminal và chạy lệnh này để cài: `{command}`. "
        "Bạn không cần biết cách dùng Python."
    )
