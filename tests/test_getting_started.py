from __future__ import annotations

import json
import os
import tempfile
import unittest
import zipfile
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from factory import assistant, connections, learning, outward, shortcut
from factory.audit import read_events
from factory.documents import DocumentError, read_document
from factory.folders import FolderError, allow_folder, allowed_folders, check_allowed, scan
from factory.guide import Terminal, run_guide
from factory.init import ensure_local_skeleton
from factory.knowledge import facts_blob
from factory.paths import GUIDELINES_FILE, LEARNING, REPO_ROOT, WORK
from factory.setup import load_profile, render_steps, save_profile, skip, steps
from factory.state import load_state

WORD = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
SHEET = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
MCP_LIST = """Checking MCP server health…

claude.ai Gmail: https://gmailmcp.googleapis.com/mcp/v1 - ✔ Connected
claude.ai Google Drive: https://drivemcp.googleapis.com/mcp/v1 - ! Needs authentication
my server: npx something --flag - ✘ Failed to connect
"""


class Rooted(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name).resolve()
        self.root = self.base / "app"
        self.docs = self.base / "docs"
        self.root.mkdir()
        self.docs.mkdir()
        ensure_local_skeleton(self.root)

    def allow_actions(self) -> None:
        (self.root / "state" / "kill_switch").write_text("off\n", encoding="utf-8")


class FolderTests(Rooted):
    def test_only_chosen_folders_can_be_read(self) -> None:
        inside, outside = self.docs / "a.txt", self.base / "b.txt"
        for path in (inside, outside):
            path.write_text("x", encoding="utf-8")
        allow_folder(self.root, str(self.docs))
        self.assertEqual(check_allowed(self.root, inside), inside)
        for path in (outside, self.docs / ".." / "b.txt"):
            with self.assertRaises(FolderError):
                check_allowed(self.root, path)

    def test_a_whole_drive_or_home_is_refused(self) -> None:
        for folder in (self.docs.anchor, str(Path.home()), str(self.base / "missing"), "relative"):
            with self.subTest(folder=folder), self.assertRaises(FolderError):
                allow_folder(self.root, folder)
        self.assertEqual(allowed_folders(self.root), [])

    def test_private_names_are_neither_listed_nor_read(self) -> None:
        names = ("Mật khẩu ngân hàng.txt", "bang_luong.xlsx", "CCCD-scan.pdf")
        for name in (*names, "Quy trình.txt"):
            (self.docs / name).write_text("x", encoding="utf-8")
        found = scan(self.docs)
        self.assertEqual([Path(one["path"]).name for one in found["newest"]], ["Quy trình.txt"])
        self.assertEqual(found["private_skipped"], len(names))
        allow_folder(self.root, str(self.docs))
        with self.assertRaises(FolderError):
            check_allowed(self.root, self.docs / names[0])

    def test_scan_skips_source_code_and_finds_words_without_accents(self) -> None:
        (self.docs / "code" / ".git").mkdir(parents=True)
        (self.docs / "code" / "readme.md").write_text("x", encoding="utf-8")
        (self.docs / "Báo giá.txt").write_text("x", encoding="utf-8")
        (self.docs / "Khác.txt").write_text("x", encoding="utf-8")
        self.assertEqual(scan(self.docs)["documents"], 2)
        self.assertEqual(scan(self.docs, words="bao gia")["documents"], 1)


