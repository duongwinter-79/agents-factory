"""The owner reads Vietnamese only: in the pages, in the terminal, in reports and in the guides."""

from __future__ import annotations

import ast
import contextlib
import io
import re
import unittest
from unittest import mock

from factory.cli import main
from factory.labels import KINDS, MODES, VIETNAMESE, said
from factory.meta import _explain
from tests.helpers import REPO_ROOT

# Code in backticks, a command or a file keeps its name.
ENGLISH = re.compile(r"kill switch|send gate|usage not read|\bnot read\b|token/usage|(?<![`\w/=\"'-])(?:production|development)\b(?![`\w=\"'-])", re.I)
GUIDES = ("README.md", "ads/README.md", "connectors/README.md", "docs/external-service-setup.md", "docs/facebook-page.md", "docs/safety-model.md", "jobs/README.md")


def sentences(path) -> list[str]:
    """Vietnamese texts of the program: the ones someone may read. Codes and comments have no Vietnamese letters."""
    found = []
    for one in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(one, ast.JoinedStr):
            found.append(" ".join(part.value for part in one.values if isinstance(part, ast.Constant)))
        elif isinstance(one, ast.Constant) and isinstance(one.value, str):
            found.append(one.value)
    return [text for text in found if VIETNAMESE.search(text) or text.startswith(("- ", "# "))]


class OwnerReadsVietnamese(unittest.TestCase):
    def test_no_english_terms_in_what_the_program_says(self) -> None:
        for path in sorted((REPO_ROOT / "factory").glob("*.py")):
            for text in sentences(path):
                if text != "kill switch đang bật":  # what old logs hold, only compared
                    self.assertIsNone(ENGLISH.search(text), f"{path.name}: {text}")
        self.assertIsNone(ENGLISH.search((REPO_ROOT / "factory" / "web" / "app.js").read_text(encoding="utf-8")))

    def test_no_english_terms_in_guides_and_skills(self) -> None:
        paths = [*(REPO_ROOT / name for name in GUIDES), *(REPO_ROOT / ".claude" / "skills").glob("*/SKILL.md"), *(REPO_ROOT / "jobs").glob("*.md")]
        for path in paths:
            for line in path.read_text(encoding="utf-8").splitlines():
                self.assertIsNone(ENGLISH.search(line), f"{path.name}: {line}")

    def test_labels_are_vietnamese(self) -> None:
        for text in (*MODES.values(), *(one for code, one in KINDS.items() if code != "spam")):
            self.assertRegex(text, VIETNAMESE)

    def test_english_errors_are_put_in_vietnamese_and_kept_aside(self) -> None:
        kept = io.StringIO()
        with contextlib.redirect_stderr(kept):
            for problem in (
                PermissionError(13, "Access is denied"), FileNotFoundError(2, "No such file"), OSError(28, "No space left on device"),
                OSError(5, "Input/output error"), ValueError("invalid literal for int()"), "API Error: 529 Overloaded",
            ):
                self.assertRegex(said(problem), VIETNAMESE)
                self.assertNotRegex(said(problem), r"denied|such|space|error|invalid|Overloaded")
        self.assertIn("Overloaded", kept.getvalue())
        self.assertEqual(said(ValueError("Hãy viết tên.")), "Hãy viết tên.")

    def test_english_details_stay_off_a_terminal(self) -> None:
        screen = io.StringIO()
        with contextlib.redirect_stderr(screen), mock.patch.object(screen, "isatty", return_value=True):
            said("Overloaded")
        self.assertEqual(screen.getvalue(), "")

    def test_meta_errors_show_the_right_but_not_the_english_or_the_key(self) -> None:
        kept, key = io.StringIO(), "EAAB" + "x" * 60
        with contextlib.redirect_stderr(kept):
            text, code = _explain({"code": 200, "message": f"Requires pages_messaging permission for {key}"})
            other, _ = _explain({"code": 100, "message": "Unsupported post request"})
        self.assertEqual(code, 200)
        self.assertIn("pages_messaging", text)
        self.assertNotIn("Requires", text)
        self.assertNotIn("Unsupported", other)
        self.assertIn("Unsupported", kept.getvalue())
        self.assertNotIn(key, text + kept.getvalue())

    def test_a_mistyped_command_is_explained_in_vietnamese(self) -> None:
        for words, expected in ((["nothing-like-this"], "không nhận giá trị"), (["reject"], "Còn thiếu: item_id"), (["status", "--no"], "Không có lựa chọn: --no")):
            shown = io.StringIO()
            with contextlib.redirect_stderr(shown), self.assertRaises(SystemExit) as stopped:
                main(words)
            self.assertEqual(stopped.exception.code, 2)
            self.assertIn(expected, shown.getvalue())
            self.assertNotIn("usage:", shown.getvalue())

    def test_help_has_no_english_headings(self) -> None:
        for words in (["--help"], ["kill-switch", "--help"], ["task", "add", "--help"]):
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown), self.assertRaises(SystemExit):
                main(words)
            self.assertIn("Cách dùng: ", shown.getvalue())
            self.assertNotRegex(shown.getvalue(), r"usage:|options:|positional|show this help")


if __name__ == "__main__":
    unittest.main()
