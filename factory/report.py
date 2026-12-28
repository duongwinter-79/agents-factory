from __future__ import annotations

from pathlib import Path

from factory.ads import load_snapshot
from factory.audit import count_auto_sends, damaged_lines, events_on, read_events
from factory.clock import report_day, today_iso
from factory.connectors import load_connectors
from factory.daily_sample import pick_daily_sample, write_daily_sample
from factory.gmail import last_read_at
from factory.labels import CONNECTIONS, ITEM_STATUS, KINDS, MODES, label
from factory.ledger import claimed_drafts, count_auto_slots
from factory.paths import DRAFTS, REPORTS
from factory.promote import demote_if_gate_error
from factory.queue import damaged_note, is_overdue, list_items
from factory.state import limits_note, load_state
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
    gate_errors = _gate_errors(all_events, state) + _interrupted_sends(root, all_events, items)
    unreadable = damaged_lines(root)
    if unreadable:
        gate_errors.append(f"Có {unreadable} dòng trong nhật ký logs/audit.jsonl không đọc được, nên báo cáo này có thể thiếu.")

    lines = [
        f"# Báo cáo ngày {day}",
        "",
        "## Chế độ",
        f"- Chế độ: {label(MODES, state.mode)}",
        f"- Kill switch: {_kill_label(state.kill_switch_on)}",
        *([f"- File cấu hình bị lỗi, đã ngừng trả lời tự động: {state.config_error}"] if state.config_error else []),
        "",
        "## Đang chờ bạn",
    ]
    if not waiting:
        lines.append("- Không có việc nào đang chờ.")
    else:
        for item in waiting:
            mark = " (đã chờ quá 4 giờ)" if is_overdue(item) else ""
            lines.append(f"- {item.get('id')}: {label(KINDS, item.get('kind'))}{mark}")

    damaged = damaged_note(root)
    if damaged:
        lines.append(f"- {damaged}")

    lines += [
        "",
        "## Trả lời tự động hôm nay",
        f"- Số câu trả lời tự động đã gửi: {len(auto_sent)}",
    ]
    if auto_sent:
        for event in auto_sent:
            lines.append(f"- Mã {event.get('id')}")
    else:
        lines.append("- Chưa có câu trả lời tự động nào.")
    if tokens is None:
        lines.append("- Số token đã dùng: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Số token đã dùng: {tokens}")

    lines += ["", "## Mức sử dụng Claude Code"]
    if percents.get("five_hour_percent") is None:
        lines.append("- Trong 5 giờ: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Trong 5 giờ: đã dùng {percents['five_hour_percent']}% hạn mức")
    if percents.get("week_percent") is None:
        lines.append("- Trong tuần: chưa có số liệu (usage not read)")
    else:
        lines.append(f"- Trong tuần: đã dùng {percents['week_percent']}% hạn mức")
    if state.limits.token_cap is None and state.limits.usage_percent_cap is None:
        lines.append("- Giới hạn token/usage: chưa đặt (mặc định không giới hạn)")
    else:
        if state.limits.token_cap is not None:
            lines.append(f"- Giới hạn token bạn đã đặt: {state.limits.token_cap}")
        if state.limits.usage_percent_cap is not None:
            lines.append(f"- Giới hạn mức sử dụng bạn đã đặt: {state.limits.usage_percent_cap}%")
    if suggestion is None:
        lines.append("- Giới hạn đề xuất: chưa có, vì chưa đủ số liệu thật từ các lần chạy.")
    else:
        lines.append(f"- Giới hạn token đề xuất, dựa trên các lần chạy đã đo: {suggestion}")

    lines += [
        "",
        "## Hạn mức trong ngày",
        f"- Số câu trả lời tự động còn lại: {remaining}/{state.limits.auto_reply_daily_cap}",
        *([f"- {note}"] if (note := limits_note(state.limits)) else []),
    ]

    lines += ["", "## Đã gửi sau khi bạn duyệt"]
    if not owner_sent:
        lines.append("- Chưa có bản nào.")
    else:
        for event in owner_sent:
            lines.append(f"- Mã {event.get('id')}")

    gmail = connectors.get("gmail") or {}
    mailbox = gmail.get("mailbox")
    lines += ["", "## Hộp thư"]
    if not mailbox or gmail.get("status") in {None, "unconfirmed"}:
        lines.append("- Gmail: chưa xác nhận hộp thư công việc")
    else:
        lines.append("- Gmail: đã xác nhận hộp thư công việc")
    new_threads = [item for item in items if item.get("channel") in {"facebook_messenger", "facebook_comment", "gmail"}]
    if not new_threads:
        lines.append("- Chưa có tin nhắn hay thư nào trong hàng chờ.")
    else:
        for item in new_threads:
            lines.append(f"- {item.get('id')}: {label(ITEM_STATUS, item.get('status')) or 'chưa soạn'}")

    lines += ["", "## Quảng cáo"]
    snapshot = load_snapshot(root)
    if not snapshot or snapshot.get("status") != "ok":
        lines.append("- Chưa có số liệu (not read).")
        lines.append("- Để phân tích, hãy lưu file CSV của Ads Manager vào `ads/` rồi gõ `/ads-csv`.")
    else:
        lines.append(f"- File: {snapshot.get('source')}")
        lines.append(
            f"- Thời gian: từ {snapshot.get('date_from') or 'không rõ'} đến {snapshot.get('date_to') or 'không rõ'}"
        )
        lines.append(f"- Chi tiêu (spend): {snapshot.get('spend')} {snapshot.get('currency')}")
        lines.append(f"- Lượt hiển thị (impressions): {snapshot.get('impressions')}")
        lines.append(f"- Lượt nhấp (clicks): {snapshot.get('clicks')}")
        ctr = snapshot.get("ctr")
        lines.append("- Tỷ lệ nhấp (CTR): không tính được" if ctr is None else f"- Tỷ lệ nhấp (CTR): {ctr * 100:.2f}%")
        lines.append("- Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch.")

    lines += ["", "## Bài đăng"]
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
        lines.append("- Facebook: chưa có bài nào.")
    else:
        for draft in post_drafts:
            lines.append(f"- Bản nháp {draft.get('id')}: {label(KINDS, draft.get('kind'))}")
        for item in post_items:
            lines.append(f"- Trong hàng chờ {item.get('id')}: {label(ITEM_STATUS, item.get('status', 'waiting_owner'))}")
        for event in post_sent:
            lines.append(f"- Đã đăng giả lập {event.get('id')}")
        for event in post_errors:
            lines.append(f"- Không đăng được {event.get('id')}: {event.get('reason')}")

    lines += ["", "## Tình trạng hệ thống"]
    fb = connectors.get("facebook") or {}
    ads = connectors.get("ads") or {}
    lines.append(f"- Facebook: {label(CONNECTIONS, fb.get('status', 'not_connected'))}")
    lines.append(f"- Quảng cáo: {label(CONNECTIONS, ads.get('status', 'not_connected'))}")
    gmail_read = last_read_at(root)
    lines.append(f"- Gmail: đọc thư lần cuối lúc {gmail_read}" if gmail_read else "- Gmail: chưa đọc thư nào")
    if percents.get("session_limit_hit"):
        lines.append("- Đã chạm giới hạn 5 giờ của Claude Code.")
    if unread or unread_runs:
        lines.append("- Có lần chạy không ghi được mức sử dụng (usage not read).")
    if refused:
        lines.append(f"- Số lần gửi bị từ chối hôm nay: {len(refused)}")

    lines += ["", "## Lỗi khi kiểm soát việc gửi"]
    if not gate_errors:
        lines.append("- Không có lỗi. Mọi lần gửi đều qua đủ các bước kiểm tra.")
    else:
        for error in gate_errors:
            lines.append(f"- {error}")

    lines += ["", "## Tin mẫu bạn cần đọc lại"]
    sample = pick_daily_sample(root, day)
    if not sample:
        lines.append("- Hôm nay chưa có câu trả lời tự động nào để lấy mẫu.")
    else:
        for event in sample:
            lines.append(f"- Mã {event.get('id')}")
        lines.append(f"- Nội dung đầy đủ nằm trong `reports/daily/{day}-sample.json`. "
            "Nếu thấy tin nào sai, hãy báo cho Trợ lý để quay về development.")
        if len(sample) < 5:
            lines.append(f"- Hôm nay chỉ có {len(sample)} tin mẫu. Mỗi ngày lấy tối đa 5 tin.")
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
            errors.append(f"Gửi khi chưa qua đủ các bước kiểm tra: {event.get('id')}")
        if event.get("lane") == "owner" and event.get("owner_decision") != "approve":
            errors.append(f"Gửi khi bạn chưa duyệt: {event.get('id')}")
        day = str(event.get("date") or "")
        if event.get("lane") == "auto":
            auto_count_by_day[day] = auto_count_by_day.get(day, 0) + 1
            if auto_count_by_day[day] > state.limits.auto_reply_daily_cap:
                errors.append(f"Gửi tự động khi đã hết hạn mức trong ngày: {event.get('id')}")
    return errors


def _interrupted_sends(root: Path, events: list[dict], items: list[dict]) -> list[str]:
    """Started but never logged: nobody knows whether the customer got it. A no from the owner settles it."""
    finished = {event.get("draft_hash") for event in events if event.get("kind") == "send"}
    settled = {str(item.get("id")) for item in items if item.get("status") == "rejected"}
    return [
        f"Lần gửi bị gián đoạn, chưa rõ khách đã nhận được chưa: {item_id}. Hãy mở cuộc trò chuyện để kiểm tra."
        for draft_digest, item_id in claimed_drafts(root).items()
        if draft_digest not in finished and item_id not in settled
    ]


def write_daily_report(root: Path, day: str | None = None) -> Path:
    day = report_day(day)
    folder = root / REPORTS
    folder.mkdir(parents=True, exist_ok=True)
    demote_if_gate_error(root)
    write_daily_sample(root, day)
    write_usage_notice(root, day)
    path = folder / f"{day}.md"
    path.write_text(render_daily_report(root, day), encoding="utf-8")
    return path