class DocumentTests(Rooted):
    def _zip(self, name: str, parts: dict[str, str]) -> Path:
        path = self.docs / name
        with zipfile.ZipFile(path, "w") as archive:
            for part, text in parts.items():
                archive.writestr(part, text)
        return path

    def test_word_keeps_paragraphs_and_table_rows(self) -> None:
        cell = "<w:tc><w:p><w:r><w:t>{}</w:t></w:r></w:p></w:tc>"
        path = self._zip("a.docx", {"word/document.xml": (
            f"<w:document {WORD}><w:body><w:p><w:r><w:t>Quy </w:t></w:r><w:r><w:t>trình</w:t></w:r></w:p>"
            f"<w:tbl><w:tr>{cell.format('Lớp')}{cell.format('Phí')}</w:tr></w:tbl></w:body></w:document>"
        )})
        self.assertEqual(read_document(path), "Quy trình\nLớp | Phí")

    def test_excel_uses_sheet_names_and_shared_text(self) -> None:
        path = self._zip("a.xlsx", {
            "xl/workbook.xml": f'<workbook {SHEET}><sheets><sheet name="Tháng 12"/></sheets></workbook>',
            "xl/sharedStrings.xml": f"<sst {SHEET}><si><t>Mầm</t></si></sst>",
            "xl/worksheets/sheet1.xml": f'<worksheet {SHEET}><sheetData><row><c t="s"><v>0</v></c><c><v>17</v></c></row></sheetData></worksheet>',
        })
        self.assertEqual(read_document(path), "[Trang tính Tháng 12]\nMầm | 17")

    def test_unreadable_files_give_a_reason(self) -> None:
        broken = self.docs / "b.docx"
        broken.write_bytes(b"not a zip")
        trap = self._zip("c.docx", {"word/document.xml": '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>'})
        for path in (broken, trap, self.docs / "d.pdf", self.docs / "e.doc", self.docs / "gone.docx"):
            with self.subTest(path=path.name), self.assertRaises(DocumentError):
                read_document(path)

    def test_old_vietnamese_text_files(self) -> None:
        path = self.docs / "a.txt"
        path.write_bytes("Giờ làm việc".encode("utf-16"))
        self.assertEqual(read_document(path), "Giờ làm việc")


class LearningTests(Rooted):
    def fill(self, **lines: str) -> Path:
        folder = learning.begin(self.root)
        for key, area in learning.AREAS.items():
            facts = "".join(f"- Điều {number} [nguồn: chủ]\n" for number in range(area.needed))
            (folder / f"{key}.md").write_text(lines.get(key, facts), encoding="utf-8")
        (folder / "guidelines.md").write_text("# Cách làm việc\n", encoding="utf-8")
        (folder / "rehearsal.md").write_text(lines.get("rehearsal", "- Đạt: a\n- Đạt: b\n- Đạt: c\n"), encoding="utf-8")
        return folder

    def test_new_owner_starts_with_nothing_known(self) -> None:
        self.assertFalse((self.root / "knowledge" / "prices.md").exists())
        found = learning.coverage(learning.begin(self.root))
        self.assertTrue(found.empty)
        self.assertIn("chưa đủ hiểu biết", learning.render_coverage(found))

    def test_enough_needs_facts_and_successful_trials(self) -> None:
        self.assertTrue(learning.coverage(self.fill()).ready)
        web = "- Luật mới [nguồn: https://example.com/a]\n" * 5
        for change in (
            {"rehearsal": "- Đạt: a\n- Đạt: b\n"},
            {"rehearsal": "- Đạt: a\n- Đạt: b\n- Chưa đạt: c\n"},
            {"rules": "- Chưa rõ: ai duyệt?\n- Một điều [nguồn: chủ]\n"},
            {"process": web},
        ):
            with self.subTest(change=change):
                self.assertFalse(learning.coverage(self.fill(**change)).ready)

    def test_small_questions_do_not_hold_the_owner_back(self) -> None:
        found = learning.coverage(self.fill(rules="- Một điều [nguồn: chủ]\n- Hỏi sau: ngày nghỉ thì sao?\n"))
        self.assertTrue(found.ready)
        self.assertIn("ngày nghỉ thì sao?", learning.render_coverage(found))

    def test_facts_without_a_real_source_are_not_saved(self) -> None:
        for line in ("- Giá 5 triệu\n", "- Giá 5 triệu [nguồn: C:\\khong co\\a.docx]\n"):
            with self.subTest(line=line):
                self.fill(offers=line)
                with self.assertRaises(ValueError):
                    learning.accept(self.root)
        self.assertFalse((self.root / WORK).exists())

    def test_accept_replaces_what_the_assistant_uses(self) -> None:
        self.fill()
        self.assertTrue(learning.accept(self.root).ready)
        self.assertFalse((self.root / LEARNING).exists())
        self.assertTrue((self.root / GUIDELINES_FILE).is_file())
        self.assertIn("Điều 1", (learning.begin(self.root) / "business.md").read_text(encoding="utf-8"))

    def test_web_prices_are_not_the_owners_prices(self) -> None:
        work = self.root / WORK
        work.mkdir(parents=True)
        (work / "offers.md").write_text("- Giá 100.000 đồng [nguồn: chủ]\n- Giá 900.000 đồng [nguồn: https://a.vn]\n", encoding="utf-8")
        self.assertIn("100.000", facts_blob(self.root))
        self.assertNotIn("900.000", facts_blob(self.root))

    def test_instructions_load_every_area(self) -> None:
        text = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for relative in (GUIDELINES_FILE, *(f"{WORK}/{key}.md" for key in learning.AREAS)):
            self.assertIn(f"@{relative}\n", text)


