from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from factory.allowlist import ToolDenied
from factory.app import Factory
from factory.paths import REPO_ROOT
from tests.helpers import draft, make_root, owner_approval


POST_DRAFT = json.loads(
    (REPO_ROOT / "samples" / "drafts" / "facebook-post.json").read_text(encoding="utf-8")
)


class FacebookSupervisedSendTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_reply_without_approval_is_refused(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        result = Factory(root).facebook_reply(draft())
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")

    def test_reply_with_owner_approval_is_fake_send(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        item = draft()
        result = Factory(root).facebook_reply(item, approval=owner_approval(item))
        self.assertTrue(result.allowed, result.reason)
        self.assertEqual(result.result, "sent_fake")
        self.assertEqual(result.lane, "owner")
        self.assertTrue(str(result.vendor_id).startswith("fake-"))

    def test_reply_blocked_when_kill_switch_on(self) -> None:
        root = make_root(self.tmp, mode="development", kill="on")
        item = draft()
        result = Factory(root).facebook_reply(item, approval=owner_approval(item))
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "kill switch đang bật")

    def test_post_without_approval_is_refused(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        result = Factory(root).facebook_post(POST_DRAFT)
        self.assertFalse(result.allowed)

    def test_post_with_approval_is_fake_publish(self) -> None:
        root = make_root(self.tmp, mode="development", kill="off")
        result = Factory(root).facebook_post(POST_DRAFT, approval=owner_approval(POST_DRAFT))
        self.assertTrue(result.allowed, result.reason)
        self.assertEqual(result.result, "sent_fake")
        self.assertEqual(result.lane, "owner")

    def test_production_post_still_waits_for_owner(self) -> None:
        root = make_root(self.tmp, mode="production", kill="off")
        result = Factory(root).facebook_post(POST_DRAFT)
        self.assertFalse(result.allowed)
        self.assertEqual(result.lane, "owner")

    def test_live_facebook_send_still_denied(self) -> None:
        root = make_root(self.tmp, kill="off")
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("facebook_send")
        with self.assertRaises(ToolDenied):
            Factory(root).call_tool("publish_post")


if __name__ == "__main__":
    unittest.main()
