"""Synthetic evidence for the additional review of a possible contribution."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pet_theory import challenge, novelty, programme

SCRIPT = Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"


class NoveltyReview(unittest.TestCase):
    def setUp(self):
        self.study = dict(
            sources=[dict(id="S1", locator="Table 1"), dict(id="S2", locator="p. 7")],
            tests=[
                dict(id="T1", status="observed", result="Three distinct cases"),
                dict(id="T2", status="observed", result="Two of them are even"),
            ],
            claims=[
                dict(id="C1", status="observed", evidence=["T1"]),
                dict(id="C2", status="provisional", evidence=["S1", "T1"]),
                dict(id="C3", status="supported", evidence=["T2"]),
            ],
        )
        ids = ["S1", "S2", "T1", "T2", "C1", "C2", "C3"]
        self.r = dict(
            unit=2,
            after=programme.record_hash(self.study),
            worker="second lead",
            inputs=["S1"],
            evidence=ids,
        )
        self.rounds = [dict(worker="first lead"), self.r]
        self.row = dict(id="A", status="review", rounds=self.rounds)
        self.r["challenge"] = dict(
            path="A",
            unit=2,
            digest=self.r["after"],
            reviewer="critic",
            objection="Duplicate cases",
            method="Checked pairwise equality",
            finding="All distinct",
            prior_work="S1 excludes an endpoint",
            outcome="survives",
            evidence=ids.copy(),
        )
        self.note = novelty.template(self.row, self.study)
        self.note.update(
            claims=["C1", "C2"],
            scope="Closed interval",
            nearest="S1",
            difference="S1 excluded the right endpoint",
            importance="Endpoint changes the bound",
            historian="historian",
            searches=[
                dict(where="Local index", query="closed interval", finding="S1"),
                dict(
                    where="S1 references",
                    query="inclusive bound",
                    finding="S2 excludes both ends",
                ),
            ],
            limits="Only the supplied edition",
            replicator="checker",
            replication="T1",
            method="Counted the complement",
            finding="Five minus two",
            comparison="Matches the T1 count exactly",
            outcome="survives",
        )

    def validate(self, **changes):
        novelty.validate(
            dict(self.note, **changes), "A", self.r, self.study, self.rounds
        )

    def reject(self, *invalid):
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.validate(**change)

    def test_only_the_rechecked_claims_are_covered(self):
        self.validate()
        self.assertEqual(challenge.examined(self.study, self.r), {"C1", "C2", "C3"})
        self.assertEqual(novelty.claims(self.note), {"C1", "C2"})
        self.assertEqual(novelty.claims(None), set())
        self.validate(claims=["C3"], replication="T2")
        self.reject(
            dict(nearest="S2"),
            dict(replication="T2"),
            dict(claims=["C1", "C3"]),
            dict(claims=["C1", "C1"]),
            dict(claims=[{}]),
            dict(claims=[]),
            dict(nearest="C1"),
            dict(replication="S1"),
        )

    def test_the_two_reviews_must_match_the_submission(self):
        self.reject(
            dict(unit=True), dict(unit=1), dict(path="B"), dict(digest="0" * 64)
        )
        with self.assertRaises(ValueError):
            novelty.template(self.row, dict(self.study, changed=True))
        original = self.r.pop("challenge")
        self.reject({})
        for change in [
            dict(unit=1),
            dict(outcome="unresolved"),
            dict(objection="None"),
            dict(evidence=["S1", "T1", "C1"]),
            dict(evidence=["S2", "T1", "C1", "C2"]),
            dict(evidence=["S1", "T2", "C3", "C1", "C2"]),
            dict(evidence=[[]]),
        ]:
            self.r["challenge"] = dict(original, **change)
            self.reject({})
        self.r["challenge"] = original
        self.r["evidence"].remove("T1")
        self.reject({})

    def test_a_challenge_on_another_test_cannot_rescue_the_recheck(self):
        self.r["inputs"].append("T1")
        self.reject({})
        self.r["inputs"].remove("T1")
        for status in ("inconclusive", "failed", "ran"):
            self.study["tests"][0]["status"] = status
            self.reject({})

    def test_review_roles_are_separate_from_each_other_and_past_leads(self):
        self.reject(
            dict(historian=" FIRST  lead "),
            dict(replicator="second lead"),
            dict(replicator="HISTORIAN"),
            dict(historian="Critic"),
            dict(replicator=" critic "),
        )
        self.r["challenge"]["reviewer"] = "First Lead"
        self.reject({})

    def test_only_a_complete_review_can_support_a_candidate(self):
        first, second = self.note["searches"]
        self.validate(searches=[first, dict(first, where="Another index"), second])
        self.reject(
            dict(outcome="known"),
            dict(outcome="unresolved"),
            dict(extra="private"),
            dict(searches=[first]),
            dict(searches=[first, dict(second, query="CLOSED  interval")]),
            dict(searches=[first, dict(second, where="")]),
            dict(searches=[first, dict(second, finding="unknown")]),
            dict(searches=[first, dict(second, private="excerpt")]),
            dict(importance=self.note["difference"]),
            dict(finding=self.note["comparison"]),
            dict(limits="N/A"),
        )
        for key in (
            "scope",
            "difference",
            "importance",
            "limits",
            "method",
            "finding",
            "comparison",
        ):
            self.reject({key: " "})


class DiscoveryCLI(unittest.TestCase):
    def pt(self, *args, ok=True):
        run = subprocess.run(
            [sys.executable, "-IB", SCRIPT, *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertNotIn("Traceback", run.stderr)
        self.assertEqual(
            run.returncode, 0 if ok else 2, str(args) + run.stderr + run.stdout
        )
        return run.stdout if ok else run.stderr

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pt("discover", "lab", "City temperatures", "--limit", "1")
        profile = json.loads(self.pt("onboard", "lab"))["template"]
        self.choices = self.root / "choices.json"
        self.choices.write_text(json.dumps(dict(profile, objective="discover")))
        self.pt("onboard", "lab", self.choices)
        self.pt("path", "lab", "A", "Shade?", "--why", "No afternoon readings")
        self.unit = "--unit", "1"
        self.manifest = self.root / "lab/programme.json"
        self.review = self.root / "packet/review.json"
        self.extra = self.root / "packet/novelty.json"

    def submit(self):
        brief = self.pt(
            "take",
            "lab",
            "A",
            "lead",
            "--rival",
            "Clock drift",
            "--test",
            "Compare adjacent sensors",
            "--stop-if",
            "Simultaneous changes",
        )
        self.assertEqual(json.loads(brief)["unit"], 1)
        records = {
            "sources": dict(id="S1", title="Station log", locator="Row 4", note="Noon"),
            "tests": dict(
                id="T1",
                hypothesis="Sensors agree",
                method="Pair records",
                command="By hand",
                status="observed",
                result="Two degrees apart",
                evidence=["S1"],
            ),
            "claims": dict(
                id="C1",
                text="Shaded sensor was cooler",
                status="observed",
                limits="Single day",
                evidence=["T1"],
            ),
        }
        for group, data in records.items():
            (self.root / "item.json").write_text(json.dumps(data))
            self.pt(*self.unit, "add", "lab/paths/A", group, "item.json")
        self.pt(
            *self.unit,
            "submit",
            "lab",
            "A",
            "--coverage",
            "One afternoon",
            "--remaining",
            "Other stations",
            "--novelty",
            "S1 only reports noon",
            "--next",
            "Repeat in winter",
            "--evidence",
            "S1",
            "T1",
            "C1",
        )

    def packet(self):
        self.pt(*self.unit, "challenge", "lab", "A", "packet")
        review = json.loads(self.review.read_text())
        extra = json.loads(self.extra.read_text())
        for key in ("path", "unit", "digest"):
            self.assertEqual(review[key], extra[key])
        self.assertFalse(extra["outcome"])
        review.update(
            reviewer="critic",
            objection="Clock drift",
            method="Checked time signals",
            finding="Synchronized",
            prior_work="S1 covers noon",
            outcome="survives",
            evidence=["S1", "T1", "C1"],
        )
        self.review.write_text(json.dumps(review))
        extra.update(
            claims=["C1"],
            nearest="S1",
            scope="One station",
            difference="Afternoon observations",
            importance="Changes the daily peak",
            historian="historian",
            searches=[
                dict(where="Local index", query="sensor bias", finding="S1"),
                dict(where="Station log", query="shade", finding="Only noon compared"),
            ],
            limits="One district",
            replicator="checker",
            replication="T1",
            method="Matched readings by position",
            finding="Difference of two degrees",
            comparison="Agrees exactly with T1",
            outcome="survives",
        )
        self.extra.write_text(json.dumps(extra))
        return extra

    def test_candidate_requires_both_reviews_and_cannot_be_reused_in_a_fork(self):
        before = self.manifest.read_bytes()
        self.assertIn("--stop-if", self.pt("take", "lab", "A", "lead", ok=False))
        self.assertEqual(self.manifest.read_bytes(), before)
        self.submit()
        extra = self.packet()
        before = self.manifest.read_bytes()
        decide = ("decide", "lab", "A", "candidate", "--next", "Inspect winter")
        skeptic = ("--challenge", self.review)
        others = ("--novelty-check", self.extra)
        self.pt(*self.unit, *decide, *skeptic, ok=False)
        self.pt(*self.unit, *decide, *others, ok=False)
        self.pt("--unit", "2", *decide, *skeptic, *others, ok=False)
        self.extra.write_text(json.dumps(dict(extra, unit=2)))
        self.pt(*self.unit, *decide, *skeptic, *others, ok=False)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.extra.write_text(json.dumps(extra))
        self.pt(*self.unit, *decide, *skeptic, *others)
        self.pt("finish", "lab", "One day only")
        brief = json.loads(self.pt("manuscript", "lab"))
        self.assertEqual(
            brief["interest"], json.loads(self.manifest.read_text())["interest"]
        )
        self.assertEqual(brief["candidates"]["A:C1"]["nearest"], "A:S1")
        for field in ("scope", "importance"):
            self.assertEqual(brief["candidates"]["A:C1"][field], extra[field])
        draft = brief["template"]
        draft["paper"] = dict(
            title="Example",
            abstract="Shade [A:C1].",
            authors=["Analyst"],
            sections=[dict(title="Data", body="Station observations.")],
            limitations=["Single day [A:S1]."],
            questions=["Winter?"],
        )
        file = self.root / "paper.json"
        file.write_text(json.dumps(draft))
        self.assertIn(
            "nearest work", self.pt("manuscript", "lab", "--check", file, ok=False)
        )
        draft["paper"]["sections"][0]["body"] = "Station observations [A:S1]."
        file.write_text(json.dumps(draft))
        self.pt("export", "lab", "edition", "--paper", file, "--no-pdf", "--tex-only")
        self.pt("verify", "edition")
        self.assertIn(
            extra["difference"], (self.root / "edition/paper.html").read_text()
        )
        self.assertEqual(
            json.loads((self.root / "edition/pack.json").read_text())[
                "discovery_claims"
            ],
            ["A:C1"],
        )
        self.pt("export", "lab", "pack", "--no-pdf")
        self.pt("verify", "pack")
        saved = json.loads((self.root / "pack/programme.json").read_text())
        self.assertEqual(saved["paths"][0]["rounds"][0]["novelty_check"], extra)
        (hit,) = json.loads(self.pt("recall", "pack", "sensor bias"))["hits"]
        self.assertEqual((hit["unit"], hit["field"]), (1, "query"))
        trace = json.loads(self.pt("verify", "pack", "--trace", "A:C1"))
        self.assertEqual(trace["reviews"][0]["novelty_check"], extra)
        self.pt("fork", "pack", "child", "Winter?", "--limit", "1")
        self.pt("onboard", "child", self.choices)
        self.assertIn(
            "novelty check", self.pt("finish", "child", "Inherited", ok=False)
        )
        self.pt("stop", "child", "No winter samples")

    def test_switching_objective_cannot_weaken_a_pending_review(self):
        self.submit()
        (self.root / "change.json").write_text(json.dumps(dict(objective="explore")))
        self.pt("onboard", "lab", "change.json", "--patch")
        self.packet()
        decide = (*self.unit, "decide", "lab", "A")
        review = ("--challenge", self.review, "--next", "Find other stations")
        self.assertIn(
            "--novelty-check", self.pt(*decide, "candidate", *review, ok=False)
        )
        note = json.loads(self.review.read_text())
        note.update(
            outcome="known",
            finding="S1 already reports this difference",
            prior_work="The afternoon column in row 4 uses a different time zone",
        )
        self.review.write_text(json.dumps(note))
        self.pt(*decide, "known", *review, "--novelty-check", self.extra, ok=False)
        self.pt(*decide, "known", *review)
        self.pt("onboard", "lab", self.choices)
        self.pt("finish", "lab", "Prior work", ok=False)
        self.pt("stop", "lab", "Prior work settles the only day checked")
        self.pt("export", "lab", "report", "--no-pdf")
        self.pt("verify", "report")
        report = json.loads((self.root / "report/programme.json").read_text())
        self.assertEqual(report["status"], "stopped")
        self.assertEqual(report["paths"][0]["status"], "known")
