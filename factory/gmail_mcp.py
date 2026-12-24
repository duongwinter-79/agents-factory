"""What the Gmail MCP server may do here: search and read threads, nothing else."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

SERVER = "gmail"
# Google's endpoint without send_message, reply and forward. The /mcp/v1 endpoint has them.
URL = "https://gmailmcp.googleapis.com/mcp/v1self"
# offline_access only keeps the sign-in alive; without it Google asks again every hour.
SCOPES = "https://www.googleapis.com/auth/gmail.readonly offline_access"
CALLBACK_PORT = 8080

SEARCH_TOOL = f"mcp__{SERVER}__search_threads"
THREAD_TOOL = f"mcp__{SERVER}__get_thread"
READ_ONLY_TOOLS = frozenset({SEARCH_TOOL, THREAD_TOOL})
FORMATS_WITH_TEXT = frozenset({None, "", "MESSAGE_FORMAT_UNSPECIFIED", "PLAIN_TEXT"})

CLIENT_ID_RE = re.compile(r"[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com")


def why_blocked(call: object) -> str | None:
    """Reason to refuse a Gmail tool call, or None. Unknown tools are refused, including ones Google adds later."""
    if not isinstance(call, dict):
        return "Không đọc được lệnh gọi Gmail."
    name = str(call.get("tool_name") or "")
    if name not in READ_ONLY_TOOLS:
        return f"Trợ lý chỉ được tìm và đọc thư. Không dùng {name or 'tool không tên'}."
    arguments = call.get("tool_input")
    if name == THREAD_TOOL:
        wanted = arguments.get("messageFormat") if isinstance(arguments, dict) else None
        if wanted not in FORMATS_WITH_TEXT:
            return "Đọc thread bằng messageFormat PLAIN_TEXT để lấy đủ nội dung thư."
    return None


def server_config(client_id: str) -> dict:
    return {
        "type": "http",
        "url": URL,
        "oauth": {"clientId": client_id, "callbackPort": CALLBACK_PORT, "scopes": SCOPES},
    }


def connect(root: Path, client_id: str) -> int:
    """Register the server and sign in. Claude Code asks for the client secret itself, so it never passes through here."""
    value = (client_id or "").strip()
    if not CLIENT_ID_RE.fullmatch(value):
        raise ValueError("Client ID phải có dạng số-chữ.apps.googleusercontent.com. Không gõ Client secret vào ô này.")
    claude = shutil.which("claude")
    if not claude:
        raise ValueError("Không thấy lệnh claude trên máy.")
    config = json.dumps(server_config(value), separators=(",", ":"))
    added = subprocess.run(
        [claude, "mcp", "add-json", SERVER, config, "--scope", "local", "--client-secret"], cwd=root, check=False
    )
    if added.returncode:
        return added.returncode
    return subprocess.run([claude, "mcp", "login", SERVER], cwd=root, check=False).returncode


def server_problem(lines: list[str]) -> str | None:
    """Check the `claude mcp list` lines for the Gmail server."""
    mine = [line for line in lines if line.strip().lower().startswith(f"{SERVER}:")]
    if not mine:
        return "Gmail MCP chưa nối trong thư mục này. Chủ chạy `gmail-connect.cmd` hoặc `./gmail-connect`."
    if not any(URL in line.split() for line in mine):
        return f"Gmail MCP đang trỏ địa chỉ khác {URL}. Địa chỉ khác có thể có tool gửi thư."
    # Google answers before sign-in, so "Connected" does not prove the owner has signed in.
    if not any(re.search(r"(?<!not )\bconnected\b", line, re.I) for line in mine):
        return "Gmail MCP chưa dùng được. Chủ gõ `claude mcp login gmail` trong terminal."
    return None
