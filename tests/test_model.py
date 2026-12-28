import unittest
from pathlib import Path
from pet_theory.model import validate


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.p = dict(
            id="r1",
            version="1.0",
            question="When?",
            rights="Private",
            tests=[],
            claims=[],
            artifacts=[],
            history=[],
            links=[],
            omissions=[],
            sources=[
                dict(
                    id="S1",
                    title="Log",
                    url="https://example.org",
                    locator="section 1",
                    note="Example",
                )
            ],
        )

    def test_bad_evidence(self):
        self.p["claims"].append(
            dict(id="C1", text="A", status="possible", limits="B", evidence=["absent"])
        )
        with self.assertRaisesRegex(ValueError, "evidence"):
            validate(self.p, Path("."))

    def test_no_private_fields(self):
        self.p["sources"][0]["private"] = "Don't share me"
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            validate(self.p, Path("."))

    def test_no_script_url(self):
        self.p["sources"][0]["url"] = "javascript:alert(1)"
        with self.assertRaisesRegex(ValueError, "URL"):
            validate(self.p, Path("."))

    def test_no_unresolved_paper_references(self):
        self.p["paper"] = dict(
            title="A",
            authors=["X"],
            abstract="See [S9]",
            questions=["Next?"],
            limitations=["Small"],
            sections=[dict(title="Intro", body="A")],
        )
        with self.assertRaisesRegex(ValueError, "S9"):
            validate(self.p, Path("."))
