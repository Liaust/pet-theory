"""Portable preprint sources and optional local PDF rendering."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from pet_theory import typeset


def example():
    return dict(
        paper=dict(
            title="A 5% bound & two controls",
            authors=["Zoë Hernández"],
            abstract="The bound is provisional [A:C1].",
            sections=[
                dict(
                    title="A comparison",
                    body=(
                        "Theorem 2. At α ≥ 0, the reported value is x₂³ [B:S1, A:T1]."
                        "\n\n"
                        r"Write \(x_2^3 \in \mathbb{R}\). See [A:S1, A:F] on [0, 1]."
                        "\n\n"
                        r"\[\sum_{j=1}^n j = \frac{n(n+1)}{2}\]"
                    ),
                )
            ],
            limitations=["Only one input."],
            questions=["What if n changes?"],
        ),
        sources=[
            dict(id="A:S1", title="A & B", locator="§2", url="https://example.org/a_b"),
            dict(
                id="B:S1", title="A & B", locator="p. 7", url="https://example.org/a_b"
            ),
        ],
        claims=[
            dict(id="A:C1", text="First bound", status="provisional", limits="n ≤ 3")
        ],
        tests=[dict(id="A:T1", status="observed", hypothesis="Bound", result="Equal")],
        artifacts=[
            dict(id="A:F", path="files/test_1.lean", description="Check the inputs")
        ],
    )


class Preprint(unittest.TestCase):
    def test_self_contained_numbered_edition(self):
        view = example()
        generated = typeset.sources(view)
        self.assertEqual(typeset.sources(view), generated)
        self.assertEqual(set(generated), {"paper.tex", "references.bib"})
        paper = generated["paper.tex"]
        body = paper.split(r"\begin{thebibliography}")[0]
        self.assertIn("Theorem 2.", body)
        self.assertIn("[0, 1]", body)
        for key in ["A:C1", "B:S1", "A:T1", "A:F"]:
            self.assertNotIn(key, body)
        self.assertEqual(body.count(r"\cite{ref1}"), 2)
        self.assertEqual(paper.count(r"\bibitem"), 1)
        self.assertIn("A:C1", paper)
        self.assertIn("provisional", paper)
        self.assertIn("What if n changes?", paper)
        self.assertNotIn("Formalization", paper)
        bib = generated["references.bib"]
        self.assertEqual(bib.count("@misc{"), 1)
        self.assertIn("p. 7", bib)
        self.assertIn(r"\S{}2", bib)
        self.assertNotIn("author =", bib)
        self.assertNotIn("year =", bib)

    def test_numeric_order_is_first_citation_not_dependency_order(self):
        view = example()
        view["sources"][1].update(title="Earlier citation", url="https://example.org/b")
        view["paper"]["sections"][0]["body"] = (
            "The earlier text [ B:S1 , A:C1 ]. The other paper [A:S1]."
        )
        generated = typeset.sources(view)
        self.assertIn(
            r"earlier text~\cite{ref1}.\textsuperscript", generated["paper.tex"]
        )
        self.assertIn(r"other paper~\cite{ref2}.", generated["paper.tex"])
        bib = generated["references.bib"]
        self.assertLess(bib.index("Earlier citation"), bib.index(r"A \& B"))

    def test_formalization_is_an_author_report(self):
        view = example()
        view["formal"] = [
            dict(
                claim="A:C1",
                declaration="Demo.bound",
                artifact="A:F",
                coverage="partial",
                limits="Base case only.",
            )
        ]
        paper = typeset.sources(view)["paper.tex"]
        for marker in [
            "Formalization",
            "Demo.bound",
            "partial",
            "Base case only.",
            "Lean",
        ]:
            self.assertIn(marker, paper)
        self.assertNotIn("verified by Lean", paper)

    def test_commands_in_prose_or_metadata_never_run(self):
        view = example()
        payload = r"\input{other} \write18{bad} ^^5cinput & < # % $ ~ _ }"
        view["paper"]["title"] = payload
        view["paper"]["abstract"] += " " + payload
        view["sources"][0]["title"] = payload
        view["sources"][0]["url"] += "#}^^5cinput%20{bad}"
        for source in typeset.sources(view).values():
            for dangerous in [r"\input{other}", r"\write18", "^^", "}^^", "{bad}"]:
                self.assertNotIn(dangerous, source)

    def test_delimited_math_is_a_closed_language(self):
        paper = example()["paper"]
        typeset.validate_math(paper)
        for invalid in [
            r"\(x",
            r"\(x\]",
            r"\(}{\)",
            r"\(x^^5cinput\)",
            r"\(\input{bad}\)",
            r"\[\write18{bad}\]",
            r"\(\frac{1}\)",
            r"\(a_1_2\)",
            r"\(a & b\)",
            r"\(x % hide\)",
            r"\(\sqrt{a\)",
            r"\(a$\)",
            r"x \[x\]",
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                typeset.validate_math(dict(paper, abstract=invalid))

    @patch("pet_theory.typeset.shutil.which", return_value=None)
    def test_missing_toolchain(self, _which):
        with (
            tempfile.TemporaryDirectory() as folder,
            self.assertRaisesRegex(RuntimeError, "pdflatex"),
        ):
            typeset.compile_pdf(Path(folder), typeset.sources(example()))

    @patch("pet_theory.typeset.shutil.which", return_value="/compiler/pdflatex")
    @patch("pet_theory.typeset.subprocess.run")
    def test_truncated_pdf_does_not_leave_an_export(self, run, _which):
        def partial(command, **options):
            root = Path(options["cwd"])
            self.assertIn("-no-shell-escape", command)
            self.assertEqual(options["env"]["openin_any"], "p")
            self.assertEqual(options["env"]["openout_any"], "p")
            self.assertNotIn("TEXINPUTS", options["env"])
            (root / "paper.pdf").write_bytes(b"%PDF-1.6\ntruncated")
            return subprocess.CompletedProcess(command, 0)

        run.side_effect = partial
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(RuntimeError, "produce a PDF"):
                typeset.compile_pdf(Path(work), typeset.sources(example()))
            self.assertEqual(list(Path(work).iterdir()), [])

    @unittest.skipUnless(shutil.which("pdflatex"), "Needs a local LaTeX installation")
    def test_pdf_uses_only_generated_sources(self):
        view = example()
        view["paper"]["abstract"] += r" Treat \input{other} as literal."
        view["sources"][0]["url"] += "#}^^5cinput%20{bad}"
        view["sources"][1]["url"] += "z" * 170
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "paper.tex").write_text(r"\errmessage{unexpected input}")
            (folder / "article.cls").write_text(r"\errmessage{local class}")
            typeset.compile_pdf(folder, typeset.sources(view))
            self.assertEqual(
                {p.name for p in folder.iterdir()},
                {"paper.tex", "article.cls", "paper.pdf"},
            )
            result = folder / "paper.pdf"
            self.assertTrue(result.read_bytes().startswith(b"%PDF-"))
            if shutil.which("pdftotext"):
                text = subprocess.check_output(["pdftotext", result, "-"], text=True)
                for marker in ["Theorem 2.", "A 5% bound", "First bound", "References"]:
                    self.assertIn(marker, text)
