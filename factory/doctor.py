from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

from factory.facts import FAQ, render_faq
from factory.connectors import load_connectors
from factory.install import render_missing_runtime, runtime_available, runtime_install_command
from factory.state import load_state

SECRET_MARKERS = (
    "token",
    "secret",
    "password",
    "api_key",
    "apikey",
    "authorization",
    "bearer",
)


def _which(name: str) -> str | None:
    return shutil.which(name)


def _run_version(command: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = (completed.stdout or completed.stderr or "").strip()
    if not text:
        return None
    return text.splitlines()[0][:120]


def _redact_line(line: str) -> str:
    lowered = line.lower()
    if any(marker in lowered for marker in SECRET_MARKERS):
        return "[đã che dòng có vẻ chứa secret]"
    return line.rstrip()


def _mcp_status() -> dict:
    claude = _which("claude")
    if not claude:
        return {
            "checked": False,
            "reason": "Không thấy lệnh claude trên PATH.",
            "servers": [],
        }
    try:
        completed = subprocess.run(
            [claude, "mcp", "list"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=12,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {
            "checked": False,
            "reason": "Không chạy được claude mcp list.",
            "servers": [],
        }
    raw = (completed.stdout or "") + "\n" + (completed.stderr or "")
    lines = [_redact_line(line) for line in raw.splitlines() if line.strip()]
    servers: list[str] = []
    for line in lines:
        lowered = line.lower()
        if "gmail" in lowered or "facebook" in lowered or "meta" in lowered:
            servers.append(line)
    return {
        "checked": True,
        "exit_code": completed.returncode,
        "servers": servers,
        "line_count": len(lines),
    }


def _connector_secret_leak(root: Path) -> list[str]:
    leaks: list[str] = []
    folder = root / "connectors"
    if not folder.exists():
        return leaks
    for path in folder.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        for key in data:
            if any(marker in str(key).lower() for marker in SECRET_MARKERS):
                leaks.append(f"{path.name}: có field {key} — không được lưu token trong repo")
    return leaks


def run_doctor(root: Path) -> dict:
    state = load_state(root)
    connectors = load_connectors(root)
    runtime_ok = runtime_available()
    claude_path = _which("claude")
    claude_version = _run_version(["claude", "--version"]) if claude_path else None
    mcp = _mcp_status()
    gmail = connectors.get("gmail") or {}
    facebook = connectors.get("facebook") or {}
    ads = connectors.get("ads") or {}
    api_key_set = bool(os.environ.get("ANTHROPIC_API_KEY"))
    missing: list[str] = []

    if not runtime_ok:
        missing.append(render_missing_runtime())
    if not claude_path:
        missing.append("Claude Code chưa có trên máy. Cài Claude Code và đăng nhập tài khoản Pro.")
    if api_key_set:
        missing.append(
            "ANTHROPIC_API_KEY đang được set. Nếu muốn dùng quota Pro thì bỏ biến này. Giá trị không được in."
        )
    if not gmail.get("mailbox") or gmail.get("status") in {None, "unconfirmed"}:
        missing.append("Hộp Gmail việc chưa xác nhận. Chủ cần nêu đúng hộp. Không bịa địa chỉ.")
    gmail_mcp = any("gmail" in item.lower() for item in mcp.get("servers") or [])
    if gmail.get("mailbox") and not gmail_mcp:
        missing.append("Gmail MCP chưa thấy trong danh sách MCP local.")
    if not gmail.get("mailbox"):
        missing.append("Chưa nối Gmail MCP vì hộp việc còn mở.")
    if facebook.get("status") != "connected":
        missing.append(
            "Facebook chưa nối live. Trợ lý chưa đọc tin khách và chưa gửi trả lời thật."
        )
    if ads.get("status") in {None, "not_connected"}:
        missing.append("Ads Insights chưa nối. Hiện dùng CSV Ads Manager.")
    if state.config_error:
        missing.append(f"Cấu hình lỗi, lane auto dừng: {state.config_error}")
    for kind in FAQ:
        problem = render_faq(root, kind).problem
        if problem:
            missing.append(problem + " Tin loại này sẽ chờ chủ.")
    if not mcp.get("checked"):
        missing.append("Chưa kiểm được MCP: " + str(mcp.get("reason") or "không rõ"))

    leaks = _connector_secret_leak(root)
    missing.extend(leaks)

    folders = ["knowledge", "drafts", "queue", "logs", "reports/daily", "state", "connectors", "ads"]
    missing_folders = [name for name in folders if not (root / name).exists()]
    for name in missing_folders:
        missing.append(f"Thiếu thư mục {name}/")
    if missing_folders:
        missing.append("Chủ gõ `/setup` để tạo khung local. File theo chủ máy không đưa lên git.")

    return {
        "os": platform.platform(),
        "python": platform.python_version(),
        "python_ok": runtime_ok,
        "runtime_ok": runtime_ok,
        "runtime_install_command": None if runtime_ok else runtime_install_command(),
        "claude_cli": bool(claude_path),
        "claude_version": claude_version,
        "anthropic_api_key_set": api_key_set,
        "mode": state.mode,
        "kill_switch": "on" if state.kill_switch_on else "off",
        "mcp": mcp,
        "gmail": {
            "status": gmail.get("status"),
            "mailbox_confirmed": bool(gmail.get("mailbox")),
        },
        "facebook": {"status": facebook.get("status"), "ingest": facebook.get("ingest")},
        "ads": {"status": ads.get("status"), "ingest": ads.get("ingest")},
        "missing": missing,
        "secrets_printed": False,
    }


def render_doctor(report: dict) -> str:
    lines = [
        "# Doctor trợ lý agent",
        "",
        f"- Hệ điều hành: {report.get('os')}",
        f"- Bộ chạy nội bộ: {'sẵn' if report.get('runtime_ok') else 'thiếu'}",
        f"- Claude Code: {'có' if report.get('claude_cli') else 'thiếu'}",
    ]
    if report.get("claude_version"):
        lines.append(f"- Phiên bản Claude Code: {report.get('claude_version')}")
    lines.append(
        "- ANTHROPIC_API_KEY: "
        + ("đang set (không in giá trị)" if report.get("anthropic_api_key_set") else "không set")
    )
    lines.append(f"- Mode: {report.get('mode')}")
    lines.append(f"- Kill switch: {report.get('kill_switch')}")
    gmail = report.get("gmail") or {}
    lines.append(
        "- Gmail việc: "
        + ("đã có tên hộp" if gmail.get("mailbox_confirmed") else "chưa xác nhận hộp việc")
    )
    facebook = report.get("facebook") or {}
    ads = report.get("ads") or {}
    lines.append(f"- Facebook: {facebook.get('status')}")
    lines.append(f"- Ads: {ads.get('status')}")
    mcp = report.get("mcp") or {}
    if mcp.get("checked"):
        lines.append("- MCP local: đã kiểm, không in secret.")
        servers = mcp.get("servers") or []
        if servers:
            for item in servers:
                lines.append(f"  - {item}")
        else:
            lines.append("  - Chưa thấy MCP Gmail/Facebook/Meta trong danh sách đã lọc.")
    else:
        lines.append(f"- MCP local: chưa kiểm được ({mcp.get('reason')})")
    lines += ["", "## Còn thiếu"]
    missing = report.get("missing") or []
    if not missing:
        lines.append("- Không thấy mục thiếu trong lần kiểm này.")
    else:
        for item in missing:
            lines.append(f"- {item}")
    lines += ["", "Không in token, mật khẩu, hay nội dung `.env`.", ""]
    return "\n".join(lines)
