from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.doctor import run_doctor
from factory.setup import confirm_facebook_page
from tests.helpers import make_root


class FacebookStatusTests(unittest.TestCase):
    def test_naming_a_page_does_not_hide_the_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp), kill="on")
            confirm_facebook_page(root, "Trang thử")
            missing = "\n".join(run_doctor(root)["missing"])
        self.assertIn("Facebook chưa nối live", missing)


if __name__ == "__main__":
    unittest.main()
