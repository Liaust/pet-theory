"""Drive the same review path through numbered input and a real terminal."""

from copy import deepcopy
from io import StringIO
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import termios
import unittest
from unittest.mock import patch

from pet_theory import onboarding, setup, wizard


class WizardTest(unittest.TestCase):
    def setUp(self):
        self.defaults = dict(setup.defaults(), hosts=["codex"])
        self.original = deepcopy(self.defaults)
        self.output = StringIO()

    def collect(self, *answers, installed=False, width=80):
        stream = StringIO("".join(answer + "\n" for answer in answers))
        with (
            patch("sys.stdin", stream),
            patch("sys.stdout", self.output),
            patch.dict(os.environ, {"COLUMNS": str(width)}),
        ):
            result = wizard.collect(self.defaults, installed=installed)
        self.assertEqual(self.original, self.defaults)
        self.assertEqual(result, setup.validate(result))
        self.assertNotIn("\033", self.output.getvalue())
        return result

    def test_quick_start_defers_topic_and_grants_nothing(self):
        result = self.collect("", "", "", "y")
        self.assertEqual(self.original, result)
        self.assertIsNot(
            self.defaults["profile"]["options"], result["profile"]["options"]
        )
        screen = self.output.getvalue()
        self.assertIn("Reviewer 2", screen)
        self.assertIn("Review your lab", screen)
        self.assertIn("Ask in conversation", screen)
        self.assertIn("All access off", screen)

    def test_no_confirmation_no_result(self):
        for answers in [
            (),
            ("q",),
            ("", ":q"),
            ("", "", ""),
            ("", "", "", ""),
            ("", "", "", "4", "1", "q"),
        ]:
            with self.subTest(answers=answers), self.assertRaises(KeyboardInterrupt):
                self.collect(*answers)
            self.assertEqual(self.original, self.defaults)

    def test_installed_narrow_terminal_and_backtracking(self):
        result = self.collect(
            "Study crows",
            "b",
            "What time do crows wake?",
            "4",
            "b",
            "3",
            "8",
            "../birds",
            "birds-2",
            "y",
            installed=True,
            width=32,
        )
        self.assertEqual(result["interest"], "What time do crows wake?")
        self.assertEqual(result["programme"], "birds-2")
        self.assertEqual(result["profile"]["objective"], "answer")
        screen = self.output.getvalue()
        self.assertNotIn("Claude Code", screen)
        self.assertLessEqual(max(map(len, screen.splitlines())), 32)

    def test_preferences_do_not_imply_permissions(self):
        habits = ("3", "1", "2", "3", "4", "5", "6", "")
        reminder = ("4", "4", "2", "")
        reading = ("6", "1", "2", "2", "2", "2", "")
        result = self.collect(
            "2", "I like crows", "4", *habits, *reminder, *reading, "y"
        )
        self.assertEqual(result["hosts"], ["claude"])
        self.assertEqual(
            result["profile"],
            dict(
                onboarding.TEMPLATE,
                options=list(onboarding.OPTIONS),
                objective="discover",
                institution_hint=True,
                mapping="focused",
                max_papers=2,
                output="preprint",
            ),
        )
        screen = " ".join(self.output.getvalue().split())
        for phrase in (
            "Forced Novelty",
            "negative report",
            "need delegation",
            "more tokens",
            "LaTeX",
        ):
            self.assertIn(phrase, screen)

    def test_limits_and_explicit_grants(self):
        sources = ("4", "1", "2", "-1", "5", "3", "4", "4", "b")
        work = ("5", "1", "0", "7", "2", "3", "2", "4", "3", "8", "")
        roles = ("7", "1", "3", "4", "invalid/model", "gpt-5", "4", "")
        result = self.collect("3", "Crows", "2", *sources, *work, *roles, "y")
        self.assertEqual(result["hosts"], ["codex", "claude"])
        self.assertEqual(result["limit"], 7)
        self.assertEqual(
            result["profile"],
            dict(
                onboarding.TEMPLATE,
                objective="test",
                search=True,
                downloads=True,
                max_pdfs=5,
                zotero=True,
                institution=True,
                institution_hint=True,
                browser="selected",
                code=True,
                delegate=True,
                max_workers=2,
                drive=True,
                autonomy="bounded",
                max_turns=8,
                preset="frontier",
                roles={"critic": dict(model="gpt-5", effort="high")},
            ),
        )
        review = " ".join(self.output.getvalue().split("Review your lab")[-1].split())
        for phrase in (
            "public search",
            "5 private PDFs",
            "Zotero",
            "selected browser",
            "inspected tests",
            "2 workers",
            "8 turns",
            "gpt-5/high",
        ):
            self.assertIn(phrase, review)

    def test_back_cancels_pending_grant_and_zero_revokes(self):
        copies = ("4", "2", "4", "2", "0", "")
        work = ("5", "3", "1", "3", "0", "4", "3", ":b", "")
        mapping = ("6", "1", "3", "4", "1", "1", "")
        result = self.collect("", "", "", *copies, *work, *mapping, "y")
        self.assertEqual(result, self.defaults)