class OutwardTests(Rooted):
    def decide(self, tool: str, **given) -> str | None:
        answer = outward.decide(self.root, {"tool_name": tool, "tool_input": given})
        return answer and answer["permissionDecision"]

    def test_reads_pass_and_actions_ask_whatever_the_connection_is_called(self) -> None:
        self.allow_actions()
        for server in ("claude_ai_Gmail", "1a59c906-04da-521d-bda7", "gmail"):
            for tool in ("search_threads", "get_thread", "list_labels", "searchThreads"):
                self.assertIsNone(self.decide(f"mcp__{server}__{tool}"), tool)
            self.assertIsNone(self.decide(f"mcp__{server}__notion-get-self"))
            self.assertEqual(self.decide(f"mcp__{server}__notion-create-pages"), "ask")
            for tool in ("delete_search", "notion", "send_message", "reply", "forward", "trash_thread", "create_filter", "something_new", "getaway"):
                self.assertEqual(self.decide(f"mcp__{server}__{tool}"), "ask", tool)

    def test_the_question_names_every_recipient(self) -> None:
        self.allow_actions()
        call = {"tool_name": "mcp__claude_ai_Gmail__send_message", "tool_input": {"to": ["a@b.vn"], "bcc": "c@d.vn"}}
        reason = outward.decide(self.root, call)["permissionDecisionReason"]
        self.assertIn("a@b.vn, c@d.vn", reason)

    def test_kill_switch_and_unreadable_calls_block(self) -> None:
        self.assertEqual(self.decide("mcp__claude_ai_Gmail__send_message"), "deny")
        self.assertIsNone(self.decide("mcp__claude_ai_Gmail__search_threads"))
        self.allow_actions()
        for call in (None, [], {}, {"tool_name": "Bash"}):
            self.assertEqual(outward.decide(self.root, call)["permissionDecision"], "deny")

    def test_done_actions_are_logged_without_the_address(self) -> None:
        for tool in ("send_message", "get_thread"):
            outward.record(self.root, {"tool_name": f"mcp__claude_ai_Gmail__{tool}", "tool_input": {"to": ["a@b.vn"]}})
        events = read_events(self.root)
        self.assertEqual([one["tool"] for one in events], ["send_message"])
        self.assertNotIn("a@b.vn", json.dumps(events))

    def test_every_connected_tool_goes_through_the_hook(self) -> None:
        settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        hook = settings["hooks"]["PreToolUse"][0]
        self.assertEqual(hook["matcher"], "^mcp__.*")
        self.assertEqual(hook["hooks"][0]["onFailure"], "block")
        for rule in settings["permissions"]["allow"]:
            for command in ("allow-folder", "learn accept", "connect", "kill-switch"):
                self.assertNotIn(f" {command}", rule)


