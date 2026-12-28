"""The public page works from static files, including without JavaScript."""

import json
from pathlib import Path
import re
import unittest


SITE = Path(__file__).resolve().parents[1] / "site"
REPO = "https://github.com/Liaust/pet-theory"


class Showcase(unittest.TestCase):
    def setUp(self):
        self.html = (SITE / "index.html").read_text(encoding="utf-8")
        self.links = set(re.findall(r'href="([^"]+)"', self.html))

    def test_setup_belongs_in_the_agent(self):
        self.assertIn("#start", self.links)
        self.assertIn(REPO, self.links)
        self.assertIn(f"{REPO}/blob/main/SETUP.md", self.links)
        self.assertNotRegex(self.html, r"<(?:form|textarea|select)\b|data-copy")
        for control in re.findall(r"<input\b[^>]*>", self.html):
            self.assertIn('type="radio"', control)
            self.assertIn('name="measure"', control)

    def test_only_the_literal_installer_can_be_copied(self):
        # The public site never assembles a brief or reads a visitor's clipboard.
        script = (SITE / "site.js").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r'<code id="install-command">([^<]+)</code>', self.html),
            ["npx github:Liaust/pet-theory"],
        )
        self.assertIn('copy.addEventListener("click"', script)
        self.assertIn(
            'const command = document.getElementById("install-command")', script
        )
        self.assertEqual(
            re.findall(r"navigator\.clipboard\.(\w+)\(([^)]*)\)", script),
            [("writeText", "command.textContent")],
        )
        self.assertNotRegex(script, r"clipboard.*read(?:Text)?\(")

    def test_public_examples_and_local_links(self):
        for pack in ("study", "challenge"):
            self.assertIn(f"./{pack}/index.html", self.links)
            self.assertIn(f"./{pack}/paper.pdf", self.links)
            self.assertIn(f"./{pack}.zip", self.links)
        for link in self.links | set(re.findall(r'src="([^"]+)"', self.html)):
            if link.startswith("https://"):
                continue
            with self.subTest(link=link):
                path, _, fragment = link.partition("#")
                file = SITE / (path or "index.html")
                self.assertTrue(file.is_file())
                if fragment:
                    self.assertIn(f'id="{fragment}"', file.read_text(encoding="utf-8"))

    def test_charts_match_the_published_calculations(self):
        for pack, field, unit in (
            ("study", "mean_mm_day", "mm"),
            ("challenge", "mean", "min"),
        ):
            with self.subTest(pack=pack):
                page = next(
                    fig
                    for fig in re.findall(r"<figure\b.*?</figure>", self.html, re.S)
                    if f"./{pack}/files/result-" in fig
                )
                output = re.search(r'href="([^"]+result-[^"]+\.txt)"', page)[1]
                result = json.loads((SITE / output).read_text(encoding="utf-8"))
                means = [result[day][field] for day in ("weekend", "weekday")]
                self.assertEqual(
                    re.findall(r"<strong>([\d.]+)</strong>", page),
                    [f"{value:.3f}" for value in means],
                )
                if pack == "study":
                    delta = result["difference_mm_day"]
                    low, high = result["bootstrap_95_mm_day"]
                else:
                    delta = result["weekend_minus_weekday"]
                    low, high = result["bootstrap"]["interval_95"]
                self.assertIn(f"{delta:+.3f} {unit}/day", page)
                interval = f"{low:+.3f} to {high:+.3f} {unit}/day"
                self.assertIn(interval, page.replace("−", "-"))
