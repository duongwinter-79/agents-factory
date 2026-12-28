from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from factory import gmail_mcp
from factory.app import Factory
from factory.approval_queue import approved_items
from factory.connectors import load_connectors
from factory.gmail import GmailError
from factory.labels import MODES, label
from factory.owner_terminal import OwnerTerminalRequired, ask_owner, confirm
from factory.paths import REPO_ROOT


def _use_utf8_output() -> None:
    # Piped output on Windows defaults to a legacy code page that cannot encode Vietnamese.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="backslashreplace")


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _hook_call() -> object:
    """The JSON Claude Code sends a hook, or None when it is unreadable."""
    try:
        return json.loads(sys.stdin.buffer.read())
    except ValueError:
        return None


def _gmail_connect(factory: Factory) -> int:
    mailbox = (load_connectors(factory.root).get("gmail") or {}).get("mailbox")
    if not mailbox:
        print("Bạn chưa khai báo hộp thư Gmail công việc. Hãy chạy .\\setup.cmd hoặc ./setup trước.")
        return 2
    try:
        client_id = ask_owner(
            f"Bạn sắp kết nối hộp thư {mailbox}, chỉ với quyền đọc.\nHãy dán Client ID vào đây (không phải Client secret): ",
            ".\\gmail-connect.cmd hoặc ./gmail-connect",
        )
        print(
            "Tiếp theo, Claude Code sẽ hỏi Client secret trong một ô được che ký tự, rồi mở trang đăng nhập của Google. "
            f"Hãy chọn đúng hộp thư {mailbox}."
        )
        return gmail_mcp.connect(factory.root, client_id)
    except (OwnerTerminalRequired, ValueError) as exc:
        print(str(exc))
        return 2


