from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from factory import gmail_mcp
from factory.app import Factory
from factory.connectors import load_connectors
from factory.gmail import GmailError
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
        print("Chủ chưa nêu hộp Gmail việc. Chạy setup.cmd hoặc ./setup trước.")
        return 2
    try:
        client_id = ask_owner(
            f"Nối hộp {mailbox}, chỉ quyền đọc. Dán Client ID (không phải Client secret): ",
            "gmail-connect.cmd hoặc ./gmail-connect",
        )
        print(f"Tiếp theo Claude Code hỏi Client secret vào ô bị che, rồi mở trang Google. Chọn đúng hộp {mailbox}.")
        return gmail_mcp.connect(factory.root, client_id)
    except (OwnerTerminalRequired, ValueError) as exc:
        print(str(exc))
        return 2


def main(argv: list[str] | None = None) -> int:
    _use_utf8_output()
    parser = argparse.ArgumentParser(description="Trợ lý agent local")
    parser.add_argument("--root", default=str(REPO_ROOT))
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="In mode và kill switch")
    sub.add_parser("doctor", help="Kiểm tra máy, Claude Code, MCP; không in secret")
    init = sub.add_parser("init", help="Hỏi chủ và tạo khung local, không đẩy git")
    init.add_argument("--industry")
    init.add_argument("--audience")
    init.add_argument("--tone")
    init.add_argument("--gmail")
    init.add_argument("--facebook-page")
    init.add_argument("--non-interactive", action="store_true")
    init.add_argument("--actor", default="owner")
    setup = sub.add_parser("setup", help="Xem trạng thái setup, hoặc --init để tạo khung local")
    setup.add_argument("--init", action="store_true")
    setup.add_argument("--industry")
    setup.add_argument("--audience")
    setup.add_argument("--tone")
    setup.add_argument("--gmail")
    setup.add_argument("--facebook-page")
    setup.add_argument("--non-interactive", action="store_true")
    setup.add_argument("--actor", default="owner")
    setup_gmail = sub.add_parser("setup-gmail", help="Ghi hộp Gmail việc chủ đã nêu")
    setup_gmail.add_argument("--mailbox", required=True)
    setup_gmail.add_argument("--actor", default="owner")
    setup_facebook = sub.add_parser("setup-facebook", help="Ghi tên Page Facebook chủ đã nêu")
    setup_facebook.add_argument("--page", required=True)
    setup_facebook.add_argument("--actor", default="owner")
    sub.add_parser("gmail-connect", help="Chủ nối Gmail MCP chỉ đọc, chỉ trong terminal của chủ")
    sub.add_parser("gmail-guard", help="Hook: chặn mọi tool Gmail ngoài tìm và đọc thư")
    sub.add_parser("gmail-capture", help="Hook: lưu nguyên văn thread vừa đọc")
    gmail_draft = sub.add_parser("gmail-draft", help="Soạn nháp từ các thread Gmail đã đọc")
    gmail_draft.add_argument("thread_id", nargs="?")
    sub.add_parser("queue", help="Hiện việc đang chờ chủ")
    sub.add_parser("usage", help="Thông báo usage 5 giờ / tuần và đề xuất cap")
    sub.add_parser("language", help="Xem giọng tiếng Việt đã học")
    language_set = sub.add_parser("language-set", help="Chủ ghi ngành, đối tượng, giọng")
    language_set.add_argument("--industry")
    language_set.add_argument("--audience")
    language_set.add_argument("--tone")
    language_set.add_argument("--actor", default="owner")
    language_add = sub.add_parser("language-add", help="Chủ thêm cách nói, từ cấm, hoặc thuật ngữ")
    language_add.add_argument("--field", required=True, choices=["approved_phrasing", "forbidden_words", "industry_terms"])
    language_add.add_argument("--value", required=True)
    language_add.add_argument("--actor", default="owner")
    language_correct = sub.add_parser("language-correct", help="Ghi nhận chủ sửa nháp")
    language_correct.add_argument("--before", required=True)
    language_correct.add_argument("--after", required=True)
    language_correct.add_argument("--draft-id")
    language_correct.add_argument("--actor", default="owner")
    kill = sub.add_parser("kill-switch", help="Xem kill switch; chủ bật hoặc tắt")
    kill.add_argument("--on", action="store_true")
    kill.add_argument("--off", action="store_true")
    approve = sub.add_parser("approve", help="Chủ xem và duyệt từng nháp, chỉ trong terminal của chủ")
    approve.add_argument("item_id", nargs="?")
    reject = sub.add_parser("reject", help="Ghi no cho một việc")
    reject.add_argument("item_id")
    sample = sub.add_parser("review-sample", help="Ghi chủ đã đọc một tin mẫu; --wrong thì hạ development")
    sample.add_argument("item_id")
    verdict = sample.add_mutually_exclusive_group(required=True)
    verdict.add_argument("--ok", action="store_true")
    verdict.add_argument("--wrong", action="store_true")
    sub.add_parser("usage-record", help="Đọc JSON status line của Claude Code từ stdin, ghi phần trăm usage")
    report = sub.add_parser("report", help="Ghi báo cáo ngày tiếng Việt")
    report.add_argument("--from-samples", action="store_true")
    report.add_argument("--date")

    check = sub.add_parser("check", help="Chạy cổng A1–A7")
    check.add_argument("draft")

    send = sub.add_parser("send", help="Gửi giả qua send gate")
    send.add_argument("draft")

    ads = sub.add_parser("ads", help="Phân tích ads từ CSV local")
    ads.add_argument("--csv", default="samples/ads/meta-ads-manager.csv")
    ads_csv = sub.add_parser("ads-csv", help="Chủ phân tích CSV Ads Manager trong ads/")
    ads_csv.add_argument("filename", nargs="?", default="")

    fb_read = sub.add_parser("facebook-read", help="Đọc thread Facebook dán tay")
    fb_read.add_argument("paste")

    fb_draft = sub.add_parser("facebook-draft", help="Soạn nháp từ thread dán tay")
    fb_draft.add_argument("paste", nargs="?", default="")
    fb_draft.add_argument("--samples", action="store_true")

    fb_reply = sub.add_parser("facebook-reply", help="Reply Facebook giả, cần duyệt ở development")
    fb_reply.add_argument("draft")

    fb_post = sub.add_parser("facebook-post", help="Đăng bài Facebook giả, cần duyệt")
    fb_post.add_argument("draft")

    sub.add_parser("promote-check", help="Kiểm tra điều kiện promote")
    sub.add_parser("promote", help="Chủ promote production nếu đủ điều kiện, chỉ trong terminal của chủ")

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
            note = f"Đã lưu nguyên văn thread {record['thread_id']}. Soạn nháp: gmail-draft {record['thread_id']}"
        except GmailError as exc:
            note = f"Chưa lưu thread này, đừng soạn trả lời: {exc}"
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
            result = factory.setup_facebook(args.page, actor=args.actor)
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
            print("Chọn --on hoặc --off, không chọn cả hai.")
            return 2
        if args.on or args.off:
            try:
                if args.off and not confirm(
                    "Tắt kill switch thì Trợ lý gửi được các bản đã duyệt, và tự trả lời FAQ nếu đang ở production.",
                    "kill-switch.cmd --off hoặc ./kill-switch --off",
                ):
                    print("Không đổi gì. Kill switch giữ nguyên.")
                    return 2
            except OwnerTerminalRequired as exc:
                print(str(exc))
                return 2
            factory.owner_set_kill_switch(args.on)
        state = factory.state()
        print("# Kill switch")
        print(f"- Trạng thái: {'bật' if state.kill_switch_on else 'tắt'}")
        print(f"- Mode: {state.mode}")
        if state.kill_switch_on:
            print("- Gửi, đăng, forward, xóa, đổi ads đang bị chặn.")
            print("- Chỉ chủ được tắt. Agent không tự tắt.")
            print("- Chủ tắt trong terminal của mình: `kill-switch.cmd --off` hoặc `./kill-switch --off`.")
        else:
            print("- Kill switch đang tắt. Chủ có thể bật lại bằng `/kill-switch`.")
        return 0

    if args.cmd in {"approve", "reject"}:
        try:
            if args.cmd == "approve":
                return factory.approve_in_terminal(args.item_id)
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
        print("usage not read" if five is None else f"5 giờ: {five:g}%")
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
        path = (
            factory.report_from_samples(args.date)
            if args.from_samples
            else factory.report(args.date)
        )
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
                "Production cho phép Trợ lý tự gửi câu trả lời FAQ.",
                "chạy lệnh promote trong terminal",
            ):
                print("Không đổi gì.")
                return 2
            result = factory.promote()
        except PermissionError as exc:
            print(str(exc))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    return 1
