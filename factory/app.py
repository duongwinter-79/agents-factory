from __future__ import annotations

from pathlib import Path

from factory.ads import analyze_and_write, refuse_ads_change
from factory.doctor import render_doctor, run_doctor
from factory.init import render_init, run_init
from factory.setup import (
    confirm_facebook_page,
    confirm_gmail_mailbox,
    render_setup_status,
    setup_status,
)
from factory.allowlist import check_tool
from factory.audit import append_event
from factory import gmail
from factory.clock import report_day
from factory.facebook import draft_from_paste, list_pastes, read_paste
from factory.owner_ads import run_owner_ads
from factory.language import (
    add_list_item,
    apply_style,
    record_correction,
    render_language,
    set_profile,
)
from factory.facebook_send import supervised_post, supervised_reply
from factory.gates import gates_as_dict, run_gates
from factory.approval_queue import record_decision, render_queue, revise_draft
from factory.promote import (
    check_promotion,
    demote,
    demote_if_gate_error,
    owner_promote,
    render_promotion_report,
    review_sample_item,
)
from factory.paths import REPO_ROOT
from factory.owner_terminal import approve_in_terminal
from factory.report import write_daily_report
from factory.samples import seed_from_samples
from factory.send_gate import SendResult, attempt_send, call_tool_direct
from factory.state import FactoryState, load_state, write_owner_state
from factory.usage import record_run, record_windows
from factory.usage_notice import render_usage_notice, write_usage_notice


class Factory:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else REPO_ROOT

    def state(self) -> FactoryState:
        return load_state(self.root)

    def check(self, draft: dict) -> dict:
        check_tool("run_checker")
        return gates_as_dict(run_gates(self.root, draft))

    def send(
        self,
        draft: dict,
        *,
        tool: str = "fake_send",
        usage_note: str = "usage not read",
    ) -> SendResult:
        return attempt_send(
            self.root,
            draft,
            tool=tool,
            usage_note=usage_note,
        )

    def call_tool(self, name: str) -> None:
        call_tool_direct(name)

    def report(self, day: str | None = None) -> Path:
        check_tool("write_report")
        return write_daily_report(self.root, day)

    def report_from_samples(self, day: str | None = None) -> Path:
        check_tool("write_report")
        day = report_day(day)
        return write_daily_report(seed_from_samples(self.root), day)

    def record_usage(self, payload: dict | None) -> dict:
        return record_run(self.root, payload)

    def record_windows(self, payload: object) -> dict:
        return record_windows(self.root, payload)

    def owner_set_mode(self, mode: str, actor: str = "owner") -> None:
        if mode not in {"development", "production"}:
            raise ValueError("Chế độ chỉ có thể là development hoặc production.")
        if mode == "production":
            owner_promote(self.root, actor=actor)
            return
        if actor != "owner":
            raise PermissionError("Chỉ chủ máy mới được sửa các file trong state/.")
        demote(self.root, actor="owner", reason="chủ chuyển về development")

    def owner_set_kill_switch(self, on: bool, actor: str = "owner") -> None:
        write_owner_state(
            self.root,
            "state/kill_switch",
            ("on" if on else "off") + "\n",
            actor,
        )
        append_event(self.root, {"kind": "kill_switch", "result": "on" if on else "off", "actor": actor})

    def analyze_ads(self, csv_path: Path) -> dict:
        return analyze_and_write(self.root, Path(csv_path))

    def owner_ads(self, filename: str | None = None) -> tuple[int, str]:
        return run_owner_ads(self.root, filename)

    def change_ads(self, action: str = "change_ads") -> None:
        refuse_ads_change(self.root, action)

    def facebook_read(self, paste_path: Path) -> dict:
        return read_paste(Path(paste_path))

    def facebook_draft(self, paste_path: Path) -> dict:
        return draft_from_paste(self.root, Path(paste_path))

    def gmail_capture(self, call: object) -> dict:
        return gmail.capture(self.root, call)

    def gmail_draft(self, thread_id: str | None = None) -> dict:
        return gmail.draft_captured(self.root, thread_id)

    def facebook_draft_samples(self) -> list[dict]:
        folder = self.root / "samples" / "inbox"
        return [self.facebook_draft(path) for path in list_pastes(folder)]

    def facebook_reply(self, draft: dict) -> SendResult:
        return supervised_reply(self.root, draft)

    def facebook_post(self, draft: dict) -> SendResult:
        return supervised_post(self.root, draft)

    def promotion_check(self) -> dict:
        return check_promotion(self.root)

    def promotion_report(self) -> str:
        return render_promotion_report(self.promotion_check())

    def promote(self, actor: str = "owner") -> dict:
        return owner_promote(self.root, actor=actor)

    def review_sample(self, item_id: str, *, wrong: bool, actor: str = "owner") -> dict:
        return review_sample_item(self.root, item_id, wrong=wrong, actor=actor)

    def demote_on_gate_error(self) -> bool:
        return demote_if_gate_error(self.root)

    def doctor(self) -> dict:
        return run_doctor(self.root)

    def doctor_report(self) -> str:
        return render_doctor(self.doctor())

    def setup_status(self) -> dict:
        return setup_status(self.root)

    def setup_report(self) -> str:
        return render_setup_status(self.setup_status())

    def setup_gmail(self, mailbox: str, actor: str = "owner") -> dict:
        return confirm_gmail_mailbox(self.root, mailbox, actor=actor)

    def setup_facebook(self, page: str, actor: str = "owner", human_agent_approved: bool | None = None) -> dict:
        return confirm_facebook_page(self.root, page, actor=actor, human_agent_approved=human_agent_approved)

    def init_local(
        self,
        *,
        actor: str = "owner",
        interactive: bool | None = None,
        industry: str | None = None,
        audience: str | None = None,
        tone: str | None = None,
        gmail: str | None = None,
        facebook_page: str | None = None,
    ) -> dict:
        return run_init(
            self.root,
            actor=actor,
            interactive=interactive,
            industry=industry,
            audience=audience,
            tone=tone,
            gmail=gmail,
            facebook_page=facebook_page,
        )

    def init_report(self, result: dict) -> str:
        return render_init(result)

    def queue_report(self) -> str:
        return render_queue(self.root)

    def reject(self, item_id: str) -> dict:
        return record_decision(self.root, item_id, approve=False, actor="owner")

    def revise(self, item_id: str, body: str) -> dict:
        return revise_draft(self.root, item_id, body)

    def approve_in_terminal(self, item_id: str | None = None) -> int:
        return approve_in_terminal(self.root, item_id)

    def usage_report(self) -> str:
        write_usage_notice(self.root)
        return render_usage_notice(self.root)

    def language_report(self) -> str:
        return render_language(self.root)

    def language_set(
        self,
        *,
        actor: str = "owner",
        industry: str | None = None,
        audience: str | None = None,
        tone: str | None = None,
    ) -> dict:
        return set_profile(
            self.root,
            actor=actor,
            industry=industry,
            audience=audience,
            tone=tone,
        )

    def language_add(self, field: str, value: str, actor: str = "owner") -> dict:
        return add_list_item(self.root, field, value, actor)

    def language_correct(
        self,
        *,
        before: str,
        after: str,
        actor: str = "owner",
        draft_id: str | None = None,
    ) -> dict:
        return record_correction(
            self.root,
            before=before,
            after=after,
            actor=actor,
            draft_id=draft_id,
        )

    def language_apply(self, body: str) -> str:
        return apply_style(self.root, body)