class TerminalTest(unittest.TestCase):
    def start(self, **env):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.master, self.slave = os.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, self.slave)
        self.original = termios.tcgetattr(self.slave)
        settings = dict(os.environ, TERM="xterm-256color", COLUMNS="80", LINES="24")
        settings.pop("NO_COLOR", None)
        root = Path(__file__).resolve().parents[1]
        script = """
import sys
sys.path.insert(0,sys.argv[1])
from pet_theory import setup, wizard
try:
    result = wizard.collect(dict(setup.defaults(), hosts=['codex']))
except KeyboardInterrupt:
    print("CANCELLED")
else:
    print("ACCEPTED", result["hosts"], result["interest"], result["profile"]["objective"])
"""
        self.child = subprocess.Popen(
            [sys.executable, "-IB", "-c", script, str(root)],
            cwd=temp.name,
            env={**settings, **env},
            stdin=self.slave,
            stdout=self.slave,
            stderr=self.slave,
        )
        self.addCleanup(self.child.wait, timeout=5)
        self.addCleanup(self.child.kill)

    def read_through(self, marker):
        out = b""
        while marker not in out:
            if not select.select([self.master], [], [], 5)[0]:
                self.fail(f"Missing {marker!r} in {out!r}")
            out += os.read(self.master, 8192)
        return out

    def test_arrows_numbers_and_review(self):
        self.start()
        self.assertIn(b"\033[", self.read_through(b"q quit"))
        os.write(self.master, b"\033[B")
        self.assertIn(b"> 2  Claude Code", self.read_through(b"q quit"))
        os.write(self.master, b"\r")
        self.read_through(b":q quit")
        os.write(self.master, b"Crows\r")
        self.read_through(b"q quit")
        os.write(self.master, b"4")
        self.assertIn(b"Confirm setup", self.read_through(b"q quit"))
        os.write(self.master, b"y")
        self.read_through(b"ACCEPTED ['claude'] Crows discover")
        self.assertEqual(self.child.wait(timeout=5), 0)
        self.assertEqual(termios.tcgetattr(self.slave), self.original)

    def test_queued_input_crosses_line_and_single_key_prompts(self):
        self.start()
        self.read_through(b"q quit")
        os.write(self.master, b"2Crows\r4y")
        self.read_through(b"ACCEPTED ['claude'] Crows discover")
        self.assertEqual(self.child.wait(timeout=5), 0)

    def test_interrupt_restores_line_editing(self):
        self.start()
        self.read_through(b"q quit")
        self.child.send_signal(signal.SIGINT)
        self.read_through(b"CANCELLED")
        self.assertEqual(self.child.wait(timeout=5), 0)
        self.assertEqual(termios.tcgetattr(self.slave), self.original)

    def test_plain_modes_on_tty(self):
        for env in ({"NO_COLOR": ""}, {"TERM": "dumb"}, {"COLUMNS": "32"}):
            with self.subTest(env=env):
                self.start(**env)
                self.assertNotIn(b"\033", self.read_through(b"q quit"))
                os.write(self.master, b"q\r")
                self.read_through(b"CANCELLED")
                self.assertEqual(self.child.wait(timeout=5), 0)
