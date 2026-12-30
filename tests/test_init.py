from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from factory.app import Factory
from factory.paths import REPO_ROOT

IGNORED_PATHS = (
    "knowledge/prices.md",
    "language/style.json",
    "language/corrections.jsonl",
    "queue/item.json",
    "drafts/item.json",
    "logs/audit.jsonl",
    "reports/daily/today.md",
    "state/mode",
    "tasks/0a1b2c3d/result.md",
    "expenses/chi-20261228-0a1b/expense.json",
    "customers/khach-0a1b2c3d.json",
    "connectors/facebook.json",
    "learning/business.md",
    "ads/so-lieu-that.csv",
)


class InitLocalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "factory"
        self.root.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_init_creates_safe_defaults_and_no_example_facts(self) -> None:
        Factory(self.root).init_local()
        for name, value in (("mode", "development"), ("kill_switch", "on")):
            self.assertEqual((self.root / "state" / name).read_text(encoding="utf-8").strip(), value)
        self.assertEqual(list((self.root / "knowledge").iterdir()), [])
        style = json.loads((self.root / "language" / "style.json").read_text(encoding="utf-8"))
        self.assertEqual([style.get(key) for key in ("industry", "audience", "tone")], [None, None, None])

    def test_init_keeps_what_the_owner_already_has(self) -> None:
        Factory(self.root).init_local()
        mine = self.root / "state" / "kill_switch"
        mine.write_text("off\n", encoding="utf-8")
        self.assertEqual(Factory(self.root).init_local(), [])
        self.assertEqual(mine.read_text(encoding="utf-8"), "off\n")

    def test_local_paths_are_ignored_by_git(self) -> None:
        for relative in IGNORED_PATHS:
            completed = subprocess.run(
                ["git", "check-ignore", "-q", relative],
                cwd=REPO_ROOT,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, f"{relative} phải bị gitignore")
        tracked = subprocess.run(
            ["git", "ls-files", "samples/knowledge/prices.md", "samples/language/style.json"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("samples/knowledge/prices.md", tracked.stdout)
        self.assertIn("samples/language/style.json", tracked.stdout)


if __name__ == "__main__":
    unittest.main()
