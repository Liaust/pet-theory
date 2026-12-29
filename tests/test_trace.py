"""Follow evidence from a release without running the recorded commands."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from pet_theory import model, onboarding, programme, program_pack, release, workspace

PT = Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"


def link(start, role, end):
    return {"from": start, "relation": role, "to": end, "note": "Scope of this step"}


class Trace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.lab = self.base / "lab"
        self.pack = self.base / "pack"
        self.p = programme.new(self.lab, "Count rows", 1)
        self.row = programme.path(self.lab, self.p, "A", "Same count?", "Check")
        self.root = self.lab / "paths/A"
        self.study = model.read(self.root / "research.json")
        programme.take(self.p, self.row, self.study, "Lead")
        programme.save(self.lab, self.p)
        for key, name, content in (
            ("Old", "README.md", "Pilot"),
            ("Guide", "final.md", "Generate before comparing"),
            ("Pins", "inputs.txt", "Dataset revision and fingerprints"),
            ("Code", "build.py", "raise SystemExit(99)"),
            ("Table", "rows.csv", "one"),
            ("Count", "count.txt", "1"),
            ("Result", "check.txt", "Equal"),
        ):
            (self.root / "files" / name).write_text(content)
            self.study["artifacts"].append(
                workspace.artifact(self.root, key, name, name)
            )
        self.study.update(
            sources=[
                dict(
                    id="S",
                    title="Survey",
                    locator="Row 1",
                    note="Private",
                    sha256="d" * 64,
                )
            ],
            tests=[
                dict(
                    id="Build",
                    hypothesis="Rows",
                    method="External run",
                    command="python build.py",
                    status="observed",
                    result="One",
                    evidence=["Code", "S", "Table"],
                ),
                dict(
                    id="Measure",
                    hypothesis="Count",
                    method="Count table",
                    command="count",
                    status="observed",
                    result="One",
                    evidence=["Table", "Count"],
                    receipt=dict(
                        inputs=["Table"], output="Count", python="3.11", exit=0
                    ),
                ),
                dict(
                    id="Check",
                    hypothesis="Same?",
                    method="Compare saved outputs",
                    command="compare",
                    status="supported",
                    result="Yes",
                    evidence=["Count", "Result"],
                    receipt=dict(
                        inputs=["Count"], output="Result", python="3.11", exit=0
                    ),
                ),
            ],
            claims=[
                dict(
                    id="Answer",
                    text="Equal",
                    status="observed",
                    limits="One",
                    evidence=["Check", "Guide", "Pins"],
                )
            ],
            links=[
                link("Answer", "replay:guide", "Guide"),
                link("Build", "replay:external", "Pins"),
                link("Table", "replay:generated-by", "Build"),
                link("Check", "replay:compares", "Count"),
                link("Check", "contrasts", "Old"),
            ],
            omissions=["Survey records withheld"],
            paper=dict(
                title="Counting",
                authors=["Test"],
                abstract="Equal [Answer]",
                sections=[dict(title="Method", body="See [Check]")],
                limitations=["One"],
                questions=["Other rows?"],
            ),
        )
        workspace.save(self.root, self.study, "Collected", "Compare")

    def cli(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, "-IB", PT, *args],
            cwd=self.base,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(p.returncode, 0 if ok else 2, p.stderr)
        if not ok:
            self.assertEqual(p.stdout, "")
            return p.stderr
        return json.loads(p.stdout)

    def test_review_reads_shared_inputs_and_producers_once(self):
        onboarding.store(self.lab, self.p["id"], onboarding.TEMPLATE)
        programme.submit(
            self.row, self.study, ["Answer", "Check"], "One", "Other", "Known", "Check"
        )
        programme.save(self.lab, self.p)
        item = self.cli("weigh", self.lab, "--turn", "--brief", "--evidence")[
            "returns"
        ][0]
        self.assertNotIn("new_tests", item)
        records = item["records"]
        self.assertEqual(
            [t["id"] for t in records["tests"]], ["Build", "Measure", "Check"]
        )
        self.assertEqual(
            [a["id"] for a in records["artifacts"]],
            ["Guide", "Pins", "Code", "Table", "Count", "Result"],
        )
        self.assertEqual(records["claims"], self.study["claims"])
        self.assertEqual(records["sources"], self.study["sources"])
        self.assertEqual(records["links"], self.study["links"])
        self.assertEqual(item["omissions"], self.study["omissions"])

    def test_from_programme_zip(self):
        programme.submit(
            self.row, self.study, ["Answer", "Check"], "One", "Other", "Known", "Check"
        )
        programme.decide(self.row, self.study, "paused", "Lead", "Checked", "More")
        self.p.update(status="paused", next="Next")
        programme.save(self.lab, self.p)
        out = self.base / "out"
        program_pack.export(self.lab, out, pdf=False)
        archive = self.base / "study.zip"
        program_pack.bundle(out, archive)
        with ZipFile(archive) as z:
            z.extractall(self.pack)
        trace = self.cli("verify", "pack", "--trace", "A:Answer")
        self.assertEqual(trace["verified"], self.p["id"])
        self.assertEqual(trace["claim"]["evidence"], ["Check", "Guide", "Pins"])
        self.assertEqual(trace["links"], self.study["links"][:4])
        runs = {t["id"]: t["receipt"] for t in trace["tests"]}
        self.assertEqual(set(runs), {"Build", "Measure", "Check"})
        self.assertIsNone(runs["Build"])
        self.assertEqual(runs["Check"]["inputs"], ["Count"])
        self.assertEqual(runs["Measure"]["output"], "Count")
        self.assertEqual(trace["sources"][0]["sha256"], "d" * 64)
        self.assertEqual(trace["omissions"], self.study["omissions"])
        files = {f["id"]: f for f in trace["artifacts"]}
        self.assertNotIn("Old", files)
        self.assertEqual(files["Guide"]["file"], "paths/A/files/final.md")
        for a in files.values():
            self.assertEqual(a["sha256"], model.digest(self.pack / a["file"]))
        for key in ("Check", "B:Check", "A:Old", "A:Answer:extra"):
            self.cli("verify", "pack", "--trace", key, ok=False)
        (self.pack / "index.html").write_text("changed")
        self.assertIn(
            "checksum", self.cli("verify", "pack", "--trace", "A:Check", ok=False)
        )

    def test_explicit_guide_without_an_evidence_edge(self):
        self.study["claims"][0]["evidence"] = ["Check"]
        self.study["links"].append(link("Measure", "replay:external", "S"))
        release.export(self.root, self.study, self.pack, pdf=False)
        readme = (self.pack / "README.md").read_text()
        self.assertIn("(files/final.md)", readme)
        self.assertNotIn("(files/README.md)", readme)
        before = {f: f.read_bytes() for f in self.pack.rglob("*") if f.is_file()}
        with (
            patch("subprocess.Popen", side_effect=AssertionError("Executed code")),
            patch("socket.socket", side_effect=AssertionError("Used network")),
        ):
            study = release.verify(self.pack)
            trace = release.trace(study["id"], study, "Check")
        self.assertEqual(trace["citing_claims"], {"Answer": []})
        self.assertEqual(trace["links"][0], link("Answer", "replay:guide", "Guide"))
        self.assertIn("Guide", [a["id"] for a in trace["artifacts"]])
        self.assertIn("Pins", [a["id"] for a in trace["artifacts"]])
        self.assertEqual(trace["tests"][-1]["receipt"]["inputs"], ["Count"])
        self.assertEqual(
            before, {f: f.read_bytes() for f in self.pack.rglob("*") if f.is_file()}
        )

    def test_trace_distinguishes_a_later_challenge_from_the_original_claim(self):
        self.p["limit"] = 2
        programme.submit(
            self.row, self.study, ["Answer", "Check"], "One", "Other", "Known", "Check"
        )
        programme.decide(
            self.row, self.study, "continue", "Lead", "Check again", "More"
        )
        programme.take(self.p, self.row, self.study, "Lead")
        self.study["tests"].append(
            dict(
                id="Control",
                hypothesis="Equal after deduplication",
                method="Count distinct rows",
                command="Inspect manually",
                status="observed",
                result="Distinct counts differ",
                evidence=["Table", "Old"],
            )
        )
        workspace.save(self.root, self.study, "Checked", "Duplicates")
        programme.submit(
            self.row, self.study, ["Answer", "Control"], "Two", "More", "Prior", "Next"
        )
        review = dict(
            path="A",
            unit=2,
            digest=self.row["digest"],
            reviewer="Independent",
            objection="Duplicate rows",
            method="Recount",
            finding="Counts differ",
            prior_work="Pilot",
            outcome="fails",
            evidence=["Answer", "Control"],
        )
        self.row["rounds"][-1]["challenge"] = review
        programme.decide(
            self.row, self.study, "paused", "Independent", "Counts differ", "Next"
        )
        self.p.update(status="paused", next="Next")
        programme.save(self.lab, self.p)
        program_pack.export(self.lab, self.pack, pdf=False)
        trace = self.cli("verify", "pack", "--trace", "A:Answer")
        self.assertEqual(trace["claim"], self.study["claims"][0])
        self.assertEqual(trace["path_status"], "paused")
        self.assertEqual([r["unit"] for r in trace["reviews"]], [1, 2])
        self.assertEqual(trace["reviews"][1]["challenge"], review)
        self.assertEqual(trace["tests"][-1]["id"], "Control")
        self.assertIn("Old", [a["id"] for a in trace["artifacts"]])
        original = self.cli("verify", "pack", "--trace", "A:Check")
        self.assertEqual([r["unit"] for r in original["reviews"]], [1])
        self.assertNotIn("Control", [t["id"] for t in original["tests"]])

    def test_verify_rejects_impossible_receipts_even_without_replay_links(self):
        self.study["links"] = []
        release.export(self.root, self.study, self.pack, pdf=False)
        manifest = self.pack / "research-pack.json"
        sums = self.pack / "SHA256SUMS"
        files = sorted(f for f in self.pack.rglob("*") if f.is_file() and f != sums)
        for inputs, output in (
            (["Table"], "Count"),  # Two runs claim the same output.
            (["Result"], "Result"),  # A run stages its own output.
        ):
            self.study["tests"][-1].update(
                evidence=inputs + [output],
                receipt=dict(inputs=inputs, output=output, python="3.11", exit=0),
            )
            manifest.write_text(model.dump(self.study))
            sums.write_text(release.sums(self.pack, files))
            self.cli("verify", "pack", "--receipts", ok=False)

        # A longer cycle through two distinct receipts is impossible too.
        self.study["tests"][-1]["evidence"] = ["Count", "Result"]
        self.study["tests"][-1]["receipt"]["inputs"] = ["Count"]
        self.study["tests"][1]["evidence"] = ["Result", "Count"]
        self.study["tests"][1]["receipt"]["inputs"] = ["Result"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            model.validate(self.study, self.root)

    def test_legacy_test_context_is_not_an_input(self):
        self.study["links"] = [link("Check", "uses", "Build")]
        release.export(self.root, self.study, self.pack, pdf=False)
        trace = self.cli("verify", "pack", "--trace", "Check")
        self.assertEqual(trace["links"], [])
        self.assertEqual(trace["citing_claims"], {"Answer": ["Guide", "Pins"]})
        self.assertEqual([t["id"] for t in trace["tests"]], ["Measure", "Check"])
        self.assertEqual(trace["tests"][-1]["receipt"]["inputs"], ["Count"])
        self.assertNotIn("Build", json.dumps(trace))
        self.assertNotIn("files/README.md", (self.pack / "README.md").read_text())
        self.cli("verify", "pack", "--trace", "A:Check", ok=False)
        self.cli("verify", "pack", "--trace", "Check", "--receipts", ok=False)
        (self.pack / "files/final.md").write_text("changed")
        self.assertIn(
            "checksum", self.cli("verify", "pack", "--trace", "Answer", ok=False)
        )

    def test_bad_links_rejected_before_save(self):
        record = self.root / "research.json"
        before = record.read_bytes()
        for bad in (
            link("Check", "replay:typo", "Guide"),
            link("Build", "replay:guide", "S"),
            link("Answer", "replay:guide", "Old"),
            link("Answer", "replay:external", "Guide"),
            link("Check", "replay:compares", "Guide"),
            link("Table", "replay:generated-by", "Measure"),
            link("Result", "replay:generated-by", "Measure"),
        ):
            (self.base / "bad.json").write_text(json.dumps(bad))
            self.cli("--unit", "1", "add", self.root, "links", "bad.json", ok=False)
            self.assertEqual(record.read_bytes(), before)
