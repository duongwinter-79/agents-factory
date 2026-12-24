from __future__ import annotations

from pathlib import Path

from factory.ads import load_snapshot
from factory.audit import count_auto_sends, events_on, read_events
from factory.clock import today_iso
from factory.connectors import load_connectors
from factory.daily_sample import pick_daily_sample, write_daily_sample
from factory.gmail import last_read_at
from factory.ledger import count_auto_slots
from factory.paths import DRAFTS, REPORTS
from factory.promote import demote_if_gate_error
from factory.queue import is_overdue, list_items
from factory.state import load_state
from factory.usage import latest_percents, load_usage, suggest_cap, tokens_today
from factory.usage_notice import write_usage_notice


def _kill_label(on: bool) -> str:
    return "bật" if on else "tắt"


def render_daily_report(root: Path, day: str | None = None) -> str:
    day = day or today_iso()
    state = load_state(root)
    items = list_items(root)
    events = events_on(root, day)
    all_events = read_events(root)
    connectors = load_connectors(root)
    auto_sent = [
        event
        for event in events
        if event.get("kind") == "send"
        and event.get("lane") == "auto"
        and event.get("result") == "sent_fake"
    ]
    owner_sent = [
        event
        for event in events
        if event.get("kind") == "send"
        and event.get("lane") == "owner"
        and event.get("result") == "sent_fake"
    ]
    refused = [event for event in events if event.get("kind") == "send_refused"]
    tokens, unread = tokens_today(root, day)
    percents = latest_percents(root)
    suggestion = suggest_cap(root)
    used = max(count_auto_sends(root, day), count_auto_slots(root, day))
    remaining = max(state.limits.auto_reply_daily_cap - used, 0)
    usage_runs = [run for run in load_usage(root).get("runs", []) if run.get("date") == day]
    unread_runs = [run for run in usage_runs if run.get("usage") == "usage not read"]

    waiting = [item for item in items if item.get("status") in {None, "waiting_owner", "check_failed"}]
    gate_errors = _gate_errors(all_events, state)

    lines = [
        f"# Báo cáo ngày {day}",
        "",
        "## Mode",
        f"- Mode: {state.mode}",
        f"- Kill switch: {_kill_label(state.kill_switch_on)}",
        *([f"- Cấu hình lỗi, lane auto dừng: {state.config_error}"] if state.config_error else []),
        "",
        "## Chờ chủ",
    ]
    if not waiting:
        lines.append("- Không có việc chờ.")
    else:
        for item in waiting:
            mark = " — quá hạn" if is_overdue(item) else ""
            lines.append(f"- {item.get('id')}: {item.get('kind', '')}{mark}")

    lines += [
        "",
        "## Auto hôm nay",
        f"- Số tin lane auto đã gửi: {len(auto_sent)}",
    ]
    if auto_sent:
        for event in auto_sent:
            lines.append(f"- id {event.get('id')}")
    else:
        lines.append("- Chưa có tin auto.")
    if tokens is None:
        lines.append("- Token / usage: usage not read")
    else:
        lines.append(f"- Token đã đo: {tokens}")

    lines += ["", "## Usage", "- Thông báo usage đều đặn cho chủ."]
    if percents.get("five_hour_percent") is None:
        lines.append("- Cửa sổ 5 giờ: usage not read")
    else:
        lines.append(f"- Cửa sổ 5 giờ: {percents['five_hour_percent']}%")
    if percents.get("week_percent") is None:
        lines.append("- Cửa sổ tuần: usage not read")
    else:
        lines.append(f"- Cửa sổ tuần: {percents['week_percent']}%")
    if state.limits.token_cap is None and state.limits.usage_percent_cap is None:
        lines.append("- Cap token/usage: chưa đặt (mặc định không có cap)")
    else:
        if state.limits.token_cap is not None:
            lines.append(f"- Cap token: {state.limits.token_cap}")
        if state.limits.usage_percent_cap is not None:
            lines.append(f"- Cap usage: {state.limits.usage_percent_cap}%")
    if suggestion is None:
        lines.append("- Đề xuất cap: chưa đủ vài vòng chạy có số liệu thật.")
    else:
        lines.append(f"- Đề xuất cap token dựa trên các vòng đã đo: {suggestion}")

    lines += [
        "",
        "## Hạn mức",
        f"- Reply auto còn lại: {remaining}/{state.limits.auto_reply_daily_cap}",
    ]
    if state.limits.token_cap is None and state.limits.usage_percent_cap is None:
        lines.append("- Cap token/usage: không hiện vì chủ chưa đặt.")
    else:
        lines.append("- Cap token/usage: xem khối Usage.")

    lines += ["", "## Đã gửi có duyệt"]
    if not owner_sent:
        lines.append("- Chưa có.")
    else:
        for event in owner_sent:
            lines.append(f"- id {event.get('id')}")

    gmail = connectors.get("gmail") or {}
    mailbox = gmail.get("mailbox")
    lines += ["", "## Hộp thư"]
    if not mailbox or gmail.get("status") in {None, "unconfirmed"}:
        lines.append("- Gmail: chưa xác nhận hộp việc")
    else:
        lines.append("- Gmail: đã xác nhận hộp việc")
    new_threads = [item for item in items if item.get("channel") in {"facebook_messenger", "facebook_comment", "gmail"}]
    if not new_threads:
        lines.append("- Chưa có thread mới trên queue.")
    else:
        for item in new_threads:
            lines.append(f"- {item.get('id')}: {item.get('status', 'chưa soạn')}")

    lines += ["", "## Ads"]
    snapshot = load_snapshot(root)
    if not snapshot or snapshot.get("status") != "ok":
        lines.append("- not read")
        lines.append("- Insights: chưa nối. Phân tích từ CSV khi có file mẫu.")
    else:
        lines.append(f"- Nguồn: {snapshot.get('source')}")
        lines.append(
            f"- Khoảng ngày: {snapshot.get('date_from') or 'not read'} → {snapshot.get('date_to') or 'not read'}"
        )
        lines.append(f"- Spend: {snapshot.get('spend')} {snapshot.get('currency')}")
        lines.append(f"- Impressions: {snapshot.get('impressions')}")
        lines.append(f"- Clicks: {snapshot.get('clicks')}")
        ctr = snapshot.get("ctr")
        lines.append("- CTR: không tính được" if ctr is None else f"- CTR: {ctr * 100:.2f}%")
        lines.append("- Không đổi ngân sách, bid, hay trạng thái chiến dịch.")

    lines += ["", "## Bài"]
    post_items = [
        item
        for item in items
        if item.get("kind") in {"facebook_post", "public_post", "post"}
        or item.get("channel") == "facebook_post"
    ]
    post_drafts = _list_post_drafts(root)
    post_sent = [
        event
        for event in events
        if event.get("kind") == "send"
        and event.get("source") == "facebook_post"
        and event.get("result") == "sent_fake"
    ]
    post_errors = [
        event
        for event in events
        if event.get("kind") == "send_refused" and event.get("source") == "facebook_post"
    ]
    if not post_items and not post_drafts and not post_sent and not post_errors:
        lines.append("- Facebook: chưa có nháp đăng.")
    else:
        for draft in post_drafts:
            lines.append(f"- Nháp {draft.get('id')}: {draft.get('kind')}")
        for item in post_items:
            lines.append(f"- Chờ {item.get('id')}: {item.get('status', 'waiting_owner')}")
        for event in post_sent:
            lines.append(f"- Đã đăng giả {event.get('id')}")
        for event in post_errors:
            lines.append(f"- Lỗi {event.get('id')}: {event.get('reason')}")

    lines += ["", "## Sức khỏe"]
    fb = connectors.get("facebook") or {}
    ads = connectors.get("ads") or {}
    lines.append(f"- Facebook: {fb.get('status', 'not_connected')}")
    lines.append(f"- Ads: {ads.get('status', 'not_connected')}")
    gmail_read = last_read_at(root)
    lines.append(f"- Gmail: đọc thư lần cuối {gmail_read}" if gmail_read else "- Gmail: chưa đọc thư nào")
    if percents.get("session_limit_hit"):
        lines.append("- Đã chạm giới hạn phiên 5 giờ.")
    if unread or unread_runs:
        lines.append("- Có lần chạy usage not read.")
    if refused:
        lines.append(f"- Số lần gửi bị từ chối hôm nay: {len(refused)}")

    lines += ["", "## Lỗi cổng"]
    if not gate_errors:
        lines.append("- Không thấy lần gửi thiếu cổng.")
    else:
        for error in gate_errors:
            lines.append(f"- {error}")

    lines += ["", "## Mẫu cần đọc"]
    sample = pick_daily_sample(root, day)
    if not sample:
        lines.append("- Chưa có tin auto-send để lấy mẫu.")
    else:
        for event in sample:
            lines.append(f"- id {event.get('id')}")
        lines.append(f"- Nội dung đầy đủ: `reports/daily/{day}-sample.json`. Có tin sai thì nói với Trợ lý để hạ development.")
        if len(sample) < 5:
            lines.append(f"- Có {len(sample)} tin auto-send; mẫu tối đa 5.")
    lines.append("")
    return "\n".join(lines)


