"""Release reader checks. All generated files go in disposable directories."""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pet_theory.reader import render


class Reader(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="reader test ")
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.pack = {
            "id": "test-run",
            "version": "1.0",
            "question": "Can the estimate be reproduced?",
            "paper": {
                "title": "A test of replication",
                "abstract": "We repeated it [S1, T1].",
                "authors": ["Example"],
                "sections": [
                    {"title": "Method", "body": "See [C1].\n\nA second paragraph."}
                ],
                "limitations": ["One observation."],
                "questions": ["Does it hold twice?"],
            },
            "claims": [
                dict(
                    id="C1",
                    text="Reproduced.",
                    limits="Once.",
                    status="observed",
                    evidence=["T1"],
                )
            ],
            "sources": [
                dict(
                    id="S1",
                    title="Example",
                    url="https://example.org/study?a=1&b=2",
                    locator="Table 1",
                    note="See row two.",
                    sha256="a" * 64,
                )
            ],
            "tests": [
                dict(
                    id="T1",
                    hypothesis="It repeats.",
                    method="Calculate.",
                    status="ran",
                    result="Agrees.",
                    command="python3 repeat.py",
                    evidence=["A1"],
                )
            ],
            "artifacts": [
                dict(
                    id="A1",
                    path="files/repeat.py",
                    description="Calculation",
                    sha256="b" * 64,
                )
            ],
            "history": [
                dict(
                    time="2026-03-20T13:45:00Z", event="Result", detail="Observed [T1]"
                )
            ],
            "links": [
                {"from": "C1", "relation": "rests on", "to": "T1", "note": "Recorded."}
            ],
            "parent": dict(
                id="baseline", sha256="c" * 64, question="Original question?"
            ),
            "rights": "Available for reuse.",
            "omissions": ["Dataset excluded."],
        }

    def html(self, pdf=False):
        render(self.pack, self.out, pdf=pdf)
        return (self.out / "index.html").read_text(encoding="utf-8")

    def test_offline_links_and_provenance(self):
        page = self.html()
        targets = re.findall(r' id="([^"]+)"', page)
        self.assertEqual(len(targets), len(set(targets)))
        self.assertLessEqual(set(re.findall(r'href="#([^"]+)"', page)), set(targets))
        for key in ["S1", "T1", "C1", "A1"]:
            self.assertIn(f'href="#record-{key}"', page)
        for text in [
            'href="research-pack.json"',
            'href="files/repeat.py"',
            "a=1&amp;b=2",
            "Continued from baseline",
            "Dataset excluded.",
            "Available for reuse.",
            "Does it hold twice?",
            "python3 repeat.py",
            "rests on",
            "a" * 64,
        ]:
            self.assertIn(text, page)
        self.assertNotIn('href="paper.pdf"', page)
        self.assertNotRegex(page, r'(src|url\()=?["\']?https?:')
        self.assertFalse((self.out / "paper.pdf").exists())

    def test_cover_depends_on_metadata_and_is_repeatable(self):
        def cover():
            return re.search(r"<svg .*?</svg>", self.html(), re.DOTALL).group()

        original = cover()
        self.assertEqual(original, cover())
        self.pack["id"] = "another-study"
        self.assertNotEqual(original, cover())
        self.pack["question"] = "How often does it rain?"
        self.assertNotEqual(original, cover())

    def test_untrusted_markup_and_urls(self):
        injection = '</title><script>alert("fail")</script><img src=x>'
        self.pack["paper"]["title"] = injection
        self.pack["paper"]["questions"].append("</pre>" + injection)
        self.pack["sources"][0]["note"] = injection
        self.pack["artifacts"][0]["path"] = "files/../secret"
        for url in [
            "javascript:alert(1)",
            "//example.org",
            "file:///etc/hosts",
            "https://good.org@evil.org",
            "https://[bad",
            "data:text/html,test",
        ]:
            with self.subTest(url=url):
                self.pack["sources"][0]["url"] = url
                page = self.html()
                self.assertIn("&lt;script&gt;alert", page)
                self.assertNotIn(injection, page)
                self.assertNotIn('href="files/../secret"', page)
                self.assertNotIn(f'href="{url}"', page)

    def test_no_browser(self):
        with patch("pet_theory.reader.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "--no-pdf"):
                self.html(pdf=True)
            self.html()

    @unittest.skipUnless(
        shutil.which("chromium") and shutil.which("pdftotext"),
        "Chromium and pdftotext needed for the print integration check",
    )
    def test_printed_paper(self):
        self.assertIn('href="paper.pdf"', self.html(pdf=True))
        pdf = self.out / "paper.pdf"
        text = subprocess.check_output(
            ["pdftotext", str(pdf), "-"], text=True, timeout=15
        )
        for phrase in ["A test of replication", "Table 1", "[T1]", "files/repeat.py"]:
            self.assertIn(phrase, text)
        self.assertNotIn("Copy prompt", text)
        self.assertNotIn(str(self.out), text)
        if shutil.which("pdfinfo"):
            links = subprocess.check_output(
                ["pdfinfo", "-url", str(pdf)], text=True, timeout=15
            )
            self.assertIn(self.pack["sources"][0]["url"], links)
            self.assertNotIn("file:", links)
