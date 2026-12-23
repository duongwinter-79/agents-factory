from __future__ import annotations

import unittest
from pathlib import Path

from factory.paths import REPO_ROOT

SKILLS = {
    "doctor": "doctor",
    "setup": "setup",
    "daily-report": "daily-report",
    "approval-queue": "approval-queue",
    "kill-switch": "kill-switch",
    "usage": "usage",
    "language": "language",
}


class SkillFileTests(unittest.TestCase):
    def test_each_skill_file_exists_and_names_its_purpose(self) -> None:
        for folder, name in SKILLS.items():
            path = REPO_ROOT / ".claude" / "skills" / folder / "SKILL.md"
            self.assertTrue(path.is_file(), f"missing {path}")
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), path)
            self.assertIn(f"name: {name}", text)
            self.assertIn("description:", text)
            self.assertIn("Mục đích:", text)
            description = ""
            for line in text.splitlines():
                if line.startswith("description:"):
                    description = line.split(":", 1)[1].strip()
                    break
            self.assertTrue(description, f"{name} thiếu description")


if __name__ == "__main__":
    unittest.main()
