"""Offline and text-only behaviour of the programme library."""

import base64
import hashlib
import re
import unittest

from pet_theory import atlas


def example():
    return dict(
        interest="Can we measure changes in shade?",
        works=[
            dict(
                id="W1",
                title="A park survey",
                year=2025,
                doi="10.1234/park",
                url="https://example.org/park",
                sha256="a" * 64,
                status="mapped",
                paths=["A", "B"],
                reviewed="private reading notes",
            ),
            dict(id="W2", title="Tree cover in spring", status="mapped"),
        ],
        citations=[{"from": "W2", "to": "W1"}],
        claims=[
            dict(
                id="K1",
                work="W1",
                text="The park gained shade.",
                scope="Northern section.",
                locator="PDF p. 6 · Figure 3",
                quote="private excerpt",
            ),
            dict(
                id="K2",
                work="W2",
                text="Shade rose in April alone.",
                scope="Spring mornings.",
                locator="PDF p. 2 · Table 1",
            ),
        ],
        links=[
            {
                "from": "K2",
                "to": "K1",
                "relation": "qualifies",
                "note": "The shorter window narrows the finding.",
            }
        ],
    )


class Atlas(unittest.TestCase):
    def test_follow_both_directions_without_scripts(self):
        page = atlas.render(example())
        self.assertIn('href="status.html"', page)
        self.assertIn("A citation alone doesn’t imply agreement", page)
        self.assertIn("Connections are interpretations", page)
        self.assertIn("A, B", page)
        self.assertIn("10.1234/park", page)
        self.assertIn("a" * 64, page)
        rows = dict(re.findall(r'<article id="([^"]+)".*?>(.*?)</article>', page, re.S))
        self.assertEqual(set(rows), {"paper-W1", "paper-W2", "claim-K1", "claim-K2"})
        self.assertIn('Cites</strong> <a href="#paper-W1"', rows["paper-W2"])
        self.assertIn('Cited by</strong> <a href="#paper-W2"', rows["paper-W1"])
        for src, dst in (("1", "2"), ("2", "1")):
            self.assertIn(f'href="#claim-K{src}"', rows[f"paper-W{src}"])
            row = rows[f"claim-K{src}"]
            for text in (
                f'href="#claim-K{dst}"',
                'href="#paper-W1"',
                'href="#paper-W2"',
                "The park gained shade.",
                "Shade rose in April alone.",
                "PDF p. 6 · Figure 3",
                "Northern section.",
                "PDF p. 2 · Table 1",
                "Spring mornings.",
                "K2 <b>qualifies</b> K1",
                "The shorter window narrows the finding.",
            ):
                self.assertIn(text, row)

    def test_standalone_release_omits_private_content(self):
        data = example()
        page = atlas.render(data, release=True)
        self.assertEqual(page, atlas.render(data, release=True))
        self.assertIn('href="index.html"', page)
        self.assertNotIn("status.html", page)
        self.assertNotIn("private reading notes", page)
        self.assertNotIn("private excerpt", page)
        self.assertIn("https://example.org/park", page)
        self.assertNotRegex(page, r'(src|href)="(?!data:|#|index.html)')
        self.assertIn("SIL OPEN FONT LICENSE", page)
        self.assertIn("Reviewer 2", page)
        self.assertIn("default-src 'none'", page)
        script = re.search(r"<script>(.*?)</script>", page, re.S).group(1)
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}'", page)

    def test_imported_text_cannot_supply_markup_or_navigation(self):
        data = example()
        payload = '</title><script>bad()</script><img src="x" onerror="bad()">'
        data["interest"] = payload
        data["works"][0].update(title=payload, url="javascript:bad()", paths=[payload])
        data["claims"][0].update(text=payload, locator=payload, scope=payload)
        data["links"][0]["note"] = payload
        page = atlas.render(data)
        self.assertIn("&lt;script&gt;bad()", page)
        self.assertNotIn(payload, page)
        self.assertNotIn('href="javascript:', page)
        self.assertEqual(page.count("<script>"), 1)
        self.assertEqual(page.count("<img "), 1)

    def test_empty_and_unconnected_entries(self):
        data = dict(interest="Wind", works=[], claims=[], citations=[], links=[])
        self.assertIn("No papers yet", atlas.render(data))
        data["works"].append(dict(id="W1", title="Wind records"))
        page = atlas.render(data)
        self.assertIn("No citations recorded", page)
        self.assertIn("No claims mapped", page)
        self.assertIn("Wind records", page)
