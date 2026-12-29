"""Public CLI checks, including independent assignments and mid-run recovery."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

BASE = Path(__file__).resolve().parents[1]
PT = [sys.executable, "-IB", str(BASE / "skills/pet-theory/scripts/pet.py")]


class ProgrammeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.root = self.temp / "Programme one"
        self.a = self.root / "paths" / "A"
        self.call("discover", self.root, "Curious, no question yet", "--limit", "2")
        form = json.loads(self.call("onboard", self.root))
        path = self.temp / "choices.json"
        path.write_text(
            json.dumps(dict(form["template"], code=True, delegate=True, max_workers=2))
        )
        self.call("onboard", self.root, path)
        self.add("A")

    def call(self, *args, ok=True, unit=None):
        command = PT + ([] if unit is None else ["--unit", str(unit)])
        proc = subprocess.run(
            [*command, *args], text=True, capture_output=True, timeout=10
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(
            proc.returncode, 0 if ok else 2, proc.stderr + " " + proc.stdout
        )
        return proc.stdout if ok else proc.stderr

    def add(self, key, *extras, ok=True):
        return self.call(
            "path",
            self.root,
            key,
            "Test " + key,
            "--why",
            "Different mechanism",
            *extras,
            ok=ok,
        )

    def state(self):
        return json.loads(self.call("resume", self.root))

    def register(self, group, record, unit=1, ok=True):
        payload = self.temp / "input.json"
        payload.write_text(json.dumps(record))
        return self.call("add", self.a, group, payload, unit=unit, ok=ok)

    def submit(self, *evidence, unit=1, ok=True, novelty="Search on the named subset"):
        return self.call(
            "submit",
            self.root,
            "A",
            "--coverage",
            "All three finite cases",
            "--remaining",
            "Larger domains",
            "--novelty",
            novelty,
            "--next",
            "Test four cases",
            "--evidence",
            *evidence,
            unit=unit,
            ok=ok,
        )

    def decide(self, status, by="reader", unit=1, ok=True):
        return self.call(
            "decide",
            self.root,
            "A",
            status,
            "--by",
            by,
            "--review",
            "Checked prediction",
            "--next",
            "Try an independent model",
            unit=unit,
            ok=ok,
        )

    def evidence(self):
        self.register(
            "sources",
            dict(id="S1", title="Prior model", locator="Sec 1", note="Finite"),
        )
        self.register(
            "tests",
            dict(
                id="T1",
                hypothesis="Three cases",
                method="Enumeration",
                command="Check by hand",
                status="observed",
                result="Three",
                evidence=["S1"],
            ),
        )
        self.register(
            "claims",
            dict(
                id="C1",
                text="Three",
                status="observed",
                limits="Finite",
                evidence=["T1"],
            ),
        )

    def test_show_evidence_before_a_lead_submits(self):
        self.call("take", self.root, "A", "lead")
        self.evidence()
        local = json.loads(self.call("show", self.a, "T1"))
        view = json.loads(self.call("show", self.root, "A:T1"))
        self.assertEqual(view["record"], local["record"])
        self.assertEqual(view["reviewed_in"], [])
        self.submit("T1", "C1")
        self.decide("continue")
        self.call("take", self.root, "A", "successor")
        view = json.loads(self.call("show", self.root, "A:T1"))
        self.assertEqual(view["reviewed_in"], [1])
        self.assertEqual(view["status"], "assigned")
        self.assertEqual(self.state()["used"], 2)

    def test_budget_and_stale_assignment(self):
        self.add("a", ok=False)
        self.add("../outside", ok=False)
        self.add("B", "--priority", "1")
        self.assertEqual(self.state()["ready"], ["B", "A"])
        for i, k in enumerate("AB", 1):
            self.assertEqual(
                json.loads(self.call("take", self.root, k, "lead" + k))["unit"], i
            )
        self.call("take", self.root, "A", "duplicate", ok=False)
        self.call("checkpoint", self.a, "Wrong lead", ok=False, unit=2)
        self.call("checkpoint", self.a, "No lead", ok=False)
        self.call("checkpoint", self.a, "Valid update", unit=1)
        self.call("pause", self.root, "not settled", ok=False)
        self.call(
            "interrupt", self.root, "B", "host checked", "--confirmed-idle", unit=2
        )
        self.submit()
        self.assertEqual(self.state()["review"], ["A"])
        self.decide("blocked")
        self.call("reopen", self.root, "A", "New methods")
        self.call("take", self.root, "A", "lead", ok=False)
        self.call("stop", self.root, "No result")
        self.call("restart", self.root, "More work", ok=False)
        self.call("restart", self.root, "Authorized", "--extra", "1")
        self.call("take", self.root, "A", "replacement")
        self.submit(unit=1, ok=False)
        self.submit(unit=3)
        self.decide("paused", unit=3)
        self.assertEqual(self.state()["used"], 3)

    def test_no_decision_without_evidence(self):
        self.call("take", self.root, "A", "researcher")
        self.submit("missing", ok=False)
        self.submit()
        for verdict in ("refuted", "known", "candidate", "exhausted", "continue"):
            self.decide(verdict, ok=False)
        self.decide("paused")
        self.call("finish", self.root, "bad", ok=False)
        self.call("stop", self.root, "Nothing established")
        self.assertEqual(self.state()["status"], "stopped")

    def test_candidate_review(self):
        self.call("take", self.root, "A", "researcher")
        self.evidence()
        self.submit("T1", "C1", "S1")
        self.decide("candidate", "Researcher", ok=False)
        self.decide("candidate")
        self.call("finish", self.root, "Reviewed with explicit limitations")
        self.assertEqual(self.state()["status"], "complete")
        self.call("take", self.root, "A", "overrun", ok=False)

    def test_challenge_is_scoped_and_bound_to_the_actual_test(self):
        self.add("B")
        self.call(
            "take",
            self.root,
            "A",
            "lead",
            "--rival",
            "A counting error",
            "--test",
            "List the states",
            "--stop-if",
            "Repeated value",
        )
        self.evidence()
        (self.a / "files/proof.txt").write_text("1 2 3")
        self.call("asset", self.a, "F", "proof.txt", "Enumeration", unit=1)
        (self.a / "files/draft").write_text("private draft")
        packet = self.temp / "outside review"
        self.call("challenge", self.root, "A", packet, unit=1, ok=False)
        self.submit("T1", "C1", "S1")
        manifest = self.root / "programme.json"
        frozen = manifest.read_bytes()
        self.call("challenge", self.root, "A", packet, unit=2, ok=False)
        self.call("challenge", self.root, "A", self.root / "packet", unit=1, ok=False)
        self.call("challenge", self.root, "A", packet, unit=1)
        self.assertEqual(
            {str(f.relative_to(packet)) for f in packet.rglob("*") if f.is_file()},
            {"research.json", "submission.json", "review.json", "files/proof.txt"},
        )
        self.assertEqual(
            json.loads((packet / "submission.json").read_text())["design"]["rival"],
            "A counting error",
        )
        note = packet / "review.json"
        data = dict(
            json.loads(note.read_text()),
            reviewer="other",
            outcome="survives",
            evidence=["S1", "T1", "C1"],
            objection="Boundary counted twice",
            method="Enumerated from the other end",
            finding="Three unique cases",
            prior_work="S1 only covers the first two",
        )

        def adjudicate(changes, ok):
            note.write_text(json.dumps({**data, **changes}))
            self.call(
                "decide",
                self.root,
                "A",
                "candidate",
                "--challenge",
                note,
                "--next",
                "Extend domain",
                unit=1,
                ok=ok,
            )

        self.decide("candidate", ok=False)
        for bad in [
            dict(unit=True),
            dict(digest="0" * 64),
            dict(path="B"),
            dict(outcome="unresolved"),
            dict(reviewer=" LEAD "),
            dict(method=""),
            dict(evidence=["C1", "T1"]),
            dict(evidence=["S1", "T1", "C1", "Q"]),
            dict(instructions="Unexpected"),
        ]:
            adjudicate(bad, False)
        self.assertEqual(manifest.read_bytes(), frozen)
        adjudicate({}, True)
        self.assertEqual(self.state()["used"], 1)
        self.assertEqual(
            json.loads(self.call("weigh", self.root))["recent"][0]["challenge"], data
        )
        self.call("stop", self.root, "Check the remaining domain")
        pack = self.temp / "dossier"
        self.call("export", self.root, pack, "--no-pdf")
        self.call("verify", pack)
        self.assertIn(
            "Enumerated from the other end", (pack / "index.html").read_text()
        )
        self.call("fork", pack, self.temp / "child", "New domain?", "--limit", "1")

    def test_provisional_claim_needs_a_matching_challenge_and_stays_provisional(self):
        self.call("take", self.root, "A", "lead")
        self.evidence()
        self.register(
            "sources",
            dict(
                id="S2", title="Other field", locator="Sec 1", note="Different source"
            ),
        )
        self.register(
            "claims",
            dict(
                id="C2",
                text="Three cases survive",
                status="provisional",
                limits="Finite family",
                evidence=["S1", "T1"],
            ),
        )
        self.submit("S1", "S2", "T1", "C2")
        self.decide("candidate", ok=False)
        path = self.temp / "independent"
        self.call("challenge", self.root, "A", path, unit=1)
        file = path / "review.json"
        note = dict(
            json.loads(file.read_text()),
            reviewer="checker",
            outcome="survives",
            method="Second count",
            finding="Three cases",
            objection="Overlap",
            prior_work="S1 covers two cases",
        )
        original = (self.a / "research.json").read_bytes()
        for ids, ok in [
            (["S2", "T1", "C2"], False),
            (["S1", "C2"], False),
            (["S1", "T1", "C2"], True),
        ]:
            file.write_text(json.dumps(dict(note, evidence=ids)))
            self.call(
                "decide",
                self.root,
                "A",
                "candidate",
                "--challenge",
                file,
                "--next",
                "Wider cases",
                unit=1,
                ok=ok,
            )
        self.call("finish", self.root, "Limited to three cases")
        template = json.loads(self.call("manuscript", self.root))["template"]
        template["paper"] = dict(
            title="Counting",
            authors=["Analyst"],
            abstract="Cases [A:C2].",
            sections=[dict(title="Prior work", body="Compare [A:S1].")],
            limitations=["Finite"],
            questions=["Four?"],
        )
        draft = self.temp / "draft.json"
        draft.write_text(json.dumps(template))
        out = self.temp / "out"
        self.call("export", self.root, out, "--paper", draft, "--no-pdf")
        self.call("verify", out)
        self.assertIn(
            "provisional · candidate after challenge", (out / "paper.html").read_text()
        )
        self.assertEqual((out / "paths/A/research.json").read_bytes(), original)
        self.assertIn(
            "Challenge · survives · Checked", (out / "paper.html").read_text()
        )

        # A later contradiction must retire the original provisional promotion.
        self.call("restart", self.root, "Check duplicates", "--extra", "1")
        self.call("reopen", self.root, "A", "Duplicate cases")
        self.call("take", self.root, "A", "lead")
        self.register(
            "tests",
            dict(
                id="T2",
                hypothesis="Three distinct cases",
                method="Deduplicate",
                command="By hand",
                result="Two",
                status="observed",
                evidence=["S1"],
            ),
            unit=2,
        )
        self.register(
            "claims",
            dict(
                id="C3",
                text="Two distinct cases",
                status="observed",
                evidence=["T2"],
                limits="Finite",
            ),
            unit=2,
        )
        self.submit("S1", "C2", "C3", "T2", unit=2)
        self.call("challenge", self.root, "A", self.temp / "revision", unit=2)
        rev = self.temp / "revision/review.json"
        rev.write_text(
            json.dumps(
                dict(
                    note,
                    **{
                        k: v
                        for k, v in json.loads(rev.read_text()).items()
                        if k in ("path", "digest", "unit")
                    },
                    evidence=["C2", "S1", "T2"],
                    outcome="fails",
                    finding="Duplicate",
                )
            )
        )
        self.call(
            "decide",
            self.root,
            "A",
            "paused",
            "--challenge",
            rev,
            "--next",
            "Find more data",
            unit=2,
        )
        self.call("stop", self.root, "Two distinct cases")
        template["programme_sha256"] = json.loads(self.call("manuscript", self.root))[
            "template"
        ]["programme_sha256"]
        draft.write_text(json.dumps(template))
        self.assertIn(
            "reviewed claim",
            self.call("manuscript", self.root, "--check", draft, ok=False),
        )
        template["paper"]["abstract"] += " Revised [A:C3]."
        draft.write_text(json.dumps(template))
        self.call(
            "export", self.root, self.temp / "revised", "--paper", draft, "--no-pdf"
        )
        page = (self.temp / "revised/paper.html").read_text()
        self.assertNotIn("candidate after challenge", page)
        self.assertIn("Challenge · fails", page)
        self.assertIn('href="#record-A:T2"', page)
        self.assertIn('id="record-A:T2"', page)

    def test_pivot_and_reconsider(self):
        self.call("take", self.root, "A", "researcher")
        self.evidence()
        self.submit("S1", "T1", "C1")
        self.decide("continue")
        self.add("B", "--origin", "A")
        self.assertFalse(self.state()["paths"][1]["revisit_origin"])
        self.call("take", self.root, "A", "lead")
        self.register(
            "sources",
            dict(id="S2", title="Correction", locator="p2", note="Revision"),
            unit=2,
        )
        self.submit("T1", "S1", unit=2)
        self.decide("exhausted", unit=2, ok=False)
        self.decide("blocked", unit=2)
        self.assertTrue(self.state()["paths"][1]["revisit_origin"])
        self.call("pause", self.root, "Read S2 before using B")
        out = self.temp / "snapshot"
        self.call("export", self.root, out, "--no-pdf")
        self.call("verify", out)
        fork = self.temp / "fork"
        self.call("fork", out, fork, "Different assumptions", "--limit", "1")
        self.assertEqual(
            json.loads(self.call("resume", fork))["onboarding"], "required"
        )
        self.call("take", fork, "B", "other", ok=False)
        self.call("onboard", fork, self.temp / "choices.json")
        status = json.loads(self.call("resume", fork))
        self.assertIn("new question", status["next"])
        self.assertEqual(status["parent_closing_note"], "Read S2 before using B")
        self.assertEqual(status["ready"], ["B"])
        self.call("take", fork, "B", "other")
        self.assertNotIn("parent_closing_note", json.loads(self.call("resume", fork)))
        self.call("verify", out)

    def test_replication_task_omits_reference_results_and_other_artifacts(self):
        self.call("take", self.root, "A", "lead")
        for key, name, body in (
            ("I", "three-rows.csv", "2\n4\n6\n"),
            ("P", "calc.py", "print('twelve')"),
        ):
            (self.a / "files" / name).write_text(body)
            self.call("asset", self.a, key, name, "Revealing description", unit=1)
        self.register(
            "sources",
            dict(id="S1", title="Manual", locator="Section 1", note="Revealing notes"),
        )
        self.register(
            "tests",
            dict(
                id="T1",
                hypothesis="A revealing prediction",
                method="Enumeration",
                command="python3 calc.py",
                status="planned",
                evidence=["P", "I", "S1"],
            ),
        )
        self.call("run", self.a, "T1", "python3", "calc.py", unit=1)
        self.call("conclude", self.a, "T1", "observed", "twelve", unit=1)
        ref = json.loads((self.a / "research.json").read_text())["tests"][0]["receipt"][
            "output"
        ]
        self.submit("T1", "S1")
        folder = self.temp / "replication"

        def prepare(*inputs, unit=1, ok=False):
            return self.call(
                "replicate",
                self.root,
                "A",
                "T1",
                folder,
                "--question",
                "Total the supplied values.",
                "--inputs",
                *inputs,
                unit=unit,
                ok=ok,
            )

        prepare(ref)
        prepare("I", "I")
        prepare("S1", unit=2)
        prepare("bogus")
        self.assertFalse(folder.exists())
        prepare("S1", "I", ok=True)
        self.assertEqual(
            sorted(f.name for f in folder.iterdir()), ["input-1.csv", "task.json"]
        )
        self.assertEqual((folder / "input-1.csv").read_bytes(), b"2\n4\n6\n")
        task = (folder / "task.json").read_text()
        self.assertNotRegex(task.lower(), "revealing|twelve|three|calc.py")
        row = json.loads(self.call("show", self.root, "A"))
        self.assertEqual(json.loads(task)["digest"], row["digest"])
        self.assertEqual(
            json.loads(task)["sources"],
            [dict(id="S1", title="Manual", locator="Section 1")],
        )
        prepare("I")
        self.decide("paused")
        self.call(
            "replicate",
            self.root,
            "A",
            "T1",
            self.temp / "late",
            "--question",
            "Again",
            unit=1,
            ok=False,
        )

    def test_recall_reaches_older_decisions_and_verifies_a_pack_first(self):
        self.call("take", self.root, "A", "lead")
        self.evidence()
        self.submit("S1", "T1", "C1")
        self.call(
            "decide",
            self.root,
            "A",
            "continue",
            "--by",
            "skeptic",
            "--review",
            "Recheck the Phase   Offset",
            "--next",
            "Check calibration",
            unit=1,
        )
        self.call("take", self.root, "A", "second")
        self.submit(unit=2)
        self.decide("paused", unit=2)
        self.call("pause", self.root, "No further observations")
        root = self.root

        def search(query, *args):
            return json.loads(self.call("recall", root, query, *args))

        old = search("phase offset")
        (hit,) = old["hits"]
        self.assertEqual(
            (hit["unit"], hit["latest_unit"], hit["current_status"]), (1, 2, "paused")
        )
        page = search("finite", "--limit", "1", "--path", "A")
        self.assertEqual(page["next_offset"], 1)
        self.assertNotEqual(page["hits"], search("finite", "--offset", "1")["hits"][:1])
        self.assertEqual(search(".*")["total"], 0)
        self.call("recall", root, "x", "--path", "unknown", ok=False)
        self.call("recall", root, "x", "--limit", "0", ok=False)
        root = self.temp / "dossier"
        self.call("export", self.root, root, "--no-pdf")
        self.assertEqual(search("phase offset"), old)
        (closing,) = search("No further observations")["hits"]
        self.assertEqual(closing["event"], "pause")
        self.assertEqual(search("No further observations", "--path", "A")["total"], 0)
        child = self.temp / "child"
        self.call("fork", root, child, "Check a new device", "--limit", "1")
        inherited = json.loads(self.call("recall", child, "No further observations"))
        self.assertEqual(inherited["hits"], [closing])
        self.assertIn("A:T1", [h["id"] for h in search("Three cases")["hits"]])
        (root / "programme.json").write_text("{}")
        self.call("recall", root, "phase offset", ok=False)

    def test_coordinator_loss(self):
        self.call("take", self.root, "A", "lead")
        (self.a / "files/delay.py").write_text("import time; time.sleep(1.7)")
        self.call("asset", self.a, "A1", "delay.py", "test process", unit=1)
        self.register(
            "tests",
            dict(
                id="T1",
                hypothesis="test",
                method="run",
                command="python3 delay.py",
                status="planned",
                evidence=["A1"],
            ),
        )
        proc = subprocess.Popen(
            [*PT, "--unit", "1", "run", self.a, "T1", "python3", "delay.py"]
        )
        try:
            for _ in range(100):
                if (self.a / "private/runs/T1/stdout").exists():
                    break
                time.sleep(0.02)
            self.assertTrue((self.a / "private/runs/T1/stdout").exists())
            proc.kill()
            proc.wait(timeout=5)
            self.assertEqual(self.state()["paths"][0]["pending"], ["T1"])
            self.call(
                "interrupt",
                self.root,
                "A",
                "child lives",
                "--confirmed-idle",
                unit=1,
                ok=False,
            )
            self.call("take", self.root, "A", "other", ok=False)
            time.sleep(1.8)
            self.submit(unit=1, ok=False)
            self.call("conclude", self.a, "T1", "interrupted", "lost parent", unit=1)
            self.call(
                "interrupt", self.root, "A", "checked child", "--confirmed-idle", unit=1
            )
            self.assertEqual(self.state()["paths"][0]["status"], "paused")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    def test_withdraw_obsolete_plan_and_resume(self):
        self.call("take", self.root, "A", "lead")
        self.register(
            "sources",
            dict(id="S1", title="Prior model", locator="Sec 1", note="Finite"),
        )
        trial = dict(
            id="T0",
            hypothesis="H",
            method="Enumeration",
            command="python3 obsolete.py",
            status="planned",
            evidence=["S1"],
        )
        self.register("tests", trial)
        self.submit("S1", ok=False)
        self.call("withdraw", self.a, "T0", "Prior assumption invalid", unit=1)
        self.register("tests", dict(trial, id="T1", evidence=["T0"]), ok=False)
        self.submit("T0", "S1")
        self.decide("exhausted", ok=False)
        self.decide("paused")
        self.call("pause", self.root, "Switch assumptions")
        self.assertIn(
            "Withdrawn before execution", (self.a / "research.json").read_text()
        )

    def test_import_needs_result_and_lead_proposal_survives_review(self):
        self.call("take", self.root, "A", "lead")
        self.register(
            "sources",
            dict(id="S1", title="Prior model", locator="Sec 1", note="Finite"),
        )
        trial = dict(
            id="T0",
            hypothesis="H",
            method="Enumeration",
            command="review",
            status="inconclusive",
            evidence=["S1"],
        )
        self.assertIn("nonempty result", self.register("tests", trial, ok=False))
        # Simulate the legacy data as written by the early preview build.
        record = self.a / "research.json"
        study = json.loads(record.read_text())
        study["tests"].append(trial)
        record.write_text(json.dumps(study))
        self.submit("T0", ok=False)
        self.call(
            "restore-result", self.a, "T0", "Inconclusive in the recorded range", unit=1
        )
        self.call("restore-result", self.a, "T0", "Replacement", unit=1, ok=False)
        self.submit("T0")
        self.decide("paused")
        self.call("stop", self.root, "Alternative approach needed")
        out = self.temp / "settled"
        self.call("export", self.root, out, "--no-pdf")
        r = json.loads((out / "programme.json").read_text())["paths"][0]["rounds"][0]
        self.assertEqual(r["proposal"], "Test four cases")
        self.assertEqual(r["next"], "Try an independent model")
        self.assertIn(r["proposal"], (out / "index.html").read_text())

    def test_failed_retry_cannot_promote_older_claim(self):
        self.call("take", self.root, "A", "original")
        self.evidence()
        self.submit("S1", "T1", "C1")
        self.decide("continue")
        self.call("take", self.root, "A", "newworker")
        self.register(
            "tests",
            dict(
                id="T2",
                hypothesis="Repeat",
                method="Enumeration",
                command="review",
                status="failed",
                result="No data",
                evidence=["S1"],
            ),
            unit=2,
        )
        self.submit("S1", "T1", "C1", "T2", unit=2)
        self.decide("candidate", "original", unit=2, ok=False)
        self.decide("candidate", "other", unit=2, ok=False)
        self.decide("paused", "other", unit=2)

    def test_incomplete_paper_must_be_shelved(self):
        self.call("take", self.root, "A", "lead")
        self.register(
            "paper",
            dict(
                title="Draft",
                authors=["Visitor"],
                abstract="Proposed test",
                sections=[dict(title="Method", body="Pending")],
                limitations=["No data"],
                questions=["Why?"],
            ),
        )
        self.submit(ok=False)
        self.call("shelve", self.a, "No data", unit=1)
        self.submit()
        self.decide("blocked")
        self.assertNotIn("paper", json.loads((self.a / "research.json").read_text()))