def main(argv: list[str] | None = None) -> int:
    _use_utf8_output()
    parser = argparse.ArgumentParser(description="Trợ lý AI chạy trên máy của bạn")
    parser.add_argument("--root", default=str(REPO_ROOT))
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Hiện chế độ và trạng thái kill switch")
    sub.add_parser("doctor", help="Kiểm tra máy, Claude Code và MCP; không hiện thông tin bí mật")
    init = sub.add_parser("init", help="Hỏi chủ và tạo các thư mục cần thiết trên máy; không đưa lên git")
    init.add_argument("--industry")
    init.add_argument("--audience")
    init.add_argument("--tone")
    init.add_argument("--gmail")
    init.add_argument("--facebook-page")
    init.add_argument("--non-interactive", action="store_true")
    init.add_argument("--actor", default="owner")
    setup = sub.add_parser("setup", help="Xem tình trạng cài đặt; thêm --init để tạo các thư mục cần thiết")
    setup.add_argument("--init", action="store_true")
    setup.add_argument("--industry")
    setup.add_argument("--audience")
    setup.add_argument("--tone")
    setup.add_argument("--gmail")
    setup.add_argument("--facebook-page")
    setup.add_argument("--non-interactive", action="store_true")
    setup.add_argument("--actor", default="owner")
    setup_gmail = sub.add_parser("setup-gmail", help="Ghi lại hộp thư Gmail công việc mà chủ đã cho biết")
    setup_gmail.add_argument("--mailbox", required=True)
    setup_gmail.add_argument("--actor", default="owner")
    setup_facebook = sub.add_parser("setup-facebook", help="Ghi lại tên Page Facebook mà chủ đã cho biết")
    setup_facebook.add_argument("--page", required=True)
    setup_facebook.add_argument(
        "--human-agent-approved", action=argparse.BooleanOptionalAction,
        help="Meta đã duyệt quyền Human Agent cho ứng dụng của chủ, nên chủ được trả lời đến hết 7 ngày",
    )
    setup_facebook.add_argument("--actor", default="owner")
    sub.add_parser("gmail-connect", help="Chủ kết nối Gmail với quyền đọc, trong terminal của mình")
    sub.add_parser("gmail-guard", help="Hook: chặn mọi công cụ Gmail, trừ tìm và đọc thư")
    sub.add_parser("gmail-capture", help="Hook: lưu nguyên văn chuỗi thư vừa đọc")
    gmail_draft = sub.add_parser("gmail-draft", help="Soạn nháp trả lời cho các chuỗi thư Gmail đã đọc")
    gmail_draft.add_argument("thread_id", nargs="?")
    sub.add_parser("queue", help="Hiện các bản nháp đang chờ chủ duyệt")
    sub.add_parser("usage", help="Hiện mức sử dụng trong 5 giờ và trong tuần, kèm đề xuất giới hạn")
    sub.add_parser("language", help="Xem giọng văn tiếng Việt đã học")
    language_set = sub.add_parser("language-set", help="Ghi ngành nghề, đối tượng khách hàng và giọng văn của chủ")
    language_set.add_argument("--industry")
    language_set.add_argument("--audience")
    language_set.add_argument("--tone")
    language_set.add_argument("--actor", default="owner")
    language_add = sub.add_parser("language-add", help="Thêm cách diễn đạt, từ cấm hoặc thuật ngữ của chủ")
    language_add.add_argument("--field", required=True, choices=["approved_phrasing", "forbidden_words", "industry_terms"])
    language_add.add_argument("--value", required=True)
    language_add.add_argument("--actor", default="owner")
    language_correct = sub.add_parser("language-correct", help="Ghi nhận chỉnh sửa của chủ trên một bản nháp")
    language_correct.add_argument("--before", required=True)
    language_correct.add_argument("--after", required=True)
    language_correct.add_argument("--draft-id")
    language_correct.add_argument("--actor", default="owner")
    kill = sub.add_parser("kill-switch", help="Xem, bật hoặc tắt kill switch; chỉ chủ mới tắt được")
    kill.add_argument("--on", action="store_true")
    kill.add_argument("--off", action="store_true")
    approve = sub.add_parser("approve", help="Chủ xem, duyệt và gửi (giả lập) từng bản nháp, trong terminal của mình")
    approve.add_argument("item_id", nargs="?")
    reject = sub.add_parser("reject", help="Ghi nhận chủ từ chối một bản nháp")
    reject.add_argument("item_id")
    revise = sub.add_parser("revise", help="Thay câu trả lời của một bản nháp bằng lời của chủ; vẫn phải duyệt lại")
    revise.add_argument("item_id")
    revise.add_argument("--body", required=True)
    sample = sub.add_parser("review-sample", help="Ghi nhận chủ đã đọc một tin mẫu; thêm --wrong nếu tin sai để quay về development")
    sample.add_argument("item_id")
    verdict = sample.add_mutually_exclusive_group(required=True)
    verdict.add_argument("--ok", action="store_true")
    verdict.add_argument("--wrong", action="store_true")
    sub.add_parser("usage-record", help="Đọc số liệu Claude Code gửi cho status line và ghi lại phần trăm đã dùng")
    report = sub.add_parser("report", help="Tạo báo cáo ngày bằng tiếng Việt")
    report.add_argument("--from-samples", action="store_true")
    report.add_argument("--date")

    check = sub.add_parser("check", help="Chạy các bước kiểm tra A1–A7")
    check.add_argument("draft")

    send = sub.add_parser("send", help="Gửi giả lập qua send gate")
    send.add_argument("draft")

    ads = sub.add_parser("ads", help="Phân tích quảng cáo từ một file CSV trên máy")
    ads.add_argument("--csv", default="samples/ads/meta-ads-manager.csv")
    ads_csv = sub.add_parser("ads-csv", help="Phân tích file CSV của Ads Manager trong thư mục ads/")
    ads_csv.add_argument("filename", nargs="?", default="")

    fb_read = sub.add_parser("facebook-read", help="Đọc nội dung Facebook được dán vào file")
    fb_read.add_argument("paste")

    fb_draft = sub.add_parser("facebook-draft", help="Soạn nháp từ nội dung được dán vào file")
    fb_draft.add_argument("paste", nargs="?", default="")
    fb_draft.add_argument("--samples", action="store_true")

    fb_reply = sub.add_parser("facebook-reply", help="Trả lời Facebook giả lập, cần duyệt ở development")
    fb_reply.add_argument("draft")

    fb_post = sub.add_parser("facebook-post", help="Đăng bài Facebook giả lập, cần duyệt")
    fb_post.add_argument("draft")

    sub.add_parser("promote-check", help="Kiểm tra điều kiện để chuyển sang production")
    sub.add_parser("promote", help="Chủ chuyển sang production khi đủ điều kiện, trong terminal của mình")

    args = parser.parse_args(argv)
    factory = Factory(Path(args.root))

    if args.cmd == "doctor":
        print(factory.doctor_report())
        return 0

    if args.cmd in {"init", "setup"} and (args.cmd == "init" or args.init):
        try:
            result = factory.init_local(
                actor=args.actor,
                interactive=False if args.non_interactive else None,
                industry=args.industry,
                audience=args.audience,
                tone=args.tone,
                gmail=args.gmail,
                facebook_page=args.facebook_page,
            )
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(factory.init_report(result))
        return 0

    if args.cmd == "setup":
        print(factory.setup_report())
        return 0

    if args.cmd == "setup-gmail":
        try:
            result = factory.setup_gmail(args.mailbox, actor=args.actor)
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps({"status": result["status"], "mailbox": result["mailbox"]}, ensure_ascii=False))
        return 0

    if args.cmd == "gmail-connect":
        return _gmail_connect(factory)

    if args.cmd == "gmail-guard":
        blocked = gmail_mcp.why_blocked(_hook_call())
        if blocked:
            print(blocked, file=sys.stderr)
            return 2
        return 0

    if args.cmd == "gmail-capture":
        try:
            record = factory.gmail_capture(_hook_call())
            note = f"Đã lưu nguyên văn chuỗi thư {record['thread_id']}. Để soạn nháp, chạy: gmail-draft {record['thread_id']}"
        except GmailError as exc:
            note = f"Chưa lưu được chuỗi thư này, nên đừng soạn câu trả lời. Lý do: {exc}"
        output = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}
        print(json.dumps(output, ensure_ascii=False))
        return 0

    if args.cmd == "gmail-draft":
        try:
            result = factory.gmail_draft(args.thread_id)
        except GmailError as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "setup-facebook":
        try:
            result = factory.setup_facebook(args.page, actor=args.actor, human_agent_approved=args.human_agent_approved)
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps({"status": result["status"], "page": result["page"]}, ensure_ascii=False))
        return 0

    if args.cmd == "queue":
        print(factory.queue_report())
        return 0

    if args.cmd == "usage":
        print(factory.usage_report())
        return 0

    if args.cmd == "language":
        print(factory.language_report())
        return 0

    if args.cmd == "language-set":
        try:
            result = factory.language_set(
                actor=args.actor,
                industry=args.industry,
                audience=args.audience,
                tone=args.tone,
            )
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "language-add":
        try:
            result = factory.language_add(args.field, args.value, actor=args.actor)
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "language-correct":
        try:
            result = factory.language_correct(
                before=args.before,
                after=args.after,
                actor=args.actor,
                draft_id=args.draft_id,
            )
        except (PermissionError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "kill-switch":
        if args.on and args.off:
            print("Hãy chọn --on hoặc --off, không dùng cả hai cùng lúc.")
            return 2
        if args.on or args.off:
            try:
                if args.off and not confirm(
                    "Khi tắt kill switch, các bản bạn đã duyệt sẽ gửi được bằng lệnh approve. "
                    "Nếu đang ở production, Trợ lý còn tự trả lời các câu hỏi thường gặp.",
                    ".\\kill-switch.cmd --off hoặc ./kill-switch --off",
                ):
                    print("Kill switch vẫn giữ nguyên, không có gì thay đổi.")
                    return 2
            except OwnerTerminalRequired as exc:
                print(str(exc))
                return 2
            factory.owner_set_kill_switch(args.on)
        state = factory.state()
        print("# Kill switch")
        print(f"- Trạng thái: {'bật' if state.kill_switch_on else 'tắt'}")
        print(f"- Chế độ: {label(MODES, state.mode)}")
        if state.kill_switch_on:
            print("- Mọi thao tác gửi, đăng bài, chuyển tiếp, xóa và thay đổi quảng cáo đều đang bị chặn.")
            print("- Chỉ chủ máy mới tắt được, bằng cách chạy `.\\kill-switch.cmd --off` hoặc `./kill-switch --off` trong terminal.")
        else:
            print("- Trợ lý có thể gửi. Để dừng gửi, chạy `.\\kill-switch.cmd --on` hoặc `./kill-switch --on`.")
            approved = len(approved_items(factory.root))
            if approved:
                print(f"- Có {approved} bản đã duyệt nhưng chưa gửi. Để gửi, chạy `.\\approve.cmd` hoặc `./approve` trong terminal.")
        return 0

    if args.cmd in {"approve", "reject", "revise"}:
        try:
            if args.cmd == "approve":
                return factory.approve_in_terminal(args.item_id)
            if args.cmd == "revise":
                result = factory.revise(args.item_id, args.body)
            else:
                result = factory.reject(args.item_id)
        except (PermissionError, FileNotFoundError, ValueError) as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "review-sample":
        result = factory.review_sample(args.item_id, wrong=args.wrong)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "usage-record":
        try:
            found = factory.record_windows(json.loads(sys.stdin.buffer.read()))
        except ValueError:
            found = {}
        five = found.get("five_hour_percent")
        print("usage not read" if five is None else f"Đã dùng {five:g}% hạn mức 5 giờ")
        return 0

    if args.cmd == "status":
        state = factory.state()
        print(f"mode={state.mode}")
        print(f"kill_switch={'on' if state.kill_switch_on else 'off'}")
        print(f"token_cap={state.limits.token_cap}")
        print(f"auto_reply_daily_cap={state.limits.auto_reply_daily_cap}")
        if state.config_error:
            print(f"config_error={state.config_error}")
        return 0

    if args.cmd == "report":
        try:
            path = (
                factory.report_from_samples(args.date)
                if args.from_samples
                else factory.report(args.date)
            )
        except ValueError as exc:
            print(str(exc))
            return 2
        print(path)
        return 0

    if args.cmd == "check":
        draft = _load_json(args.draft)
        print(json.dumps(factory.check(draft), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "send":
        draft = _load_json(args.draft)
        result = factory.send(draft)
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        return 0 if result.allowed else 2

    if args.cmd == "ads-csv":
        code, text = factory.owner_ads(args.filename or None)
        print(text)
        return code

    if args.cmd == "ads":
        csv_path = Path(args.csv)
        if not csv_path.is_absolute():
            csv_path = Path(args.root) / csv_path
        snapshot = factory.analyze_ads(csv_path)
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
        return 0 if snapshot.get("status") == "ok" else 2

    if args.cmd == "facebook-read":
        paste = Path(args.paste)
        if not paste.is_absolute():
            paste = Path(args.root) / paste
        print(json.dumps(factory.facebook_read(paste), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "facebook-draft":
        if args.samples:
            drafts = factory.facebook_draft_samples()
            print(json.dumps([{"id": item["id"], "kind": item["kind"]} for item in drafts], ensure_ascii=False, indent=2))
            return 0
        paste = Path(args.paste)
        if not paste.is_absolute():
            paste = Path(args.root) / paste
        draft = factory.facebook_draft(paste)
        print(json.dumps(draft, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "facebook-reply":
        draft = _load_json(args.draft)
        result = factory.facebook_reply(draft)
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        return 0 if result.allowed else 2

    if args.cmd == "facebook-post":
        draft = _load_json(args.draft)
        result = factory.facebook_post(draft)
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        return 0 if result.allowed else 2

    if args.cmd == "promote-check":
        print(factory.promotion_report())
        return 0 if factory.promotion_check().get("ready") else 2

    if args.cmd == "promote":
        try:
            if not confirm(
                "Ở chế độ production, Trợ lý được tự gửi câu trả lời cho các câu hỏi thường gặp.",
                "lệnh promote",
            ):
                print("Chế độ vẫn giữ nguyên, không có gì thay đổi.")
                return 2
            result = factory.promote()
        except PermissionError as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    return 1
