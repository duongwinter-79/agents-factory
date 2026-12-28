from __future__ import annotations

from pathlib import Path

from factory.clock import report_day, today_iso
from factory.paths import REPORTS
from factory.state import load_state
from factory.usage import TOKENS_NOT_MEASURED, latest_percents, load_usage, measured_rounds, suggest_cap, tokens_today


def render_usage_notice(root: Path, day: str | None = None) -> str:
    day = day or today_iso()
    state = load_state(root)
    tokens, unread = tokens_today(root, day)
    percents = latest_percents(root)
    suggestion = suggest_cap(root)
    runs = [run for run in load_usage(root).get("runs", []) if run.get("date") == day]
    lines = [
        f"# Mức sử dụng Claude Code ngày {day}",
        "",
    ]
    if tokens is None:
        lines.append("- Số token hôm nay: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Số token hôm nay: {tokens}")
    if unread:
        lines.append("- Có lần chạy không ghi được mức sử dụng (usage not read).")
    if percents.get("five_hour_percent") is None:
        lines.append("- Trong 5 giờ: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Trong 5 giờ: đã dùng {percents['five_hour_percent']}% hạn mức")
    if percents.get("week_percent") is None:
        lines.append("- Trong tuần: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Trong tuần: đã dùng {percents['week_percent']}% hạn mức")
    if percents.get("session_limit_hit"):
        lines.append("- Đã chạm giới hạn 5 giờ của Claude Code. Những việc cần đến mô hình AI phải tạm dừng.")
    if state.limits.token_cap is None and state.limits.usage_percent_cap is None:
        lines.append("- Giới hạn token/usage: chưa đặt (mặc định không giới hạn)")
    else:
        if state.limits.token_cap is not None:
            lines.append(f"- Giới hạn token bạn đã đặt: {state.limits.token_cap}")
            if not measured_rounds(root):
                lines.append(f"- {TOKENS_NOT_MEASURED}.")
        if state.limits.usage_percent_cap is not None:
            lines.append(f"- Giới hạn mức sử dụng bạn đã đặt: {state.limits.usage_percent_cap}%")
    if suggestion is None:
        lines.append("- Giới hạn đề xuất: chưa có, vì chưa đủ số liệu thật từ các lần chạy.")
    else:
        lines.append(
            f"- Giới hạn token đề xuất, dựa trên các lần chạy đã đo: {suggestion}. Bạn quyết định có đặt hay không."
        )
    lines.append(f"- Số lần chạy được ghi nhận hôm nay: {len(runs)}")
    lines += [
        "",
        "Hiện chưa có phần nào tự ghi số token sau mỗi lần chạy, nên mục token và giới hạn đề xuất thường để trống. "
        "Trợ lý chỉ đọc được phần trăm hạn mức, khi bạn đã bật `statusLine` theo `docs/safety-model.md`.",
        "Trợ lý không đọc được số token còn lại của gói Pro và không quy đổi mức sử dụng ra tiền.",
    ]
    lines.append("")
    return "\n".join(lines)


def write_usage_notice(root: Path, day: str | None = None) -> Path:
    day = report_day(day)
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{day}-usage.md"
    path.write_text(render_usage_notice(root, day), encoding="utf-8")
    return path