class ConnectionTests(unittest.TestCase):
    def test_states_come_from_the_real_list_format(self) -> None:
        found = connections.parse_list(MCP_LIST)
        self.assertEqual([one["state"] for one in found], ["connected", "needs_sign_in", "error"])
        self.assertEqual(connections.service_state("gmail", found), "connected")
        self.assertEqual(connections.service_state("google-drive", found), "needs_sign_in")
        self.assertEqual(connections.service_state("meta-ads", found), "not_connected")
        self.assertEqual(connections.service_state("gmail", None), "unknown")

    def test_connect_uses_the_direct_page_when_claude_code_has_it(self) -> None:
        for version, direct in (((2, 1, 330), True), ((2, 1, 326), False)):
            with self.subTest(version=version), mock.patch.object(connections, "claude_version", return_value=version), \
                 mock.patch.object(connections, "_claude", return_value=SimpleNamespace(returncode=0, stdout="mở trang", stderr="")) as run, \
                 mock.patch("webbrowser.open") as browser:
                text = connections.connect("gmail")
                self.assertEqual(run.called, direct)
                self.assertEqual(browser.called, not direct)
                self.assertIn("mở trang" if direct else connections.CONNECTORS_PAGE, text)

    def test_unsafe_addresses_are_refused(self) -> None:
        for url in ("http://a.vn/mcp", "https://a.vn/mcp?token=1", "https://user:pw@a.vn", "https://a.vn/ --x"):
            with self.subTest(url=url), self.assertRaises(connections.ConnectionProblem):
                connections.connect("la", url)


class StepTests(Rooted):
    def steps(self, listing: str = MCP_LIST, signed: bool = True) -> dict:
        with mock.patch.object(connections, "claude_version", return_value=(2, 1, 340)), \
             mock.patch.object(connections, "signed_in", return_value=signed), \
             mock.patch.object(connections, "list_connections", return_value=connections.parse_list(listing)), \
             mock.patch.dict("os.environ", clear=False) as env:
            env.pop("ANTHROPIC_API_KEY", None)
            self.found = steps(self.root)
        return {one.key: one.state for one in self.found}

    def test_one_next_step_until_everything_is_done(self) -> None:
        self.assertEqual(self.steps("")["profile"], "todo")
        self.assertIn("Bước tiếp theo: Giới thiệu về bạn", render_steps(self.found))
        save_profile(self.root, name="Mai", work="Kế toán")
        allow_folder(self.root, str(self.docs))
        self.assertEqual(self.steps("")["gmail"], "todo")
        skip(self.root, "gmail")
        self.assertIn("Bước tiếp theo: Tìm hiểu công việc", render_steps(self.steps("") and self.found))
        LearningTests.fill(self)
        learning.accept(self.root)
        self.allow_actions()
        self.assertEqual(set(self.steps("").values()), {"done", "skipped", "optional"})
        self.assertIn("Mọi thứ đã sẵn sàng", render_steps(self.found))

    def test_a_broken_connection_is_not_optional(self) -> None:
        self.assertEqual(self.steps()["google-drive"], "todo")
        self.assertEqual(self.steps(signed=False)["claude"], "todo")

    def test_secrets_are_not_saved(self) -> None:
        with self.assertRaises(ValueError):
            save_profile(self.root, work="password 123")
        self.assertEqual(load_profile(self.root), {})


