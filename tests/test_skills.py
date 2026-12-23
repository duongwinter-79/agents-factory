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
    "paste": "paste",
    "ads-csv": "ads-csv",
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
            body = text.split("---", 2)[-1]
            for line in body.splitlines():
                stripped = line.strip().lstrip("`")
                self.assertFalse(
                    stripped.startswith("python3") or stripped.startswith("python "),
                    f"{name} còn bảo chủ gõ lệnh máy: {line}",
                )

    def test_readme_tells_owner_to_use_skills(self) -> None:
        text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("/setup", text)
        self.assertIn("/doctor", text)
        self.assertIn("/language", text)
        self.assertIn("setup.cmd", text)
        self.assertIn("./setup", text)
        self.assertIn("/paste", text)
        self.assertIn("paste.cmd", text)
        self.assertIn("./paste", text)
        self.assertIn("inbox/", text)
        self.assertIn("/ads-csv", text)
        self.assertIn("ads-csv.cmd", text)
        self.assertIn("./ads-csv", text)
        self.assertIn("ads/", text)
        self.assertIn("winget install --id Python.Python.3.12 -e", text)
        self.assertIn("brew install python", text)
        self.assertNotIn("python.org", text)
        self.assertNotIn("trang chính thức", text)
        self.assertNotIn("python -m", text)


if __name__ == "__main__":
    unittest.main()
