from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from factory.doctor import render_doctor, run_doctor
from factory.setup import confirm_facebook_page
from tests.helpers import make_root


class FacebookStatusTests(unittest.TestCase):
    def test_naming_a_page_does_not_hide_the_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp), kill="on")
            confirm_facebook_page(root, "Trang thử")
            text = render_doctor(run_doctor(root, []))
        self.assertIn("chưa đọc và chưa trả lời trực tiếp được", text)


if __name__ == "__main__":
    unittest.main()