class GuideTests(Rooted):
    def guide(self, answers: str, version=(2, 1, 340), signed=True) -> tuple[int, str, list]:
        ran: list = []
        self.links: list = []
        out = StringIO()
        term = Terminal(StringIO(answers), out, lambda command, **_: ran.append(command) or SimpleNamespace(returncode=0))
        with mock.patch.object(connections, "claude_version", return_value=version), \
             mock.patch.object(connections, "signed_in", return_value=signed), \
             mock.patch("factory.guide.usual_folders", return_value=[self.docs]), \
             mock.patch("factory.guide.machine_kind", return_value="windows"), \
             mock.patch.object(assistant, "has_links", return_value=False), \
             mock.patch.object(assistant, "set_links", side_effect=lambda _root, kind, on: self.links.append(kind)), \
             mock.patch.object(assistant, "_background", side_effect=assistant.AssistantError):
            return run_guide(self.root, term), out.getvalue(), ran

    def test_a_new_owner_ends_up_in_the_assistant(self) -> None:
        code, _text, ran = self.guide("chị Mai\nKế toán\n1\ny\ny\n\n")
        self.assertEqual((code, ran[-1][1:]), (0, ["/setup"]))
        self.assertEqual(load_profile(self.root), {"name": "chị Mai", "work": "Kế toán"})
        self.assertEqual(allowed_folders(self.root), [self.docs])
        self.assertFalse(load_state(self.root).kill_switch_on)
        self.assertEqual(self.links, ["icon"])

    def test_pressing_enter_grants_nothing(self) -> None:
        self.guide("\n" * 6)
        self.assertEqual(allowed_folders(self.root), [])
        self.assertTrue(load_state(self.root).kill_switch_on)
        self.assertEqual(self.links, [])

    def test_old_version_and_missing_sign_in_are_handled_first(self) -> None:
        code, text, ran = self.guide("y\n", version=(2, 1, 326), signed=False)
        self.assertEqual([one[1:] for one in ran], [["update"], ["auth", "login"]])
        self.assertEqual(code, 2)
        self.assertNotIn("Bước 2/5", text)



class AssistantTests(Rooted):
    """A stand-in for `claude agents`, `--bg`, `attach` and `stop`, shaped like the real output."""

    def setUp(self) -> None:
        super().setUp()
        self.sessions = [{"id": "other", "kind": "background", "state": "done"}, {"pid": 1, "kind": "interactive"}]
        self.ran: list = []
        self.out = StringIO()
        for patch in (
            mock.patch.object(connections, "_claude", side_effect=self.claude),
            mock.patch.object(assistant.shutil, "which", return_value="claude"),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def claude(self, *args: str, **_) -> SimpleNamespace:
        if args[0] == "stop":
            next(one for one in self.sessions if one.get("id") == args[1])["state"] = "stopped"
        return SimpleNamespace(returncode=0, stdout=json.dumps(self.sessions), stderr="")

    def run_program(self, command: list, **_) -> SimpleNamespace:
        self.ran.append(command[1:])
        if "--bg" in command:
            self.sessions.append({"id": f"new{len(self.sessions)}", "kind": "background", "state": "done"})
        return SimpleNamespace(returncode=0)

    def open(self, **options) -> int:
        self.ran.clear()
        return assistant.open_window(self.root, Terminal(StringIO(), self.out, self.run_program), **options)

    def test_opening_again_returns_to_the_same_conversation(self) -> None:
        self.open(prompt="/setup")
        self.assertEqual(self.ran, [["--bg", "--name", "Trợ lý", "/setup"], ["attach", "new2"]])
        self.open()
        self.assertEqual(self.ran, [["attach", "new2"]])
        self.assertTrue(assistant.stop(self.root))
        self.assertFalse(assistant.stop(self.root))
        self.open()
        self.assertEqual(self.ran, [["attach", "new2"]])

    def test_a_new_conversation_leaves_other_sessions_alone(self) -> None:
        self.open()
        self.open(new=True)
        self.assertEqual(self.ran[-1], ["attach", "new3"])
        self.assertEqual([one.get("state") for one in self.sessions], ["done", None, "stopped", "done"])

    def test_a_failed_start_is_reported(self) -> None:
        with mock.patch.object(self, "run_program", return_value=SimpleNamespace(returncode=1)):
            self.assertEqual(self.open(), 2)
        self.assertIn("Chưa khởi động được", self.out.getvalue())

    def test_background_work_is_saved_in_this_folder(self) -> None:
        settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["worktree"]["bgIsolation"], "none")

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_icon_works_in_a_vietnamese_folder(self) -> None:
        link = self.base / "Màn hình của Dương" / "Trợ lý.lnk"
        target = self.root / "tro-ly.cmd"
        target.write_text("", encoding="utf-8")
        shortcut.make_shortcut(link, target)
        self.assertIn("tro-ly.cmd".encode("utf-16-le"), link.read_bytes())


if __name__ == "__main__":
    unittest.main()
