"""Services connected through the owner's claude.ai account. Sign-in happens on the service's own page."""

from __future__ import annotations

import re
import shutil
import subprocess
import webbrowser
from dataclasses import dataclass

CONNECTORS_PAGE = "https://claude.ai/customize/connectors"
# `claude mcp add --web` opens the connect page for one service.
WEB_ADD_VERSION = (2, 1, 330)


@dataclass(frozen=True)
class Service:
    title: str
    url: str
    match: str
    use: str


SERVICES = {
    "gmail": Service("Gmail", "https://gmailmcp.googleapis.com/mcp/v1", "gmail", "đọc, soạn, gửi và sắp xếp thư"),
    "google-drive": Service("Google Drive", "https://drivemcp.googleapis.com/mcp/v1", "drive", "tìm và đọc tài liệu trên Drive"),
    "meta-ads": Service("Quảng cáo Meta", "https://mcp.facebook.com/ads", "mcp.facebook.com/ads", "xem và quản lý quảng cáo Facebook, Instagram"),
}
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
LINE_RE = re.compile(r"^(?P<name>.+?): (?P<target>\S+).* - (?P<status>.+)$")


class ConnectionProblem(ValueError):
    pass


def run_claude(*args: str, timeout: int = 60, words: str | None = None) -> subprocess.CompletedProcess | None:
    """None when it is missing, fails to start or takes too long."""
    program = shutil.which("claude")
    if not program:
        return None
    try:
        return subprocess.run(
            [program, *args], check=False, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, **({"stdin": subprocess.DEVNULL} if words is None else {"input": words}),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def claude_version() -> tuple[int, ...] | None:
    done = run_claude("--version", timeout=15)
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", done.stdout) if done else None
    return tuple(int(one) for one in match.groups()) if match else None


def signed_in() -> bool:
    done = run_claude("auth", "status", timeout=20)
    return bool(done and done.returncode == 0)


def parse_list(text: str) -> list[dict]:
    found = []
    for line in text.splitlines():
        if match := LINE_RE.match(line.strip()):
            status = match.group("status").lower()
            state = "connected" if re.search(r"(?<!not )\bconnected\b", status) else "needs_sign_in" if "auth" in status else "error"
            found.append({"name": match.group("name"), "url": match.group("target"), "state": state})
    return found


def list_connections() -> list[dict] | None:
    """None when Claude Code cannot be asked."""
    done = run_claude("mcp", "list")
    return parse_list(done.stdout) if done and done.returncode == 0 else None


def service_state(key: str, connections: list[dict] | None) -> str:
    if connections is None:
        return "unknown"
    match = SERVICES[key].match
    states = [one["state"] for one in connections if match in f"{one['name']} {one['url']}".lower()]
    return "connected" if "connected" in states else states[0] if states else "not_connected"


def others(found: list[dict]) -> list[dict]:
    """Connected services this program has no special text for."""
    matches = [one.match for one in SERVICES.values()]
    return [
        {"name": one["name"].removeprefix("claude.ai "), "state": one["state"]}
        for one in found if not any(match in f"{one['name']} {one['url']}".lower() for match in matches)
    ]


def connect(name: str, url: str | None = None) -> str:
    """Open the page where the owner connects one service. Nothing secret passes through here."""
    service = SERVICES.get(name)
    address = url or (service.url if service else None)
    if not address:
        raise ConnectionProblem(f"Trợ lý chưa biết địa chỉ của {name}. Các dịch vụ có sẵn: {', '.join(SERVICES)}.")
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d+)?(?:/[\w./-]*)?", address):
        raise ConnectionProblem("Địa chỉ kết nối phải bắt đầu bằng https:// và không chứa thông tin bí mật.")
    if not NAME_RE.fullmatch(name):
        raise ConnectionProblem("Tên dịch vụ chỉ gồm chữ không dấu, số và dấu gạch ngang, ví dụ lich-lam-viec.")
    title = service.title if service else name
    version = claude_version()
    if version is None:
        raise ConnectionProblem("Máy chưa có Claude Code.")
    done = run_claude("mcp", "add", "--web", name, address) if version >= WEB_ADD_VERSION else None
    if done and done.returncode == 0:
        return (done.stdout or done.stderr).strip()
    webbrowser.open(CONNECTORS_PAGE)
    lines = [f"Hãy mở trang {CONNECTORS_PAGE}, tìm {title}, bấm Connect rồi đăng nhập."]
    if not service or name == "meta-ads":
        lines.append(f"Nếu danh sách không có {title}, hãy chọn thêm connector tùy chỉnh và nhập địa chỉ {address}")
    lines.append("Dùng đúng tài khoản Claude đang đăng nhập trong Claude Code. Kết nối xong, Trợ lý dùng được ngay từ tin nhắn tiếp theo của bạn.")
    return "\n".join(lines)
