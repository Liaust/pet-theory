"""A direction should be challengeable and recoverable without the originating chat."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pet_theory import directions, programme, workspace

SCRIPT = Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"
DESIGN = [
    "--rival",
    "A late clock",
    "--test",
    "Check sunrise as a control",
    "--stop-if",
    "A time shift explains both transitions",
]


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run_pt("discover", "lab", "Light in the city", "--limit", "2")

    def run_pt(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, "-IB", SCRIPT, *args],
            text=True,
            capture_output=True,
            timeout=10,
            cwd=self.root,
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(
            proc.returncode, 0 if ok else 2, str(args) + proc.stderr + proc.stdout[:300]
        )
        return proc.stdout if ok else proc.stderr

    def weigh(self, *args, lab="lab"):
        return json.loads(self.run_pt("weigh", lab, *args))

    def onboard(self, lab="lab"):
        profile = json.loads(self.run_pt("onboard", lab))["template"]
        (self.root / "choices.json").write_text(json.dumps(profile))
        self.run_pt("onboard", lab, "choices.json")

    def test_turn_includes_current_permissions_only_on_request(self):
        blank = self.weigh("--turn")
        self.assertIsNone(blank["permissions"])
        self.assertEqual(blank["step"], "onboard")
        self.onboard()
        plain = self.weigh()
        self.assertNotIn("permissions", plain)
        turn = self.weigh("--turn")
        self.assertEqual(
            turn["permissions"], json.loads((self.root / "choices.json").read_text())
        )
        self.assertEqual(turn["allowance"]["remaining_pdfs"], 0)
        self.assertEqual(turn["used"], 0)
        self.assertIsNone(turn["driver"])
        self.assertEqual({key: turn[key] for key in plain}, plain)

    def test_choice_survives_review_and_handoff(self):
        self.assertEqual(self.weigh()["step"], "onboard")
        self.onboard()
        first_turn = self.weigh("--turn", "--brief")
        self.assertEqual(first_turn["step"], "discover")
        self.assertIn("pt path", " ".join(first_turn["reminders"]))
        self.assertIn(
            "Survey prior work", json.loads(self.run_pt("resume", "lab"))["next"]
        )
        self.run_pt("weigh", "lab", "--limit", "0", ok=False)
        self.run_pt("weigh", "lab", "--offset", "-1", ok=False)
        proposal = ["path", "lab", "A", "Shadow?", "--why", "One transition"]
        self.run_pt(*proposal, "--test", "Partial plan", ok=False)
        self.assertFalse((self.root / "lab/paths/A").exists())
        self.run_pt(*proposal, *DESIGN)
        pending = self.weigh("--turn", "--brief")
        self.assertEqual(pending["used"], 0)
        self.assertEqual(pending["assigned"], [])
        self.assertEqual(pending["choices"][0]["design"]["test"], DESIGN[3])
        self.assertNotIn("pt path", " ".join(pending["reminders"]))
        self.run_pt("path", "lab", "B", "Cloud cover?", "--why", "Different mechanism")
        before = (self.root / "lab/programme.json").read_bytes()
        choices = self.weigh("--limit", "1")
        self.assertEqual(choices["window"]["choices"], 2)
        self.assertEqual(self.weigh("--offset", "1")["choices"][0]["id"], "B")
        self.assertEqual(before, (self.root / "lab/programme.json").read_bytes())
        self.assertEqual(choices["step"], "compare")
        design = choices["choices"][0]["design"]
        self.assertEqual(design["rival"], "A late clock")
        self.run_pt(
            "take", "lab", "A", "lead", "--test", "Partial replacement", ok=False
        )
        first = json.loads(self.run_pt("take", "lab", "A", "lead"))
        self.assertEqual(first["design"], design)
        self.assertEqual(first["unit"], 1)
        self.assertEqual(self.weigh()["step"], "reconcile")
        for group, record in [
            (
                "sources",
                dict(id="S1", title="Clock", locator="Row 1", note="Synthetic example"),
            ),
            (
                "tests",
                dict(
                    id="T1",
                    hypothesis="Late",
                    method="Compare",
                    command="Hand check",
                    status="inconclusive",
                    result="No timestamp",
                    evidence=["S1"],
                ),
            ),
        ]:
            (self.root / "data.json").write_text(json.dumps(record))
            self.run_pt("--unit", "1", "add", "lab/paths/A", group, "data.json")
        self.run_pt(
            "--unit",
            "1",
            "submit",
            "lab",
            "A",
            "--coverage",
            "One row",
            "--remaining",
            "Missing calibration",
            "--novelty",
            "Untested",
            "--next",
            "Look for a second clock",
            "--evidence",
            "T1",
            "S1",
        )
        waiting = self.weigh()
        self.assertEqual(waiting["step"], "review")
        self.assertEqual(waiting["returns"][0]["design"], design)
        self.assertEqual(waiting["returns"][0]["opening"], "One transition")
        self.assertEqual(
            waiting["returns"][0]["new_tests"],
            [
                dict(
                    id="T1",
                    hypothesis="Late",
                    status="inconclusive",
                    result="No timestamp",
                )
            ],
        )
        decision = [
            "--by",
            "critic",
            "--review",
            "Rival survives",
            "--next",
            "Compare calibration files",
        ]
        self.run_pt(
            "--unit", "1", "decide", "lab", "A", "exhausted", *decision, ok=False
        )
        self.run_pt("--unit", "1", "decide", "lab", "A", "continue", *decision)
        choice = self.weigh()["choices"][0]
        self.assertEqual(choice["previous_test"], design)
        self.assertNotIn("design", choice)
        self.assertEqual(self.weigh()["recent"][0]["next"], "Compare calibration files")
        self.run_pt("take", "lab", "A", "lead", "--learn-from", "A", ok=False)
        self.run_pt(
            "take",
            "lab",
            "A",
            "lead",
            "--rival",
            "A bad sensor",
            "--test",
            "Swap devices",
            "--stop-if",
            "Error follows the device",
        )
        self.run_pt(
            "--unit", "2", "interrupt", "lab", "A", "Host idle", "--confirmed-idle"
        )
        self.assertEqual(self.weigh()["step"], "report")
        self.run_pt("pause", "lab", "Try cloud records next")
        self.assertEqual(self.weigh()["step"], "closed")
        self.run_pt("export", "lab", "out", "--no-pdf")
        self.run_pt("verify", "out")
        self.assertIn("A bad sensor", (self.root / "out/index.html").read_text())
        self.run_pt("fork", "out", "again", "Other sites?", "--limit", "1")
        self.assertEqual(self.weigh(lab="again")["step"], "onboard")
        self.onboard("again")
        self.assertEqual(
            self.weigh(lab="again")["prior_scope"], "Try cloud records next"
        )
        a = json.loads(self.run_pt("show", "again", "A"))
        self.assertEqual(a["rounds"][0]["design"], design)
        self.assertEqual(a["rounds"][1]["design"]["rival"], "A bad sensor")
        self.run_pt(
            "path", "again", "C", "Another city?", "--why", "Calibration station"
        )
        self.assertEqual(
            self.weigh(lab="again")["prior_scope"], "Try cloud records next"
        )
        self.run_pt("take", "again", "C", "lead", "--learn-from", "B", ok=False)
        handoff = json.loads(
            self.run_pt("take", "again", "C", "lead", "--learn-from", "A")
        )
        self.assertEqual(handoff["unit"], 3)
        self.assertEqual(handoff["prior_evidence"], [])
        self.assertEqual(handoff["related_review"]["unit"], 2)
        self.assertEqual(handoff["related_review"]["objection"], a["review"])
        self.assertEqual(handoff["related_review"]["digest"], a["digest"])
        self.run_pt(
            "--unit", "3", "interrupt", "again", "C", "Worker idle", "--confirmed-idle"
        )
        self.run_pt("pause", "again", "Try another city")
        self.run_pt("export", "again", "third", "--no-pdf")
        self.run_pt("verify", "third")
        html = (self.root / "third/index.html").read_text()
        self.assertIn('Uses the review of <a href="#path-0">A</a> · unit 2', html)
        self.assertLess(
            html.index('<article id="path-2"'), html.index('<article id="path-0"')
        )
        self.assertNotIn('href="report.pdf"', html)

    def test_objection_crosses_paths_without_turning_into_new_evidence(self):
        self.onboard()
        for key in ["A", "B"]:
            self.run_pt("path", "lab", key, key + "?", "--why", "Check time")
        self.run_pt("take", "lab", "A", "lead")
        source = dict(id="S1", title="Clock", locator="Row 1", note="Calibration")
        (self.root / "source.json").write_text(json.dumps(source))
        self.run_pt("--unit", "1", "add", "lab/paths/A", "sources", "source.json")

        def submit(unit, path, *ids):
            self.run_pt(
                "--unit",
                unit,
                "submit",
                "lab",
                path,
                "--coverage",
                "One row",
                "--remaining",
                "More cities",
                "--novelty",
                "Unclear",
                "--next",
                "Check another clock",
                "--evidence",
                *ids,
            )

        submit("1", "A", "S1")
        self.run_pt("take", "lab", "B", "other", "--learn-from", "A", ok=False)
        self.run_pt("--unit", "1", "challenge", "lab", "A", "review")
        note = self.root / "review/review.json"
        report = json.loads(note.read_text())
        report.update(
            reviewer="reviewer",
            objection="Clock drift",
            method="Checked the calibration date",
            finding="The calibration predates the observation",
            prior_work="S1 only covers the first day",
            outcome="unresolved",
            evidence=["S1"],
        )
        note.write_text(json.dumps(report))
        self.run_pt(
            "--unit",
            "1",
            "decide",
            "lab",
            "A",
            "paused",
            "--challenge",
            str(note),
            "--next",
            "Check B",
        )
        self.assertEqual(self.weigh()["recent"][0]["objection"], "Clock drift")
        packet = json.loads(
            self.run_pt("take", "lab", "B", "other", "--learn-from", "A")
        )
        self.assertEqual(packet["related_review"]["objection"], "Clock drift")
        self.assertEqual(packet["related_review"]["response"], report["finding"])
        self.assertEqual(packet["related_review"]["prior_work"], report["prior_work"])
        self.assertEqual(packet["related_review"]["evidence"], ["S1"])
        self.assertEqual(packet["prior_evidence"], [])
        self.run_pt("--unit", "2", "add", "lab/paths/B", "sources", "source.json")
        submit("2", "B", "S1")
        result = self.weigh()["returns"][0]
        self.assertEqual(result["related_review"], packet["related_review"])
        self.assertEqual(result["fresh_ids"], ["S1"])
        manifest = self.root / "lab/programme.json"
        data = json.loads(manifest.read_text())
        data["paths"][1]["rounds"][0]["learned_from"] = 2
        manifest.write_text(json.dumps(data))
        self.assertIn("earlier reviewed unit", self.run_pt("weigh", "lab", ok=False))

    def test_prior_review_can_change_without_a_new_evidence_digest(self):
        root = self.root / "relay"
        p = programme.new(root, "Light in the city", 4, guided=False)
        for key in ["A", "B"]:
            programme.path(root, p, key, key + "?", "Check time")
        programme.save(root, p)

        def interrupt(path, unit, *args):
            self.run_pt("take", "relay", path, "lead", *args)
            self.run_pt(
                "--unit", unit, "interrupt", "relay", path, "Idle", "--confirmed-idle"
            )

        interrupt("A", "1")
        self.run_pt(
            "path", "relay", "C", "Compare?", "--why", "Control", "--origin", "A"
        )
        interrupt("B", "2", "--learn-from", "A")
        self.run_pt("reopen", "relay", "A", "New clock")
        interrupt("A", "3")
        self.run_pt("reopen", "relay", "B", "New site")
        a = json.loads(self.run_pt("show", "relay", "A"))
        self.assertEqual(a["rounds"][0]["after"], a["digest"])
        b, c = self.weigh(lab="relay")["choices"]
        self.assertTrue(c["recheck_origin"])
        self.assertEqual(
            c["ambiguous_origin"], dict(path="A", matching_units=2, first=1, last=3)
        )
        self.assertNotIn("prior_checks", c)
        self.assertTrue(
            json.loads(self.run_pt("resume", "relay"))["paths"][-1]["revisit_origin"]
        )
        (prior,) = b["prior_checks"]
        self.assertEqual((prior["path"], prior["unit"]), ("A", 1))
        self.assertTrue(prior["recheck"])
        self.assertCountEqual(prior["via"], ["learned_from", "changed_link"])

    def test_old_challenge_and_same_plan_survive_newer_rounds_and_paging(self):
        root = self.root / "long"
        p = programme.new(root, "Light in the city", 32, guided=False)
        row = programme.path(root, p, "A", "Shadow?", "One transition")
        folder = root / "paths/A"
        study = json.loads((folder / "research.json").read_text())
        plan = dict(rival=DESIGN[1], test=DESIGN[3], stop_if=DESIGN[5])
        for number in range(1, 31):
            programme.take(p, row, study, "lead", plan if number == 1 else None)
            key = f"S{number}"
            study["sources"].append(
                dict(id=key, title="Clock", locator=f"Day {number}", note="Calibration")
            )
            workspace.save(folder, study, "Observation", key)
            programme.submit(row, study, [key], key, "More days", "Local", "Repeat")
            review = "Missing the second clock" if number == 1 else "Read the clock"
            if number == 1:
                last = row["rounds"][-1]
                last["challenge"] = dict(
                    path="A",
                    unit=1,
                    digest=last["after"],
                    reviewer="critic",
                    objection="Could the clock be late?",
                    method="Checked log",
                    finding=review,
                    prior_work="S1 covers one clock",
                    outcome="unresolved",
                    evidence=[key],
                )
            programme.decide(row, study, "continue", "critic", review, "Next day")
            if number == 1:
                child = programme.path(
                    root, p, "B", "Another city?", "New sensor", priority=1, origin="A"
                )
                child["design"] = dict(plan, test="CHECK  sunrise as a control")
        programme.save(root, p)
        before = (root / "programme.json").read_bytes()
        page = self.weigh("--limit", "1", lab="long")
        choice = page["choices"][0]
        self.assertEqual(choice["id"], "B")
        self.assertTrue(choice["recheck_origin"])
        self.assertEqual(page["recent"][0]["unit"], 30)
        (prior,) = choice["prior_checks"]
        self.assertEqual(prior["unit"], 1)
        self.assertTrue(prior["recheck"])
        self.assertCountEqual(prior["via"], ["origin", "same_test_wording"])
        self.assertEqual(prior["objection"], "Could the clock be late?")
        self.assertEqual(prior["prior_work"], "S1 covers one clock")
        second = self.weigh("--limit", "1", "--offset", "1", lab="long")
        self.assertEqual(second["choices"][0]["prior_checks"][0]["via"], ["challenge"])
        self.assertEqual(before, (root / "programme.json").read_bytes())

        # Independent repeats are legitimate. Keep the prior verdict out of the brief.
        packet = json.loads(self.run_pt("take", "long", "B", "blind"))
        self.assertIsNone(packet["related_review"])
        self.assertNotIn("prior_checks", packet)
        self.run_pt(
            "--unit",
            "31",
            "submit",
            "long",
            "B",
            "--coverage",
            "One day",
            "--remaining",
            "Bad timestamp",
            "--novelty",
            "Unknown",
            "--next",
            "Retry",
        )
        returned = self.weigh(lab="long")["returns"][0]
        self.assertEqual(returned["prior_checks"], [prior])
        self.assertEqual(returned["fresh_ids"], [])

    def test_uncited_sample_keeps_an_old_contradiction_and_bounds_text(self):
        tests = [
            dict(id=str(n), hypothesis="H" * 181, status="observed", result="R" * 181)
            for n in range(10)
        ]
        tests[0]["status"] = "contradicted"
        tests[-1]["status"] = "contradicted"
        others = directions._other_tests({"tests": tests}, {"9"})
        self.assertEqual(others["count"], 9)
        self.assertEqual([t["id"] for t in others["sample"]], ["8", "7", "0"])
        self.assertEqual(others["sample"][-1]["result"], "R" * 179 + "…")
        self.assertIsNone(
            directions._other_tests({"tests": tests}, {str(n) for n in range(10)})
        )

    def test_interpretations_are_search_leads(self):
        claims = [
            dict(
                id=f"K{i}",
                work=f"W{i}",
                text=f"Result {i}",
                scope="Daylight only",
                locator="p. 7",
                other="private",
            )
            for i in [1, 2, 3]
        ]
        links = [
            {"from": "K1", "to": "K2", "relation": "supports", "note": "Agreement"},
            {
                "from": "K3",
                "to": "K2",
                "relation": "contradicts",
                "note": "Check units",
            },
        ]
        data = dict(claims=claims, links=links)
        first = directions.leads(data, 1, 0)[0]
        self.assertEqual(first["source"]["id"], "K3")
        self.assertNotIn("other", first["source"])
        self.assertEqual(first["target"]["locator"], "p. 7")
        self.assertEqual(directions.leads(data, 1, 1)[0]["relation"], "supports")
        self.assertEqual(data["links"][0]["relation"], "supports")

    def test_review_picks_only_same_revision_and_prioritizes_objections(self):
        data = dict(
            works=[dict(id="W1", sha256="v2", url="same"), dict(id="W2", url="other")],
            claims=[
                dict(id="K1", work="W1"),
                dict(id="K2", work="W2"),
                dict(id="K3", work="W2"),
            ],
            links=[
                {"from": "K2", "to": "K1", "relation": r, "note": "n" * 800}
                for r in ("supports", "extends", "qualifies", "contradicts")
            ]
            + [{"from": "K2", "to": "K3", "relation": "contradicts", "note": "other"}],
        )
        refs = [dict(id="S1", sha256="v1", url="same"), dict(id="S2", url="other")]
        self.assertIsNone(directions.literature_checks(data, refs))
        checks = directions.literature_checks(data, refs + [dict(id="S3", sha256="v2")])
        self.assertEqual(checks["same_revision"], {"S3": "W1"})
        self.assertEqual(checks["total_links"], 4)
        self.assertEqual(len(checks["links"]), 3)
        self.assertEqual(checks["links"][0]["relation"], "contradicts")
        self.assertLess(len(checks["links"][0]["note"]), 300)
        self.assertEqual(len(data["links"][0]["note"]), 800)