def _list_post_drafts(root: Path) -> list[dict]:
    folder = root / DRAFTS
    if not folder.exists():
        return []
    drafts: list[dict] = []
    for path in sorted(folder.glob("*.json")):
        try:
            import json

            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and (
            data.get("kind") in {"facebook_post", "public_post", "post"}
            or data.get("channel") == "facebook_post"
        ):
            drafts.append(data)
    return drafts


def _gate_errors(events: list[dict], state) -> list[str]:
    errors: list[str] = []
    auto_count_by_day: dict[str, int] = {}
    for event in events:
        if event.get("kind") != "send" or event.get("result") != "sent_fake":
            continue
        gates = event.get("gates") or {}
        if not gates or not all(
            isinstance(gates.get(name), dict) and gates[name].get("passed")
            for name in ("A1", "A2", "A3", "A4", "A5", "A6", "A7")
        ):
            errors.append(f"Gửi thiếu check: {event.get('id')}")
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve":
            errors.append(f"Gửi thiếu approve: {event.get('id')}")
        day = str(event.get("date") or "")
        if event.get("lane") == "auto":
            auto_count_by_day[day] = auto_count_by_day.get(day, 0) + 1
            if auto_count_by_day[day] > state.limits.auto_reply_daily_cap:
                errors.append(f"Gửi auto khi đã hết hạn mức: {event.get('id')}")
    return errors


def write_daily_report(root: Path, day: str | None = None) -> Path:
    day = day or today_iso()
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    demote_if_gate_error(root)
    write_daily_sample(root, day)
    write_usage_notice(root, day)
    path = folder / f"{day}.md"
    path.write_text(render_daily_report(root, day), encoding="utf-8")
    return path
