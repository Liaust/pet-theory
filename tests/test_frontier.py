"""Regression checks for local programme status and the print handoff."""

import base64
import hashlib
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from pet_theory import frontier, reader


def path(key, state, **updates):
    return dict(
        id=key, question=f"Question for {key}?", priority=1, status=state, **updates
    )


def programme(*paths):
    return dict(
        id="local",
        status="active",
        interest="When does a result repeat?",
        used=1,
        limit=3,
        paths=list(paths),
        history=[
            dict(time="2026-03-20T13:45:00Z", event="Opened", detail="Start small.")
        ],
    )


class Frontier(unittest.TestCase):
    def setUp(self):
        self.program = programme(
            path("A", "exhausted", evidence=["C1"], digest="revised"),
            path(
                "B",
                "candidate",
                origin="A",
                origin_digest="initial",
                coverage="Repeated twice.",
                remaining="Try more observations.",
                novelty="No match in the papers checked.",
                review="Review the calibration.",
                evidence=["C1"],
                history=[
                    dict(
                        time="2026-03-20",
                        event="Decision",
                        detail="Question the result.",
                    )
                ],
            ),
        )
        self.studies = {
            "A": {
                "claims": [dict(id="C1", text="Initial result.", limits="One sample.")],
                "artifacts": [
                    dict(id="A1", path="files/run.py", description="Calculation")
                ],
            },
            "B": {
                "claims": [dict(id="C1", text="Follow-up result.", evidence=["T1"])],
                "tests": [
                    dict(id="T1", hypothesis="It repeats.", result="Same value.")
                ],
                "paper": {"questions": ["Where is the control?"]},
            },
        }

    def test_map_and_decisions(self):
        page = frontier.render(self.program, self.studies)
        for text in (
            "1 of 3",
            "Exhausted in scope",
            "Novelty has not been established",
            "The parent study has changed",
            'href="paths/A/status.html"',
            'href="paths/A/files/run.py"',
            "One sample.",
            "Same value.",
            "Repeated twice.",
            "Try more observations.",
            "No match in the papers checked.",
            "Review the calibration.",
            "Question the result.",
            "Where is the control?",
            'datetime="2026-03-20T13:45:00Z"',
            "location.reload()",
        ):
            self.assertIn(text, page)
        targets = re.findall(r' id="([^"]+)"', page)
        self.assertEqual(len(targets), len(set(targets)))
        self.assertLessEqual(set(re.findall(r'href="#([^"]+)"', page)), set(targets))
        # Two studies can each have a C1. Changing priority must preserve old links.
        links = re.findall(r'href="#([^"]+)">\[C1\]', page)
        self.assertEqual(len(set(links)), 2)
        self.program["paths"][0]["priority"] = 2
        updated = frontier.render(self.program, self.studies)
        self.assertEqual(re.findall(r'href="#([^"]+)">\[C1\]', updated), links[::-1])

    def test_status_counts_and_empty_notebook(self):
        page = frontier.render(programme(), {})
        self.assertIn("No paths yet", page)
        states = "queued assigned review continue refuted exhausted known blocked paused candidate"
        records = [path(f"P{i}", state) for i, state in enumerate(states.split())]
        page = frontier.render(programme(*records), {})
        self.assertIn("No evidence recorded yet", page)
        for name, count in (
            ("All", 10),
            ("Open", 4),
            ("Held", 2),
            ("Closed", 3),
            ("Candidates", 1),
        ):
            self.assertIn(f"{name} <b>{count}</b>", page)
        self.assertNotIn('href="paths/', page)

    def test_offline_snapshot(self):
        page = frontier.render(self.program, self.studies, public=True)
        for key in ("A", "B"):
            self.assertIn(f'href="paths/{key}/research.json"', page)
        self.assertIn('href="paths/B/index.html"', page)
        self.assertNotIn('href="paths/A/index.html"', page)
        self.assertNotIn("status.html", page)
        self.assertNotIn("private/", page)
        self.assertNotIn("reload(", page)
        self.assertNotRegex(page, r'(src|url\()=?["\']?https?:')
        self.assertIn("SIL OPEN FONT LICENSE", page)
        script = re.search(r"<script>(.*?)</script>", page, re.S).group(1)
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}'", page)

    def test_escaped_text_and_local_links(self):
        payload = '</title><script>alert("fail")</script><img src=x>'
        self.program["interest"] = payload
        self.program["paths"][0]["review"] = payload
        self.studies["B"]["claims"][0]["text"] = payload
        self.studies["A"]["artifacts"][0]["path"] = "files/../private/secret"
        self.studies["../secret"] = self.studies["B"]
        self.program["paths"].append(path("../secret", "queued"))
        page = frontier.render(self.program, self.studies, public=True)
        self.assertNotIn(payload, page)
        self.assertIn("&lt;script&gt;alert", page)
        self.assertNotRegex(page, r'href="[^"]*(?:\.\./|private/)')
        self.assertEqual(page.count("<script>"), 1)

    @unittest.skipUnless(
        reader.browser_path() and shutil.which("pdftotext") and shutil.which("pdfinfo"),
        "Needs a Chromium browser and PDF tools",
    )
    def test_print_all_paths_without_disclosing_machine_paths(self):
        with tempfile.TemporaryDirectory() as work:
            index = Path(work) / "index.html"
            index.write_text(frontier.render(self.program, self.studies, public=True))
            reader._pdf(index)
            pdf = index.with_name("paper.pdf")
            text = subprocess.check_output(
                ["pdftotext", pdf, "-"], text=True, timeout=15
            )
            for phrase in ("Initial result.", "Follow-up result.", "files/run.py"):
                self.assertIn(phrase, text)
            urls = subprocess.check_output(
                ["pdfinfo", "-url", pdf], text=True, timeout=15
            )
            self.assertNotIn("file:", urls)
