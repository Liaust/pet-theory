"""A direction should be challengeable and recoverable without the originating chat."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pet_theory import directions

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
        self.assertEqual(self.weigh()["step"], "discover")
        self.assertIn(
            "Survey prior work", json.loads(self.run_pt("resume", "lab"))["next"]
        )
        self.run_pt("weigh", "lab", "--limit", "0", ok=False)
        self.run_pt("weigh", "lab", "--offset", "-1", ok=False)
        proposal = ["path", "lab", "A", "Shadow?", "--why", "One transition"]
        self.run_pt(*proposal, "--test", "Partial plan", ok=False)
        self.assertFalse((self.root / "lab/paths/A").exists())
        self.run_pt(*proposal, *DESIGN)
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
        self.assertEqual(
            waiting["returns"][0]["new_tests"], [dict(id="T1", status="inconclusive")]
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
        self.run_pt(
            "--unit",
            "1",
            "decide",
            "lab",
            "A",
            "paused",
            "--review",
            "Clock drift",
            "--by",
            "reviewer",
            "--next",
            "Check B",
        )
        packet = json.loads(
            self.run_pt("take", "lab", "B", "other", "--learn-from", "A")
        )
        self.assertEqual(packet["related_review"]["objection"], "Clock drift")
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
