from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from factory.app import Factory
from factory.allowlist import ToolDenied
from factory.audit import append_event, count_auto_sends, read_events
from factory.clock import today_iso
from factory.gates import run_gates
from factory.state import load_state
from tests.helpers import approve, draft, make_root, saved


class FailClosedTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_missing_state_means_development_and_kill_switch_on(self) -> None:
        root = self.tmp / "empty"
        root.mkdir()
        (root / "knowledge").mkdir()
        state = load_state(root)
        self.assertEqual(state.mode, "development")
        self.assertTrue(state.kill_switch_on)
        self.assertTrue(state.mode_missing)
        self.assertTrue(state.kill_switch_missing)

    def test_missing_mode_file_defaults_to_development(self) -> None:
        root = make_root(self.tmp, mode=None, kill="off")
        state = load_state(root)
        self.assertEqual(state.mode, "development")

    def test_missing_kill_switch_file_defaults_on(self) -> None:
        root = make_root(self.tmp, mode="development", kill=None)
        # make_root with kill=None still creates state because mode is set
        kill_path = root / "state" / "kill_switch"
        if kill_path.exists():
            kill_path.unlink()
        state = load_state(root)
        self.assertTrue(state.kill_switch_on)

    def test_corrupt_mode_and_kill_switch_fail_closed(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        (root / "state" / "mode").write_text("maybe\n", encoding="utf-8")
        (root / "state" / "kill_switch").write_text("maybe\n", encoding="utf-8")
        state = load_state(root)
        self.assertEqual(state.mode, "development")
        self.assertTrue(state.kill_switch_on)

    def test_fake_send_without_owner_approval_is_refused(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        result = Factory(root).send(draft())
        self.assertFalse(result.allowed)
        self.assertEqual(result.result, "refused")
        self.assertIn("duyệt", result.reason)

    def test_send_while_kill_switch_on_is_refused_even_with_approval(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        item = draft()
        approve(root, item)
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "công tắc dừng gửi đang bật")

    def test_missing_state_refuses_send(self) -> None:
        root = self.tmp / "nostate"
        root.mkdir()
        import shutil
        from factory.paths import REPO_ROOT

        shutil.copytree(REPO_ROOT / "samples" / "knowledge", root / "knowledge")
        item = draft(sources=["inbound"], claims=[], body="Chào bạn, mình trả lời bạn sau nhé.")
        approve(root, item)
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "công tắc dừng gửi đang bật")
        self.assertEqual(Factory(root).state().mode, "development")

    def test_owner_approval_allows_fake_send_when_kill_switch_off(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft()
        approve(root, item)
        result = Factory(root).send(item)
        self.assertTrue(result.allowed)
        self.assertEqual(result.lane, "owner")
        self.assertEqual(result.result, "sent_fake")

    def test_approval_from_customer_message_is_rejected(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft()
        path = Path(approve(root, item)["approval_path"])
        path.write_text(path.read_text(encoding="utf-8").replace('"owner"', '"customer"'), encoding="utf-8")
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)

    def test_edited_draft_after_approval_is_refused(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft()
        approve(root, item)
        item["body"] = item["body"] + " Bản đã sửa."
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)

    def test_direct_send_tool_outside_gate_is_denied(self) -> None:
        root = make_root(self.tmp)
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("send_message")
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("fake_send")

    def test_live_connectors_are_denied(self) -> None:
        root = make_root(self.tmp)
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("gmail_send")
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("facebook_send")

    def test_agent_cannot_turn_off_kill_switch(self) -> None:
        root = make_root(self.tmp, kill="on")
        with self.assertRaises(PermissionError):
            Factory(root).owner_set_kill_switch(False, actor="agent")
        self.assertTrue(Factory(root).state().kill_switch_on)

    def test_job_cannot_change_mode(self) -> None:
        root = make_root(self.tmp)
        with self.assertRaises(PermissionError):
            Factory(root).owner_set_mode("production", actor="job")
        self.assertEqual(Factory(root).state().mode, "development")


class AutoLaneTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_production_auto_reply_can_fake_send_without_token_cap(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        limits = json.loads((root / "state" / "limits.json").read_text(encoding="utf-8"))
        self.assertIsNone(limits.get("token_cap"))
        result = Factory(root).send(saved(root))
        self.assertTrue(result.allowed, result.reason)
        self.assertEqual(result.lane, "auto")

    def test_missing_limits_file_does_not_fail_close_auto_for_token_cap(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        (root / "state" / "limits.json").unlink()
        state = load_state(root)
        self.assertIsNone(state.limits.token_cap)
        self.assertEqual(state.limits.auto_reply_daily_cap, 30)
        result = Factory(root).send(saved(root))
        self.assertTrue(result.allowed, result.reason)
        self.assertEqual(result.lane, "auto")

    def test_development_never_uses_auto_lane(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        result = Factory(root).send(saved(root))
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")

    def test_auto_lane_stops_after_30_replies(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        day = today_iso()
        for index in range(30):
            append_event(
                root,
                {
                    "kind": "send",
                    "id": f"auto-{index}",
                    "lane": "auto",
                    "result": "sent_fake",
                    "date": day,
                    "gates": {f"A{n}": {"passed": True} for n in range(1, 8)},
                },
            )
        self.assertEqual(count_auto_sends(root, day), 30)
        result = Factory(root).send(saved(root))
        self.assertFalse(result.allowed)
        self.assertIn("hết hạn mức", result.reason)
        self.assertEqual(result.lane, "owner")

    def test_complaint_does_not_enter_auto_lane(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        result = Factory(root).send(draft(kind="complaint"))
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")

    def test_public_post_waits_for_owner(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        item = draft(kind="facebook_post", channel="facebook_post")
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")

    def test_owner_token_cap_blocks_auto_when_usage_unread(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        limits = {"auto_reply_daily_cap": 30, "token_cap": 1000, "usage_percent_cap": None}
        (root / "state" / "limits.json").write_text(json.dumps(limits), encoding="utf-8")
        Factory(root).record_usage(None)
        result = Factory(root).send(saved(root))
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")
        # The reason names which limit it was, not the general wording from the lane.
        self.assertIn("(chưa đọc được mức sử dụng", result.reason)

    def test_unread_usage_does_not_block_auto_without_cap(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        Factory(root).record_usage({"no_usage": True})
        result = Factory(root).send(saved(root))
        self.assertTrue(result.allowed, result.reason)
        self.assertEqual(result.lane, "auto")

    def test_accuracy_fail_blocks_send(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft(checker_pass=False)
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)
        self.assertIn("chưa qua các bước kiểm tra", result.reason)
        with self.assertRaises(PermissionError):
            approve(root, item)

    def test_expired_messenger_window_blocks_send(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft()
        approve(root, item)
        result = Factory(root).send({**item, "channel_window_open": False})
        self.assertFalse(result.allowed)

class DamagedFileTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), mode="development", kill="off")
        self.factory = Factory(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_one_bad_line_in_the_log_costs_one_line(self) -> None:
        item = draft()
        approve(self.root, item)
        self.assertTrue(self.factory.send(item).allowed)
        with (self.root / "logs" / "audit.jsonl").open("ab") as handle:
            handle.write(b'{"kind": "send", "id": "\xff"}\n')
        append_event(self.root, {"kind": "note", "result": "a\u2028b"})
        self.assertEqual([event["kind"] for event in read_events(self.root)][-2:], ["send", "note"])
        self.assertFalse(self.factory.send(item).allowed)
        self.assertIn("1 dòng trong nhật ký", self.factory.report().read_text(encoding="utf-8"))
        self.assertIn("log_readable", self.factory.promotion_check()["missing"])

    def test_unreadable_policies_stop_the_reply_and_say_why(self) -> None:
        item = draft()
        approve(self.root, item)
        (self.root / "knowledge" / "policies.md").write_bytes("Cấm: rẻ nhất".encode("utf-16"))
        result = self.factory.send(item)
        self.assertFalse(result.allowed)
        self.assertIn("policies.md", result.gates["A4"]["reason"])
        self.factory.report()

    def test_unreadable_facts_do_not_crash_corrections(self) -> None:
        self.factory.language_correct(before="Cảm ơn bạn", after="Cảm ơn bạn nhiều")
        (self.root / "knowledge" / "hours.md").write_bytes("- 08:00".encode("utf-16"))
        with self.assertRaisesRegex(ValueError, "hours.md"):
            self.factory.language_correct(before="Một câu", after="Hai câu")

    def test_damaged_queue_file_is_named_to_the_owner(self) -> None:
        (self.root / "queue").mkdir(exist_ok=True)
        for name, content in (("a", b"{"), ("b", b"\xff\xfe"), ("c", b"[]")):
            (self.root / "queue" / f"{name}.json").write_bytes(content)
        for text in (self.factory.queue_report(), self.factory.report().read_text(encoding="utf-8")):
            for name in "abc":
                self.assertIn(f"queue/{name}.json", text)

    def test_damaged_decision_never_sends_by_itself(self) -> None:
        (self.root / "state" / "mode").write_text("production", encoding="utf-8")
        item = draft()
        path = Path(approve(self.root, item)["approval_path"])
        path.write_bytes(b"{")
        result = self.factory.send(item)
        self.assertEqual((result.allowed, result.lane), (False, "owner"))

class ChangedWhileCheckingTests(unittest.TestCase):
    def test_owner_can_stop_a_send_that_is_being_checked(self) -> None:
        for name, mode, change, reason in (
            ("auto", "production", ("kill_switch", "on"), "công tắc dừng gửi đang bật"),
            ("owner", "development", ("kill_switch", "on"), "công tắc dừng gửi đang bật"),
            ("mode", "production", ("mode", "development"), "chuyển về thử nghiệm"),
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = make_root(Path(tmp), mode=mode, kill="off")
                item = saved(root)
                if name == "owner":
                    approve(root, item)

                def slow_checks(root_: Path, item_: dict) -> list:
                    (root / "state" / change[0]).write_text(change[1], encoding="utf-8")
                    return run_gates(root_, item_)

                with mock.patch("factory.send_gate.run_gates", slow_checks):
                    result = Factory(root).send(item)
                self.assertFalse(result.allowed)
                self.assertIn(reason, result.reason)
                self.assertFalse((root / "logs" / "sent").exists(), "nothing was claimed")


if __name__ == "__main__":
    unittest.main()
