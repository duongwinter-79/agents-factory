from __future__ import annotations

import unittest

from factory.doctor import render_doctor, run_doctor
from factory.install import (
    doctor_command,
    render_missing_runtime,
    runtime_install_command,
    setup_command,
)
from factory.paths import REPO_ROOT
from factory.setup import render_setup_status, setup_status


class InstallCommandTests(unittest.TestCase):
    def test_windows_prefers_winget(self) -> None:
        self.assertEqual(
            runtime_install_command("windows"),
            "winget install --id Python.Python.3.12 -e",
        )
        self.assertEqual(setup_command("windows"), "setup.cmd")
        self.assertEqual(doctor_command("windows"), "doctor.cmd")

    def test_macos_prefers_brew(self) -> None:
        self.assertEqual(runtime_install_command("macos"), "brew install python")
        self.assertEqual(setup_command("macos"), "./setup")
        self.assertEqual(doctor_command("macos"), "./doctor")

    def test_missing_runtime_text_has_no_download_page(self) -> None:
        text = render_missing_runtime("windows")
        self.assertIn("winget install --id Python.Python.3.12 -e", text)
        self.assertNotIn("python.org", text)
        self.assertNotIn("http", text)

    def test_setup_and_doctor_scripts_exist(self) -> None:
        for name in ("setup", "setup.cmd", "doctor", "doctor.cmd", "paste", "paste.cmd", "ads-csv", "ads-csv.cmd"):
            self.assertTrue((REPO_ROOT / name).is_file(), name)

    def test_setup_status_names_terminal_setup_command(self) -> None:
        text = render_setup_status(setup_status(REPO_ROOT))
        self.assertTrue("setup.cmd" in text or "./setup" in text)
        self.assertNotIn("python.org", text)

    def test_doctor_report_can_name_install_command(self) -> None:
        report = run_doctor(REPO_ROOT)
        text = render_doctor(report)
        self.assertIn("Bộ chạy nội bộ", text)
        if not report.get("runtime_ok"):
            self.assertIn(report.get("runtime_install_command"), text)


if __name__ == "__main__":
    unittest.main()
