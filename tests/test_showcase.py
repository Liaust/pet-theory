"""The public page works from static files, including without JavaScript."""

import hashlib
import json
from pathlib import Path
import re
import unittest


SITE = Path(__file__).resolve().parents[1] / "site"
REPO = "https://github.com/Liaust/pet-theory"
RESEARCH = "https://github.com/Liaust/planar-bell-tradeoff"


class Showcase(unittest.TestCase):
    def setUp(self):
        self.html = (SITE / "index.html").read_text(encoding="utf-8")
        self.rain = (SITE / "rain.html").read_text(encoding="utf-8")
        self.links = set(re.findall(r'href="([^"]+)"', self.html))

    def test_setup_belongs_in_the_agent(self):
        self.assertIn("#start", self.links)
        self.assertIn(REPO, self.links)
        self.assertIn(f"{REPO}/blob/main/SETUP.md", self.links)
        for page in (self.html, self.rain):
            self.assertIn("Codex", page)
            self.assertIn("Claude Code", page)
            self.assertNotIn("npx github:", page)
            self.assertNotRegex(page, r"<(?:form|textarea|select)\b|data-copy")
        self.assertNotRegex(self.html, r"<input\b")
        controls = re.findall(r"<input\b[^>]*>", self.rain)
        self.assertEqual(len(controls), 2)
        for control in controls:
            self.assertIn('type="radio"', control)
            self.assertIn('name="measure"', control)
            target = re.search(r'value="([^"]+)"', control)[1]
            self.assertRegex(self.rain, rf'<figure\b[^>]*\bid="{re.escape(target)}"')

    def test_only_visible_agent_messages_go_to_the_clipboard(self):
        # The public site never assembles a brief or reads a visitor's clipboard.
        script = (SITE / "site.js").read_text(encoding="utf-8")
        message = "Install Pet Theory from https://github.com/Liaust/pet-theory using INSTALLATION.md, then help me set up my research workspace."
        self.assertIn(message, (SITE.parent / "README.md").read_text())
        for page in (self.html, self.rain):
            self.assertEqual(
                re.findall(r'<p id="install-message">([^<]+)</p>', page),
                [message],
            )
            self.assertIn("Copy message</button>", page)
            self.assertIn(f"{REPO}/blob/main/SETUP.md", page)
        self.assertIn('copy.addEventListener("click"', script)
        self.assertIn('enableCopy("copy-message", "install-message")', script)
        self.assertIn('enableCopy("copy-challenge", "challenge-message")', script)
        self.assertEqual(
            re.findall(r"navigator\.clipboard\.(\w+)\(([^)]*)\)", script),
            [("writeText", "message.textContent")],
        )
        self.assertNotRegex(script, r"clipboard.*read(?:Text)?\(")

    def test_challenge_is_a_read_only_review_of_the_public_pack(self):
        message = "Install Pet Theory from https://github.com/Liaust/pet-theory and follow CHALLENGE.md. Find the weakest assumption in the one-bit claim and propose a test. Do not run pack code."
        self.assertIn("#challenge", self.links)
        self.assertIn(f"{REPO}/blob/main/CHALLENGE.md", self.links)
        self.assertEqual(
            re.findall(r'<p id="challenge-message">([^<]+)</p>', self.html),
            [message],
        )
        self.assertIn("Copy challenge</button>", self.html)
        self.assertNotIn('id="copy-challenge"', self.rain)
        self.assertIn(message, (SITE.parent / "README.md").read_text())
        guide = (SITE.parent / "CHALLENGE.md").read_text()
        self.assertIn(message, guide)
        self.assertIn(f"{RESEARCH}/releases/download/v1.0.0/field.zip", guide)
        self.assertIn("efe82eee5882747b98168be4e993d0f66b18c8ccb7a028fd6cef378190f0feb1", guide)
        self.assertIn('verify "$review/field" --trace F:C2', guide)
        self.assertNotIn(" replay ", guide)

    def test_public_examples(self):
        self.assertIn("./rain.html", self.links)
        links = set(re.findall(r'href="([^"]+)"', self.rain))
        for pack in ("study", "challenge"):
            self.assertIn(f"./{pack}/index.html", links)
            self.assertIn(f"./{pack}/paper.pdf", links)
            self.assertIn(f"./{pack}.zip", links)
        self.assertIn("./planar-bell.pdf", self.links)
        self.assertIn(RESEARCH, self.links)
        self.assertIn(f"{RESEARCH}/releases/download/v1.0.0/field.zip", self.links)
        # The original preprint and the later simulation are separate studies.
        self.assertEqual(
            hashlib.sha256((SITE / "planar-bell.pdf").read_bytes()).hexdigest(),
            "88a48b3cc8a7f05ece22dfa32df5c86849f3433f1b85af0dbd71357e67e1f41a",
        )

    def test_first_handoff_is_distinct_from_the_latest_pack(self):
        # A–D were in the original ZIP. E was the first fresh investigator.
        # F came later with reviewer input, and is in the downloadable pack.
        records = f"{RESEARCH}/blob/main/packs/field/paths/E/files"
        self.assertIn(f"{records}/origin.md", self.links)
        self.assertIn(f"{records}/bounds.md#new-restriction-on-preparation", self.links)
        rows = re.findall(
            r'<th scope="row">([^<]+)</th><td>(\d+)</td><td>(\d+)</td>', self.html
        )
        self.assertEqual(rows, [
            ("Research paths", "4", "5"),
            ("Tests recorded", "12", "16"),
            ("Provisional claims", "9", "11"),
        ])

    def test_paper_cover_and_bounds_without_external_images(self):
        cover = re.search(
            r'<a href="\./planar-bell\.pdf" class="pages">(.*?)</a>',
            self.html,
            re.S,
        )[1]
        text = " ".join(re.sub(r"<[^>]*>", "", cover).split())
        self.assertIn("A dependence–sensitivity trade-off in planar Bell models", text)
        self.assertIn("Leonardo Miranda", text)
        self.assertEqual(
            re.findall(r'<th scope="row">([\d.]+)</th><td>([^<]+)</td>', self.html),
            [("0.32", "≤ 0.544182031197922"), ("0.2175", "≥ 0.556251795")],
        )

    def test_local_links(self):
        for name, page in (("index.html", self.html), ("rain.html", self.rain)):
            for link in set(re.findall(r'(?:href|src)="([^"]+)"', page)):
                if link.startswith("https://"):
                    continue
                with self.subTest(page=name, link=link):
                    path, _, fragment = link.partition("#")
                    file = SITE / (path or name)
                    if file.is_dir():
                        file = file / "index.html"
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
                    for fig in re.findall(r"<figure\b.*?</figure>", self.rain, re.S)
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
