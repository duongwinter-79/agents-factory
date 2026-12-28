"""Speaks to factory.talk as Claude Code did when tried. What it does depends on the owner's words."""

import json
import sys


def out(**message) -> None:
    print(json.dumps(message), flush=True)


def heard() -> dict:
    line = sys.stdin.readline()
    if not line:
        sys.exit(0)
    return json.loads(line)


def said(text: str) -> None:
    out(type="assistant", message={"content": [{"type": "text", "text": text}]})


def ask(tool: str, given: dict) -> dict:
    out(type="control_request", request_id="r1", request={"subtype": "can_use_tool", "tool_name": tool, "input": given, "decision_reason": "Đọc kỹ"})
    return heard()


session = sys.argv[sys.argv.index("--resume") + 1] if "--resume" in sys.argv else ""
while True:
    message = heard()
    if message["type"] != "user":
        continue
    words = message["message"]["content"]
    if session == "gone":
        out(type="result", subtype="error_during_execution", is_error=True, errors=["No conversation found with session ID: gone"])
        sys.exit(1)
    out(type="system", subtype="init", session_id=session or "new-session")
    out(type="rate_limit_event", rate_limit_info={"unifiedWindows": {"five_hour": {"utilization": 0.25, "resetsAt": 4000000000}}})
    ok = True
    if "GỬI" in words:
        answer = ask("mcp__claude_ai_Gmail__send_message", {"to": ["a@example.com"], "subject": "Chào", "body": "Nội dung thư"})
        said(json.dumps(answer, ensure_ascii=False))
    elif "HỎI" in words:
        answer = ask("AskUserQuestion", {"questions": [{"question": "Màu nào?", "options": [{"label": "Xanh"}, {"label": "Đỏ"}]}]})
        said(json.dumps(answer, ensure_ascii=False))
    elif "LÂU" in words:
        out(type="stream_event", event={"type": "message_start"})
        out(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Đang viết"}})
        ok = heard().get("request", {}).get("subtype") != "interrupt"
    elif "HỎNG" in words:
        print("máy lỗi", file=sys.stderr, flush=True)
        sys.exit(3)
    elif "HẾT" in words:
        said("You've hit your 5-hour limit")
        out(type="result", subtype="success", is_error=True, result="You've hit your 5-hour limit")
        continue
    elif "KẾT NỐI" in words:
        out(type="assistant", message={"content": [{"type": "tool_use", "name": "Bash", "input": {"command": ".claude/run-factory connect gmail"}}]})
        said("xong")
    else:
        said(f"Đã nghe: {words}")
    out(type="result", subtype="success" if ok else "error_during_execution", is_error=not ok, result="" if ok else None, errors=[] if ok else ["[ede_diagnostic]"])
