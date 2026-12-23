from __future__ import annotations

from pathlib import Path

from factory.clock import today_iso
from factory.paths import REPORTS
from factory.state import load_state
from factory.usage import latest_percents, load_usage, suggest_cap, tokens_today


def render_usage_notice(root: Path, day: str | None = None) -> str:
    day = day or today_iso()
    state = load_state(root)
    tokens, unread = tokens_today(root, day)
    percents = latest_percents(root)
    suggestion = suggest_cap(root)
    runs = [run for run in load_usage(root).get("runs", []) if run.get("date") == day]
    lines = [
        f"# Thông báo usage {day}",
        "",
        "- Factory báo usage cho chủ đều đặn để chủ chỉnh số linh hoạt.",
        "- Không bịa giá đô-la theo token. Quota Pro còn lại theo token không đọc được.",
    ]
    if tokens is None:
        lines.append("- Token hôm nay: usage not read")
    else:
        lines.append(f"- Token hôm nay đã đo: {tokens}")
    if unread:
        lines.append("- Có lần chạy usage not read.")
    if percents.get("five_hour_percent") is None:
        lines.append("- Cửa sổ 5 giờ: usage not read")
    else:
        lines.append(f"- Cửa sổ 5 giờ: {percents['five_hour_percent']}%")
    if percents.get("week_percent") is None:
        lines.append("- Cửa sổ tuần: usage not read")
    else:
        lines.append(f"- Cửa sổ tuần: {percents['week_percent']}%")
    if percents.get("session_limit_hit"):
        lines.append("- Đã chạm giới hạn phiên 5 giờ. Dừng phần việc cần model.")
    if state.limits.token_cap is None and state.limits.usage_percent_cap is None:
        lines.append("- Cap token/usage: chưa đặt. Mặc định không có cap.")
    else:
        if state.limits.token_cap is not None:
            lines.append(f"- Cap token chủ đã đặt: {state.limits.token_cap}")
        if state.limits.usage_percent_cap is not None:
            lines.append(f"- Cap usage chủ đã đặt: {state.limits.usage_percent_cap}%")
    if suggestion is None:
        lines.append("- Đề xuất cap: chưa đủ vài vòng chạy có số liệu thật.")
    else:
        lines.append(
            f"- Đề xuất cap token dựa trên các vòng đã đo: {suggestion}. Chủ đặt hoặc đổi cap sau."
        )
    lines.append(f"- Số lần chạy ghi nhận hôm nay: {len(runs)}")
    lines.append("")
    return "\n".join(lines)


def write_usage_notice(root: Path, day: str | None = None) -> Path:
    day = day or today_iso()
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{day}-usage.md"
    path.write_text(render_usage_notice(root, day), encoding="utf-8")
    return path
