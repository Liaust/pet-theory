"""A fresh turn sees one decision, all outstanding work and the original evidence."""

import fcntl
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pet_theory import onboarding, programme, workspace
from pet_theory.model import read

SCRIPT = Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"


class Brief(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "lab"
        self.p = programme.new(self.root, "Does daylight shift?", 5)

    def call(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, "-IB", SCRIPT, *args],
            text=True,
            capture_output=True,
            cwd=self.root.parent,
            timeout=10,
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        return proc.stdout if ok else proc.stderr

    def turn(self, *args):
        return json.loads(self.call("weigh", "lab", "--turn", *args))

    def test_no_implicit_authority_or_relaxed_checks(self):
        blank = self.turn("--brief")
        self.assertEqual(blank, self.turn())
        self.assertIsNone(blank["permissions"])
        for flag, value in (("--limit", "0"), ("--limit", "21"), ("--offset", "-1")):
            self.call("weigh", "lab", "--turn", "--brief", flag, value, ok=False)
        with (self.root / "private/lock").open("a") as owner:
            fcntl.flock(owner, fcntl.LOCK_EX)
            error = self.call("weigh", "lab", "--turn", "--brief", ok=False)
            self.assertIn("Coordinator busy", error)

    def test_comparison_keeps_all_three_choices_and_their_objections(self):
        onboarding.store(self.root, self.p["id"], dict(onboarding.TEMPLATE, code=True))
        row = programme.path(self.root, self.p, "A", "A?", "Shared clock")
        study = read(self.root / "paths/A/research.json")
        programme.take(self.p, row, study, "lead")
        programme.submit(row, study, [], "Log missing", "Drift", "Unclear", "Check log")
        programme.decide(row, study, "paused", "critic", "Check clock", "Get log")
        for key in "BCD":
            programme.path(self.root, self.p, key, key + "?", "Control", origin="A")
        programme.save(self.root, self.p)
        brief = self.turn("--brief")
        self.assertEqual(brief, self.turn())
        self.assertEqual(len(brief["choices"]), 3)
        self.assertEqual(
            brief["choices"][2]["prior_checks"][0]["objection"], "Check clock"
        )
        self.assertNotIn(
            "permissions", json.loads(self.call("weigh", "lab", "--brief"))
        )

    def pending_work(self):
        profile = dict(
            onboarding.TEMPLATE,
            objective="discover",
            options=["trust-nothing"],
            delegate=True,
            max_workers=2,
        )
        onboarding.store(self.root, self.p["id"], profile)
        design = dict(
            rival="Late clock", test="Compare sunrise", stop_if="Clocks agree"
        )
        for key in "ABCDE":
            row = programme.path(self.root, self.p, key, key + "?", "Check clocks")
            folder = self.root / "paths" / key
            study = read(folder / "research.json")
            programme.take(self.p, row, study, "lead-" + key, design)
            study["sources"].append(dict(id="S", title="Log", locator="p. 1", note=key))
            test = dict(
                id="T",
                hypothesis="Clock drift",
                method="Compare",
                evidence=["S"],
                status="planned",
                command="By hand",
            )
            if key in "ABC":
                test.update(status="inconclusive", result="±1 minute\n" + key)
            study["tests"].append(test)
            workspace.save(folder, study, "Next", "Verify calibration")
            if key in "ABC":
                programme.submit(
                    row, study, ["S", "T"], "Day 1", "Day 2", "Log", "Repeat"
                )
        programme.save(self.root, self.p)

    def test_page_only_the_decision_even_when_other_units_are_open(self):
        self.pending_work()
        before = (self.root / "programme.json").read_bytes()
        full = self.turn()
        self.assertEqual(full["pending_review"], ["A", "B", "C"])
        self.assertEqual(len(full["returns"]), 3)
        self.assertEqual(full["assigned"], ["D", "E"])
        self.assertEqual(full["units_left"], 0)
        self.assertEqual(self.turn("--brief"), dict(full, returns=full["returns"][:1]))
        self.assertEqual(self.turn("--brief", "--limit", "3"), full)
        self.assertEqual(
            self.turn("--brief", "--offset", "1")["returns"], full["returns"][1:2]
        )
        evidence = json.loads(self.call("show", "lab", "A:T"))
        test = full["returns"][0]["new_tests"][0]
        self.assertEqual({k: evidence["record"][k] for k in test}, test)
        self.assertEqual((self.root / "programme.json").read_bytes(), before)

    def test_uncertain_host_and_locked_notebook(self):
        self.pending_work()
        receipt = self.root / "private/driver.json"
        receipt.write_text(json.dumps(dict(turn="a" * 32, status="running")))
        with (self.root / "paths/D/private/lock").open("a") as worker:
            fcntl.flock(worker, fcntl.LOCK_EX)
            brief = self.call("weigh", "lab", "--turn", "--brief")
            normal = self.call("weigh", "lab", "--turn")
            self.assertLess(len(brief), len(normal))
            state = json.loads(brief)
            self.assertEqual(state, json.loads(normal))
            self.assertEqual(state["driver"]["status"], "uncertain")
            self.assertEqual(state["step"], "reconcile")
            self.assertTrue(state["recovery"][0]["study_locked"])
