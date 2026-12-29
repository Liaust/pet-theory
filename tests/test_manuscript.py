"""Write across reviewed paths without spending a unit or rewriting a notebook."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from pet_theory import manuscript, programme, program_pack, release, typeset

ROOT = Path(__file__).resolve().parents[1]


class Manuscript(unittest.TestCase):
    def run_pt(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, "-IB", self.pt, *args],
            cwd=self.work,
            capture_output=True,
            timeout=30,
            text=True,
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(
            proc.returncode, 0 if ok else 2, str(args) + proc.stderr + proc.stdout[:320]
        )
        return proc.stdout if ok else proc.stderr

    def write(self, name, data):
        (self.work / name).write_text(json.dumps(data))
        return name

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        subprocess.run(
            [
                sys.executable,
                ROOT / "install.py",
                "--project",
                self.work,
                "--host",
                "codex",
            ],
            capture_output=True,
            check=True,
        )
        self.pt = self.work / ".agents/skills/pet-theory/scripts/pet.py"
        self.run_pt("discover", "lab", "About counting", "--limit", "2")
        form = json.loads(self.run_pt("onboard", "lab"))["template"]
        self.run_pt("onboard", "lab", self.write("input.json", dict(form, code=True)))
        self.run_pt("manuscript", "lab", ok=False)
        for i, path in enumerate("AB", 1):
            unit = str(i)
            self.run_pt("path", "lab", path, "Count " + unit, "--why", "Boundary")
            self.run_pt("take", "lab", path, "lead")
            folder = "lab/paths/" + path
            prefix = ["--unit", unit]
            (self.work / folder / "files/count.py").write_text(f"print({unit})\n")
            self.run_pt(*prefix, "asset", folder, "F", "count.py", "Print " + unit)
            if path == "A":
                (self.work / folder / "files/Example.lean").write_text(
                    "theorem Example.small : (1 : Nat) = 1 := rfl\n"
                )
                self.run_pt(*prefix, "asset", folder, "A1", "Example.lean", "Toy lemma")

            def add(group, item):
                self.run_pt(
                    *prefix, "add", folder, group, self.write("input.json", item)
                )

            add(
                "sources",
                dict(id="S1", title="Source " + unit, locator="Page 1", note="Scope"),
            )
            add(
                "tests",
                dict(
                    id="T1",
                    hypothesis="Count",
                    method="Count",
                    command="python3 count.py",
                    status="planned",
                    evidence=["F"],
                ),
            )
            self.run_pt(*prefix, "run", folder, "T1", "python3", "count.py")
            self.run_pt(*prefix, "conclude", folder, "T1", "observed", "Found " + unit)
            for key in ["C1", "C2"]:
                add(
                    "claims",
                    dict(
                        id=key,
                        text="Number " + unit,
                        evidence=["T1"],
                        status="observed",
                        limits="Example",
                    ),
                )
            self.run_pt(
                *prefix,
                "submit",
                "lab",
                path,
                "--evidence",
                "S1",
                "T1",
                "C1",
                "--coverage",
                "Counts",
                "--remaining",
                "Others",
                "--novelty",
                "Prior",
                "--next",
                "Control",
            )
            self.run_pt(
                *prefix,
                "decide",
                "lab",
                path,
                "paused",
                "--by",
                "lead",
                "--review",
                "Self review " + unit,
                "--next",
                "Next",
            )
        self.run_pt("stop", "lab", "Limits reached")
        self.draft = json.loads(self.run_pt("manuscript", "lab"))["template"]
        self.draft["paper"] = dict(
            title="A paper about counts",
            authors=["Analyst"],
            abstract="Both values [A:C1, B:C1].",
            sections=[
                dict(title="Methods", body="Counts [A:S1, B:S1] on interval [0, 1].")
            ],
            limitations=["Two cases."],
            questions=["More?"],
        )

    def test_preprint_and_formal_links(self):
        self.draft["formal"] = [
            dict(
                claim="A:C1",
                artifact="A:A1",
                declaration="Example.small",
                coverage="partial",
                limits="Toy lemma <only>",
            )
        ]
        self.draft["paper"]["sections"][0]["body"] += (
            r" Let \(x[i] = 1\)." + "\n\n" + r"\[x[i] = \frac{1}{1}\]"
        )
        self.run_pt(
            "export",
            "lab",
            "out",
            "--paper",
            self.write("doc.json", self.draft),
            "--latex",
            "--no-pdf",
        )
        target = self.work / "out"
        self.run_pt("verify", "out")
        info = json.loads((target / "pack.json").read_text())
        self.assertIn("preprint/references.bib", info["outputs"])
        self.assertNotIn("preprint/paper.pdf", info["outputs"])
        self.assertEqual(info["questions"], ["More?"])
        page = (target / "paper.html").read_text()
        self.assertIn("Toy lemma &lt;only&gt;", page)
        self.assertIn('href="paths/A/files/Example.lean"', page)
        tex = target / "preprint/paper.tex"
        self.assertIn("Example.small", tex.read_text())
        record = json.loads(self.run_pt("show", "out", "A:C1"))
        self.assertEqual(record["record"]["text"], "Number 1")
        self.assertEqual(record["reviewed_in"], [1])
        self.assertEqual(record, json.loads(self.run_pt("show", "lab", "A:C1")))
        self.assertEqual(
            json.loads(self.run_pt("show", "out", "B:C1"))["record"]["text"], "Number 2"
        )
        self.run_pt("show", "out", "missing:C1", ok=False)
        with (
            patch.object(typeset, "SOURCE_REVISION", 2),
            patch.object(
                typeset,
                "sources",
                side_effect=AssertionError("Must not re-typeset prior editions"),
            ),
        ):
            program_pack.verify(target)

        def rehash():
            paths = sorted(
                p for p in target.rglob("*") if p.is_file() and p.name != "SHA256SUMS"
            )
            (target / "SHA256SUMS").write_text(release.sums(target, paths))

        idx = target / "pack.json"
        original = idx.read_bytes()
        idx.write_text(json.dumps(dict(info, questions=["Unverified"])))
        rehash()
        self.assertIn("index differs", self.run_pt("verify", "out", ok=False))
        idx.write_bytes(original)
        tex.write_text(r"\input{other}")
        rehash()
        self.assertIn("source differs", self.run_pt("verify", "out", ok=False))
        self.assertIn("source differs", self.run_pt("show", "out", "A:C1", ok=False))
        self.run_pt("fork", "out", "child", "Three?", "--limit", "1", ok=False)
        self.assertFalse((self.work / "child").exists())

    def test_bad_preprint_request_and_mappings(self):
        self.run_pt("export", "lab", "out", "--latex", "--no-pdf", ok=False)
        row = dict(
            claim="A:C1",
            artifact="A:A1",
            declaration="Example.small",
            coverage="partial",
            limits="Only a toy lemma",
        )
        for field, value in (
            ("claim", "B:C1"),
            ("claim", "A:C2"),
            ("claim", "A:T1"),
            ("artifact", "A:F"),
            ("coverage", "checked"),
            ("declaration", "a b"),
            ("limits", ""),
        ):
            self.draft["formal"] = [dict(row, **{field: value})]
            self.run_pt(
                "manuscript",
                "lab",
                "--check",
                self.write("doc.json", self.draft),
                ok=False,
            )

    def test_roundtrip(self):
        frozen = {f: f.read_bytes() for f in (self.work / "lab").rglob("*.json")}
        self.write("draft.json", self.draft)
        result = json.loads(self.run_pt("manuscript", "lab", "--check", "draft.json"))
        self.assertEqual(result["records"]["tests"], ["A:T1", "B:T1"])
        self.run_pt("export", "lab", "out", "--paper", "draft.json", "--no-pdf")
        self.assertTrue(
            all(f.read_bytes() == contents for f, contents in frozen.items())
        )
        target = self.work / "out"
        self.assertFalse((target / "paper.pdf").exists())
        self.run_pt("verify", "out")
        runs = json.loads(self.run_pt("verify", "out", "--receipts"))["runs"]
        self.assertEqual([r["test"] for r in runs], ["A:T1", "B:T1"])
        for i, run in enumerate(runs, 1):
            self.assertEqual(run["directory"], f"paths/{run['test'][0]}/files/")
            self.assertEqual(run["inputs"][0]["file"], run["directory"] + "count.py")
            self.assertEqual((target / run["output"]["file"]).read_text(), f"{i}\n")
        self.assertIn('href="paper.html"', (target / "index.html").read_text())
        view = (target / "paper.html").read_text()
        for key in "AB":
            self.assertIn(f'href="#record-{key}:C1"', view)
            self.assertIn(f'id="record-{key}:T1"', view)
            self.assertIn(f'href="paths/{key}/files/count.py"', view)
            self.assertNotIn(f"{key}:C2", view)
        self.assertNotIn("research-pack.json", view)
        self.assertIn('href="#record-A:C1"', view)
        self.assertIn("Follow a claim to its test", view)
        self.assertNotIn("paper.pdf", view)
        self.run_pt("bundle", "out", "pack.zip")
        with ZipFile(self.work / "pack.zip") as z:
            z.extractall(self.work / "copy")
        self.run_pt("verify", "copy")
        self.run_pt("fork", "copy", "child", "Three?", "--limit", "1")
        self.assertEqual(
            (self.work / "child/private/parent-paper.json").read_bytes(),
            (target / "paper.json").read_bytes(),
        )
        handoff = json.loads(self.run_pt("weigh", "child"))
        self.assertEqual(handoff["step"], "onboard")
        self.assertEqual(handoff["prior_paper"]["questions"], ["More?"])
        self.assertFalse((self.work / "child/paper.json").exists())
        self.draft["programme_sha256"] = "0" * 64
        self.write("copy/paper.json", self.draft)
        copy = self.work / "copy"
        files = sorted(
            f for f in copy.rglob("*") if f.is_file() and f.name != "SHA256SUMS"
        )
        (copy / "SHA256SUMS").write_text(release.sums(copy, files))
        self.assertIn("revision", self.run_pt("verify", "copy", ok=False))
        self.assertIn("revision", self.run_pt("verify", "copy", "--receipts", ok=False))

    def test_reject_stale_uncited_and_wrong_references(self):
        for citation in [
            "[C1]",
            "[missing:C1]",
            "[A:C2]",
            "[A:Z]",
            "[A:C1, S1]",
            "[A:T1]",
            "No claim",
        ]:
            self.draft["paper"]["abstract"] = citation
            self.run_pt(
                "export",
                "lab",
                "out",
                "--paper",
                self.write("draft.json", self.draft),
                "--no-pdf",
                ok=False,
            )
            self.assertFalse((self.work / "out").exists())
        self.draft["paper"]["abstract"] = "[A:C1]"
        self.draft["paper"]["sections"][0]["body"] = "No sources"
        self.run_pt(
            "manuscript",
            "lab",
            "--check",
            self.write("draft.json", self.draft),
            ok=False,
        )
        self.draft["paper"]["sections"][0]["body"] = "[A:S1]"
        self.run_pt("restart", "lab", "Boundary", "--extra", "1")
        self.run_pt("stop", "lab", "No more observations")
        self.assertIn(
            "revision",
            self.run_pt(
                "manuscript",
                "lab",
                "--check",
                self.write("draft.json", self.draft),
                ok=False,
            ),
        )

    def test_require_the_main_argument_to_cite_its_claim_and_source(self):
        paper = self.draft["paper"]
        paper.update(
            abstract="We found a difference.", questions=["Repeat [A:C1, A:S1]?"]
        )
        for key in ("A:C1", "A:S1"):
            paper["sections"][0]["body"] = f"Two counts [{key}]."
            draft = self.write("draft.json", self.draft)
            self.assertIn(
                "abstract or body",
                self.run_pt("manuscript", "lab", "--check", draft, ok=False),
            )
            self.run_pt("export", "lab", "out", "--paper", draft, "--no-pdf", ok=False)
            self.assertFalse((self.work / "out").exists())

        # A previous edition could cite its result only in an open question.
        original = self.work / "out"
        paper["sections"][0]["body"] = "Two counts [A:C1, A:S1]."
        self.run_pt(
            "export",
            "lab",
            "out",
            "--paper",
            self.write("draft.json", self.draft),
            "--no-pdf",
        )
        paper["sections"][0]["body"] = "Two counts [A:S1]."
        p, studies = programme.load(original)
        view = manuscript.assemble(original, p, studies, self.draft, existing=True)
        manuscript.render(original, view, self.draft, pdf=False)
        paths = sorted(
            p for p in original.rglob("*") if p.is_file() and p.name != "SHA256SUMS"
        )
        (original / "SHA256SUMS").write_text(release.sums(original, paths))
        self.run_pt("verify", "out")
        self.run_pt("fork", "out", "child", "Three?", "--limit", "1")

    @unittest.skipUnless(
        shutil.which("chromium") and shutil.which("pdftotext"), "Requires PDF tools"
    )
    def test_paper_and_report_are_separate(self):
        self.run_pt(
            "export", "lab", "out", "--paper", self.write("draft.json", self.draft)
        )
        self.run_pt("verify", "out")
        for filename, expected in [
            ("paper.pdf", "A paper about counts"),
            ("report.pdf", "Limits reached"),
        ]:
            body = subprocess.check_output(
                ["pdftotext", self.work / "out" / filename, "-"], text=True
            )
            self.assertIn(expected, body)
        self.assertIn('href="paper.pdf"', (self.work / "out/paper.html").read_text())
