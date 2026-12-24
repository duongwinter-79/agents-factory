from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.audit import append_event
from factory.clock import today_iso
from factory.labels import PROMOTION_CHECKS
from tests.helpers import approve, draft, faq, make_root, own_knowledge


def _seed_promotion_evidence(root: Path, kinds=("faq_hours", "faq_price", "faq_address"), sends=5) -> None:
    factory = Factory(root)
    own_knowledge(root)
    drafts = [faq(root, kinds[number % len(kinds)], number) for number in range(sends)]
    assert not factory.send(drafts[0]).allowed
    factory.owner_set_kill_switch(False)
    assert not factory.send(drafts[0]).allowed
    for item in drafts:
        approve(root, item)
        sent = factory.send(item)
        assert sent.allowed, sent.reason
    factory.owner_set_kill_switch(True)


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

    def test_too_little_evidence_blocks_promote(self) -> None:
        for name, kwargs, check in (
            ("few", {"sends": 4}, "supervised_development_send"),
            ("one-kind", {"kinds": ("faq_hours",)}, "every_auto_type_tried"),
        ):
            with self.subTest(name=name):
                root = make_root(self.tmp / name, mode="development", kill="on")
                _seed_promotion_evidence(root, **kwargs)
                self.assertEqual(Factory(root).promotion_check()["missing"], [check])

    def test_sample_facts_block_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        _seed_promotion_evidence(root)
        sample = Path(__file__).parent.parent / "samples" / "knowledge" / "address.md"
        (root / "knowledge" / "address.md").write_text(sample.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(Factory(root).promotion_check()["missing"], ["knowledge_is_yours"])

    def test_old_gate_error_does_not_undo_a_later_promotion(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        append_event(root, {"kind": "send", "id": "bad", "lane": "auto", "result": "sent_fake", "gates": {}})
        self.assertTrue(Factory(root).demote_on_gate_error())
        (root / "state" / "mode").write_text("production\n", encoding="utf-8")
        append_event(root, {"kind": "mode_change", "mode": "production"})
        self.assertFalse(Factory(root).demote_on_gate_error())

    def test_send_and_report_check_for_gate_errors(self) -> None:
        for name, act in (("send", lambda f: f.send(draft())), ("report", lambda f: f.report())):
            with self.subTest(name=name):
                root = make_root(self.tmp / name, mode="production", kill="off")
                append_event(root, {"kind": "send", "id": "bad", "lane": "auto", "result": "sent_fake", "gates": {}})
                act(Factory(root))
                self.assertEqual(Factory(root).state().mode, "development")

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

    def test_only_a_missing_approval_counts_as_the_unapproved_test(self) -> None:
        # promote.py finds this evidence by the word "duyệt" in the reason, so other reasons must not contain it.
        root = make_root(self.tmp, mode="development", kill="on")
        factory = Factory(root)

        def counted() -> bool:
            return factory.promotion_check()["checks"]["unapproved_send_refused"]

        item, unchecked = draft(), draft(id="no-restatement", restatement="")
        self.assertFalse(factory.send(item).allowed)
        factory.owner_set_kill_switch(False)
        self.assertFalse(factory.send(unchecked).allowed)
        self.assertFalse(factory.send(draft(id="../bad")).allowed)
        approve(root, item)
        self.assertTrue(factory.send(item).allowed)
        self.assertFalse(factory.send(item).allowed)
        self.assertFalse(counted())
        self.assertFalse(factory.send(draft(id="never-approved")).allowed)
        self.assertTrue(counted())

    def test_every_check_has_wording(self) -> None:
        checks = Factory(make_root(self.tmp)).promotion_check()["checks"]
        self.assertEqual(set(checks), set(PROMOTION_CHECKS))

    def test_kill_switch_send_still_refused_before_promote(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        item = draft()
        approve(root, item)
        result = Factory(root).send(item)
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "kill switch đang bật")


if __name__ == "__main__":
    unittest.main()
