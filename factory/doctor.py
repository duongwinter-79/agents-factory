from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

from factory.facts import FAQ, render_faq
from factory.connectors import load_connectors
from factory.install import render_missing_runtime, runtime_available, runtime_install_command, setup_command
from factory.gmail_mcp import server_problem
from factory.language import style_problem
from factory.labels import CONNECTIONS, MODES, label
from factory.state import limits_note, load_state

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
        return "[đã ẩn một dòng có thể chứa thông tin bí mật]"
    return line.rstrip()


def _mcp_status() -> dict:
    claude = _which("claude")
    if not claude:
        return {
            "checked": False,
            "reason": "không tìm thấy lệnh claude trên máy",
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
            "reason": "không chạy được lệnh claude mcp list",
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
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        for key in data:
            if any(marker in str(key).lower() for marker in SECRET_MARKERS):
                leaks.append(f"File connectors/{path.name} có mục {key}. Hãy xóa mục này, vì không được lưu token trong thư mục của Trợ lý.")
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
        missing.append("Máy chưa có Claude Code. Hãy cài đặt rồi đăng nhập bằng tài khoản Pro.")
    if api_key_set:
        missing.append(
            "Biến ANTHROPIC_API_KEY đang được đặt. Nếu muốn dùng hạn mức của gói Pro, hãy bỏ biến này."
        )
    if not gmail.get("mailbox") or gmail.get("status") in {None, "unconfirmed"}:
        missing.append(f"Chưa xác nhận hộp thư Gmail công việc. Hãy chạy `{setup_command()}` và nhập đúng địa chỉ.")
    elif mcp.get("checked"):
        problem = server_problem(mcp.get("servers") or [])
        if problem:
            missing.append(problem)
    if facebook.get("status") != "connected":
        missing.append(
            "Facebook chưa kết nối, nên Trợ lý chưa đọc được tin nhắn của khách và chưa gửi được câu trả lời thật."
        )
    if ads.get("status") in {None, "not_connected"}:
        missing.append("Ads Insights chưa kết nối. Hiện tại, Trợ lý phân tích quảng cáo từ file CSV của Ads Manager.")
    if state.config_error:
        missing.append(f"File cấu hình bị lỗi, nên Trợ lý đã ngừng trả lời tự động. Chi tiết: {state.config_error}")
    limits = limits_note(state.limits)
    if limits:
        missing.append(limits)
    damaged_style = style_problem(root)
    if damaged_style:
        missing.append(damaged_style)
    for kind in FAQ:
        problem = render_faq(root, kind).problem
        if problem:
            missing.append(problem + " Những tin thuộc loại này sẽ phải chờ bạn duyệt.")
    if not mcp.get("checked"):
        missing.append("Chưa kiểm tra được các kết nối MCP: " + str(mcp.get("reason") or "không rõ lý do") + ".")

    leaks = _connector_secret_leak(root)
    missing.extend(leaks)

    folders = ["knowledge", "drafts", "queue", "logs", "reports/daily", "state", "connectors", "ads"]
    missing_folders = [name for name in folders if not (root / name).exists()]
    for name in missing_folders:
        missing.append(f"Thiếu thư mục {name}/.")
    if missing_folders:
        missing.append("Để tạo các thư mục còn thiếu, hãy gõ `/setup`. Dữ liệu của bạn chỉ nằm trên máy, không đưa lên git.")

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
        "# Kết quả kiểm tra máy",
        "",
        f"- Hệ điều hành: {report.get('os')}",
        f"- Python: {'đã có' if report.get('runtime_ok') else 'chưa có'}",
        f"- Claude Code: {'đã có' if report.get('claude_cli') else 'chưa có'}",
    ]
    if report.get("claude_version"):
        lines.append(f"- Phiên bản Claude Code: {report.get('claude_version')}")
    lines.append(
        "- ANTHROPIC_API_KEY: "
        + ("đang được đặt (giá trị không hiển thị)" if report.get("anthropic_api_key_set") else "không đặt")
    )
    lines.append(f"- Chế độ: {label(MODES, report.get('mode'))}")
    lines.append(f"- Kill switch: {'đang tắt' if report.get('kill_switch') == 'off' else 'đang bật'}")
    gmail = report.get("gmail") or {}
    lines.append(
        "- Hộp thư Gmail công việc: "
        + ("đã khai báo" if gmail.get("mailbox_confirmed") else "chưa xác nhận")
    )
    facebook = report.get("facebook") or {}
    ads = report.get("ads") or {}
    lines.append(f"- Facebook: {label(CONNECTIONS, facebook.get('status'))}")
    lines.append(f"- Quảng cáo: {label(CONNECTIONS, ads.get('status'))}")
    mcp = report.get("mcp") or {}
    if mcp.get("checked"):
        lines.append("- Các kết nối MCP liên quan:")
        servers = mcp.get("servers") or []
        if servers:
            for item in servers:
                lines.append(f"  - {item}")
        else:
            lines.append("  - Chưa có kết nối nào với Gmail, Facebook hay Meta.")
    else:
        lines.append(f"- Các kết nối MCP: chưa kiểm tra được ({mcp.get('reason')})")
    lines += ["", "## Còn thiếu"]
    missing = report.get("missing") or []
    if not missing:
        lines.append("- Không thiếu gì.")
    else:
        for item in missing:
            lines.append(f"- {item}")
    lines += ["", "Kết quả này không hiển thị token, mật khẩu hay nội dung file `.env`.", ""]
    return "\n".join(lines)
