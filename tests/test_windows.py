from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from factory.paths import REPO_ROOT
from tests.helpers import make_root

CMD_LAUNCHERS = ("setup.cmd", "doctor.cmd", "ads-csv.cmd", "approve.cmd", "gmail-connect.cmd", "kill-switch.cmd", ".claude/run-factory.cmd")
SH_LAUNCHERS = ("setup", "doctor", "ads-csv", "approve", "gmail-connect", "kill-switch", ".claude/run-factory")


def clean_env(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONIOENCODING", "PYTHONUTF8"}}
    env.update(extra)
    return env


class OutputEncodingTests(unittest.TestCase):
    """Skills read piped output, which uses a legacy code page on Windows."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name), kill="on")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_commands_print_vietnamese_when_locale_cannot(self) -> None:
        for command in ("doctor", "queue", "kill-switch", "usage", "ads-csv"):
            with self.subTest(command=command):
                done = subprocess.run(
                    [sys.executable, "-m", "factory", "--root", str(self.root), command],
                    cwd=REPO_ROOT,
                    env=clean_env(PYTHONIOENCODING="cp1252"),
                    capture_output=True,
                    check=False,
                )
                self.assertNotIn(b"UnicodeEncodeError", done.stderr)
                self.assertTrue(done.stdout.decode("utf-8").strip())


class LauncherTests(unittest.TestCase):
    def test_vietnamese_in_cmd_files_is_readable(self) -> None:
        # cmd.exe shows these lines as garbage in the usual console code page (437, 1258).
        for name in CMD_LAUNCHERS:
            text = (REPO_ROOT / name).read_text(encoding="utf-8")
            switch = text.find("chcp 65001 >nul")
            self.assertNotEqual(switch, -1, name)
            self.assertTrue(text[:switch].isascii(), name)

    def test_line_endings_are_pinned(self) -> None:
        names = CMD_LAUNCHERS + SH_LAUNCHERS
        done = subprocess.run(
            ["git", "check-attr", "eol", "--", *names],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        found = dict(line.split(": eol: ") for line in done.stdout.splitlines())
        for name in names:
            self.assertEqual(found[name], "crlf" if name in CMD_LAUNCHERS else "lf", name)

    @unittest.skipUnless(os.name == "nt", "cmd.exe only")
    def test_cmd_launcher_returns_the_real_exit_code(self) -> None:
        launcher = str(REPO_ROOT / ".claude" / "run-factory.cmd")
        for args, expected in ((["no-such-command"], 2), (["--help"], 0)):
            with self.subTest(args=args):
                done = subprocess.run(
                    ["cmd", "/c", launcher, *args],
                    env=clean_env(),
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(done.returncode, expected, done.stderr)


if __name__ == "__main__":
    unittest.main()
