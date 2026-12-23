from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.audit import append_event
from factory.clock import today_iso
from tests.helpers import draft, make_root, owner_approval


def _seed_promotion_evidence(root: Path) -> None:
    factory = Factory(root)
    item = draft()
    refused = factory.send(item)
    assert not refused.allowed
    (root / "state" / "kill_switch").write_text("off\n", encoding="utf-8")
    unapproved = factory.send(item)
    assert not unapproved.allowed
    sent = factory.send(item, approval=owner_approval(item))
    assert sent.allowed
    (root / "state" / "kill_switch").write_text("on\n", encoding="utf-8")


class PromotionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_promote_without_evidence_is_refused(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        result = Factory(root).promotion_check()
        self.assertFalse(result["ready"])
        with self.assertRaises(PermissionError):
            Factory(root).promote()
        self.assertEqual(Factory(root).state().mode, "development")

    def test_agent_cannot_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        _seed_promotion_evidence(root)
        with self.assertRaises(PermissionError):
            Factory(root).promote(actor="agent")
        self.assertEqual(Factory(root).state().mode, "development")

    def test_owner_promote_succeeds_when_checks_pass(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        _seed_promotion_evidence(root)
        result = Factory(root).promote()
        self.assertTrue(result["ready"])
        self.assertEqual(Factory(root).state().mode, "production")
        self.assertIsNone(result["token_cap"])

    def test_missing_token_cap_does_not_block_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        _seed_promotion_evidence(root)
        check = Factory(root).promotion_check()
        self.assertTrue(check["checks"]["token_cap_optional"])
        self.assertIsNone(check["token_cap"])
        self.assertTrue(check["ready"], check["missing"])

    def test_missing_knowledge_blocks_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        _seed_promotion_evidence(root)
        (root / "knowledge" / "prices.md").unlink()
        check = Factory(root).promotion_check()
        self.assertFalse(check["ready"])
        self.assertIn("knowledge/prices.md", check["missing_knowledge"])

    def test_wrong_daily_sample_demotes_to_development(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        result = Factory(root).review_sample("auto-1", wrong=True)
        self.assertTrue(result["demoted"])
        self.assertEqual(Factory(root).state().mode, "development")

    def test_send_missing_gates_demotes(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        append_event(
            root,
            {
                "kind": "send",
                "id": "bad-1",
                "mode": "production",
                "lane": "auto",
                "result": "sent_fake",
                "date": today_iso(),
                "gates": {},
            },
        )
        self.assertTrue(Factory(root).demote_on_gate_error())
        self.assertEqual(Factory(root).state().mode, "development")

    def test_job_still_cannot_change_mode(self) -> None:
        root = make_root(self.tmp)
        with self.assertRaises(PermissionError):
            Factory(root).owner_set_mode("production", actor="job")
        self.assertEqual(Factory(root).state().mode, "development")

    def test_kill_switch_send_still_refused_before_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        item = draft()
        result = Factory(root).send(item, approval=owner_approval(item))
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "kill switch đang bật")


if __name__ == "__main__":
    unittest.main()
