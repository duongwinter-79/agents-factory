from __future__ import annotations

READ_TOOLS = frozenset(
    {
        "read_knowledge",
        "read_queue",
        "read_audit",
        "read_state",
        "read_draft",
        "list_drafts",
        "read_sample",
        "read_ads_csv",
        "read_facebook_paste",
        "read_gmail_capture",
    }
)
LOCAL_WRITE_TOOLS = frozenset(
    {
        "write_draft",
        "write_queue",
        "write_report",
        "append_audit",
        "run_checker",
    }
)
SEND_TOOLS = frozenset(
    {
        "fake_send",
        "send_message",
        "reply",
        "forward",
        "publish_post",
        "delete_message",
        "change_ads",
        "create_draft_live",
    }
)
DENIED_LIVE_CONNECTORS = frozenset(
    {
        "gmail_search",
        "gmail_send",
        "facebook_read",
        "facebook_send",
        "ads_insights",
        "ads_manage",
    }
)

ALLOWED_TOOLS = READ_TOOLS | LOCAL_WRITE_TOOLS | SEND_TOOLS


class ToolDenied(PermissionError):
    pass


def check_tool(name: str, *, via_send_gate: bool = False) -> None:
    if name in DENIED_LIVE_CONNECTORS:
        raise ToolDenied(
            f"Không dùng được công cụ {name}, vì Trợ lý chưa kết nối trực tiếp với dịch vụ này."
        )
    if name not in ALLOWED_TOOLS:
        raise ToolDenied(f"Công cụ {name} không nằm trong danh sách được phép.")
    if name in SEND_TOOLS and not via_send_gate:
        raise ToolDenied(
            f"Công cụ gửi {name} chỉ được dùng thông qua send gate."
        )
