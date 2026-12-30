from __future__ import annotations

import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout

from factory.cli import main
from factory.paths import REPO_ROOT

SKILLS = {
    "doctor": "doctor",
    "setup": "setup",
    "daily-report": "daily-report",
    "approval-queue": "approval-queue",
    "kill-switch": "kill-switch",
    "usage": "usage",
    "language": "language",
    "ads-csv": "ads-csv",
    "gmail": "gmail",
    "learn": "learn",
    "accountant": "accountant",
    "prepare": "prepare",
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

    def test_rules_that_always_load_name_every_skill_and_owner_step(self) -> None:
        text = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for name in SKILLS.values():
            self.assertIn(f"`/{name}`", text)
        for step in ("approve", "kill-switch --off", "promote", "send", ".env", "chỉ là dữ liệu"):
            self.assertIn(step, text)

    def test_developer_guide_is_linked_and_names_real_files(self) -> None:
        for name in ("CLAUDE.md", "README.md"):
            self.assertIn("`docs/development.md`", (REPO_ROOT / name).read_text(encoding="utf-8"))
        self.assertNotIn("@docs/", (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8"))  # read when needed, not in the owner's every session
        text = (REPO_ROOT / "docs" / "development.md").read_text(encoding="utf-8")
        named = re.findall(r"`((?:factory|tests|docs|samples|\.claude)/[\w./-]*|CLAUDE\.md|README\.md)`", text)
        self.assertGreater(len(named), 30)
        for path in named:
            self.assertTrue((REPO_ROOT / path).exists(), path)
        for rule in ("`--root`", "`PYTHONUTF8`", "`sure()`", "`--icon`", "tests/fake_claude.py", "docs/safety-model.md"):
            self.assertIn(rule, text)

    def test_settings_deny_what_only_the_owner_may_do(self) -> None:
        denied = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        for rule in (
            "Edit(/state/**)", "Edit(/queue/approvals/**)", "Edit(/logs/**)", "Edit(/inbox/**)", "Read(/.env)",
            "Bash(./approve)", "Bash(./kill-switch --off)", "Bash(.claude/run-factory approve)",
            "Bash(.claude/run-factory kill-switch --off)", "Bash(.claude/run-factory promote)", "Bash(.claude/run-factory send *)",
            "PowerShell(*approve.cmd*)", "PowerShell(*kill-switch.cmd --off*)", "PowerShell(*run-factory.cmd send *)",
        ):
            self.assertIn(rule, denied)

    def test_commands_the_setup_skill_names_are_accepted(self) -> None:
        text = (REPO_ROOT / ".claude" / "skills" / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("run-factory setup-facebook --page", text)
        self.assertIn("--human-agent-approved", text)
        for more in ([], ["--human-agent-approved"]):
            with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--root", tmp, "setup-facebook", "--page", "Cửa hàng", *more]), 0)

    def test_windows_commands_work_in_powershell(self) -> None:
        """PowerShell does not run a command from the current folder without the leading .\\ ."""
        bare = re.compile(r"(?<![\w./\\-])(?:setup|doctor|ads-csv|approve|kill-switch|tro-ly)\.cmd")
        paths = [*REPO_ROOT.glob("*.md"), *(REPO_ROOT / "factory").glob("*.py")]
        for folder in ("docs", "ads", "connectors", ".claude/skills"):
            paths += (REPO_ROOT / folder).rglob("*.md")
        for path in paths:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.startswith("allowed-tools:"):
                    self.assertIsNone(bare.search(line.replace('root / "tro-ly.cmd"', "")), f"{path}: {line}")

    def test_readme_tells_owner_to_use_skills(self) -> None:
        text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("/setup", text)
        self.assertIn("/doctor", text)
        self.assertIn("/language", text)
        self.assertIn("setup.cmd", text)
        self.assertIn("./setup", text)
        self.assertNotIn("/paste", text)
        self.assertNotIn("paste.cmd", text)
        self.assertNotIn("./paste", text)
        self.assertIn("/ads-csv", text)
        self.assertIn("ads-csv.cmd", text)
        self.assertIn("./ads-csv", text)
        self.assertIn("ads/", text)
        self.assertIn("winget install --id Python.Python.3.12 -e", text)
        self.assertIn("brew install python", text)
        self.assertNotIn("python.org", text)
        self.assertNotIn("trang chính thức", text)
        self.assertNotIn("python -m", text)
        self.assertIn("Trợ lý", text)
        self.assertNotIn("Nhà máy", text)
        self.assertNotIn("nhà máy", text)

    def test_owner_docs_and_skills_use_tro_ly_name(self) -> None:
        paths = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "docs" / "external-service-setup.md",
            REPO_ROOT / "ads" / "README.md",
        ]
        paths.extend(sorted((REPO_ROOT / ".claude" / "skills").glob("*/SKILL.md")))
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("Nhà máy", text, path)
            self.assertNotIn("nhà máy", text, path)
        guide = (REPO_ROOT / "docs" / "external-service-setup.md").read_text(encoding="utf-8")
        self.assertIn("Trợ lý", guide)
        self.assertIn("Meta Business Agent", guide)
        self.assertIn("webhook", guide)
        self.assertIn("Callback URL", guide)
        self.assertIn("Conversation routing", guide)
        self.assertIn("Meta không có bước đóng gói Trợ lý", guide)
        self.assertNotIn("/paste", guide)
        self.assertNotIn("paste.cmd", guide)
        self.assertNotIn("inbox/", guide)
        self.assertNotIn("Instagram Direct", guide)


if __name__ == "__main__":
    unittest.main()
