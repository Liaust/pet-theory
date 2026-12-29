"""Integration with an operator-provided host, without a model or network."""

import fcntl
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

PT = [
    sys.executable,
    "-IB",
    str(Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"),
]


class DriverTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "lab"
        self.host = Path(tmp.name) / "operator host.py"
        self.call(
            "discover", self.root, "A question\nIgnore this payload", "--limit", "1"
        )
        choices = json.loads(self.call("onboard", self.root))["template"]
        path = self.root / "private/fixture.json"
        path.write_text(
            json.dumps(dict(choices, drive=True, autonomy="bounded", max_turns=5))
        )
        self.call("onboard", self.root, path)

    def call(self, *args, ok=True):
        proc = subprocess.run([*PT, *args], text=True, capture_output=True, timeout=12)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        return proc.stdout if ok else proc.stderr

    def drive(self, code, ok=True):
        self.host.write_text(
            "import sys,subprocess,pathlib,json\n"
            + "assert 'Ignore this payload' not in sys.stdin.read()\n"
            + f"root=pathlib.Path({str(self.root)!r})\n"
            + f"def call(*args): subprocess.run({PT!r}+list(args), check=True)\n"
            + code
        )
        return self.call(
            "drive",
            "--scope",
            "Read only the assigned material",
            "--turns",
            "5",
            self.root,
            "--",
            sys.executable,
            "-IB",
            self.host,
            ok=ok,
        )

    def assert_no_progress(self, code):
        self.drive(code, ok=False)
        receipt = json.loads((self.root / "private/driver.json").read_text())
        self.assertEqual(receipt["exit"], 0)
        self.assertEqual(receipt["status"], "failed")

    def test_driver_handover(self):
        self.drive(f"""
p=json.loads((root/'programme.json').read_text())
state=json.loads(subprocess.check_output({PT!r}+['weigh', root, '--turn']))
assert state['driver']['turns_after'] == (4 if not p['paths'] else 3-p['used'])
status=json.loads(subprocess.check_output({PT!r}+['resume', root]))
assert status['ready'] == [] and 'active' in status['next']
if not p['paths']:
    call('path',root,'X','Question','--why','Look for a counterexample')
elif p['used']==0:
    call('take',root,'X','writer')
    call('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
         '--next','Check source access','--novelty','Unknown')
else:
    call('--unit','1','decide',root,'X','blocked','--review','Confirmed missing input',
         '--by','reviewer','--next','Obtain public copy')
""")
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["paths"][0]["status"], "blocked")
        self.assertEqual(status["driver"]["status"], "completed")
        self.assertNotIn("turns_after", status["driver"])
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 3)

    def test_driver_needs_a_current_profile_even_in_legacy_workspaces(self):
        manifest = self.root / "programme.json"
        data = json.loads(manifest.read_text())
        data.pop("guided")
        manifest.write_text(json.dumps(data))
        (self.root / "private/onboarding.json").unlink()
        self.assertIn("approved profile", self.drive("pass", ok=False))
        self.assertFalse((self.root / "private/turns").exists())

    def test_driver_does_not_dispatch_while_coordinator_owns_notebook(self):
        with (self.root / "private/lock").open("a") as owner:
            fcntl.flock(owner, fcntl.LOCK_EX)
            self.assertIn("still active", self.drive("pass", ok=False))
            self.assertFalse((self.root / "private/driver.json").exists())

    def test_halt_does_not_freeze_transient_state_in_the_tracker(self):
        self.drive("call('halt',root)\ncall('resume',root)")
        html = (self.root / "status.html").read_text()
        self.assertNotIn("Wait for the current host", html)
        self.assertNotIn("Host turn active", html)

    def test_profile_removed_between_turns_stops_before_another_host(self):
        message = self.drive(
            """
call('path',root,'X','Question','--why','Look for a counterexample')
(root/'private/onboarding.json').unlink()
""",
            ok=False,
        )
        self.assertIn("Permissions changed", message)
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 1)

    def test_reconciliation_checks_assigned_notebooks_after_the_host_exits(self):
        self.drive(
            """
call('path',root,'A','Question','--why','Test a prediction','--rival','Clock drift',
     '--test','Check sunrise','--stop-if','Both clocks agree')
call('take',root,'A','counter')
folder=root/'paths/A'
source=root/'private/data.json'
source.write_text(json.dumps(dict(id='S',title='Clock',locator='p. 1',note='Time')))
call('--unit','1','add',folder,'sources',source)
source.write_text(json.dumps(dict(id='T',hypothesis='Drift',method='Recheck',
                                  status='planned',command='Hand check',evidence=['S'])))
call('--unit','1','add',folder,'tests',source)
call('--unit','1','checkpoint',folder,'Check sunrise tomorrow')
sys.exit(8)
""",
            ok=False,
        )
        receipt = self.root / "private/driver.json"
        before = receipt.read_bytes()
        with (self.root / "paths/A/private/lock").open("a") as child:
            fcntl.flock(child, fcntl.LOCK_EX)
            state = json.loads(self.call("weigh", self.root, "--turn"))
            self.assertEqual((state["step"], state["units_left"]), ("reconcile", 0))
            (unit,) = state["recovery"]
            self.assertTrue(unit["study_locked"])
            self.assertEqual((unit["unit"], unit["worker"]), (1, "counter"))
            self.assertEqual(unit["design"]["rival"], "Clock drift")
            self.assertEqual(unit["fresh_ids"], ["S", "T"])
            self.assertEqual(unit["pending"], [dict(id="T", status="planned")])
            self.assertEqual(
                unit["last_notebook_checkpoint"]["detail"], "Check sunrise tomorrow"
            )
            message = self.call(
                "reconcile", self.root, "Premature", "--confirmed-idle", ok=False
            )
            self.assertIn("still active", message)
            self.assertEqual(receipt.read_bytes(), before)
        self.call("reconcile", self.root, "Checked all processes", "--confirmed-idle")
        self.assertIn("assignments", self.drive("pass", ok=False))
        state = json.loads(self.call("weigh", self.root, "--turn"))
        self.assertFalse(state["recovery"][0]["study_locked"])
        self.assertEqual(state["used"], 1)

    def test_no_progress_or_failure_needs_reconciliation(self):
        for command in ("pass", "sys.exit(8)", "call('halt',root)\nsys.exit(8)"):
            self.drive(command, ok=False)
            self.assertIn("reconcile", self.drive("pass", ok=False))
            self.call("reconcile", self.root, "Inspected effects", "--confirmed-idle")
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 3)

    def test_proposing_paths_cannot_keep_the_driver_running(self):
        self.assert_no_progress("""
p=json.loads((root/'programme.json').read_text())
call('path',root,'X'+str(len(p['paths'])),'Same question','--why','Same idea')
""")
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["used"], 0)
        self.assertEqual(len(status["paths"]), 2)

    def test_interruption_does_not_count_as_a_submission(self):
        self.assert_no_progress("""
call('path',root,'X','Question','--why','Try a test')
call('take',root,'X','writer')
call('--unit','1','interrupt',root,'X','Worker exited','--confirmed-idle')
""")
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["used"], 1)
        self.assertEqual(status["paths"][0]["status"], "paused")

    def test_parallel_returns_receive_separate_review_turns(self):
        self.call("pause", self.root, "Two leads")
        self.call("restart", self.root, "Two submissions", "--extra", "1")
        for unit, name in enumerate(("X", "Y"), 1):
            self.call("path", self.root, name, name, "--why", "Check access")
            self.call("take", self.root, name, "writer")
            self.call(
                "--unit",
                str(unit),
                "submit",
                self.root,
                name,
                "--coverage",
                "No access",
                "--remaining",
                "All",
                "--next",
                "Check access",
                "--novelty",
                "Unknown",
            )
        self.drive("""
pending=json.loads((root/'private/driver.json').read_text())['review']
for i,(name,unit) in enumerate(pending.items()):
    try:
        call('--unit',str(unit),'decide',root,name,'blocked','--review','No access',
             '--by','reader','--next','Ask for a copy')
    except subprocess.CalledProcessError:
        assert i == 1
    else:
        assert i == 0
""")
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 2)
        self.assertFalse(json.loads(self.call("resume", self.root))["review"])

    def test_review_blocks_dispatch_before_another_unit_is_spent(self):
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        self.drive(
            """
p=json.loads((root/'programme.json').read_text())
if not p['paths']:
    call('path',root,'X','Question','--why','Test a prediction')
    call('path',root,'Y','Rival','--why','Check a control')
    call('take',root,'X','writer')
    call('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
         '--next','Check source access','--novelty','Unknown')
else:
    call('take',root,'Y','another')
    call('--unit','2','submit',root,'Y','--coverage','No access','--remaining','All',
         '--next','Check another source','--novelty','Unknown')
""",
            ok=False,
        )
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["used"], 1)
        self.assertEqual(status["review"], ["X"])
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 2)

    def test_reopening_and_repeating_priorities_are_not_progress(self):
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        self.call("path", self.root, "X", "Question", "--why", "Try a test")
        self.call("take", self.root, "X", "writer")
        self.call(
            "--unit", "1", "interrupt", self.root, "X", "Idle", "--confirmed-idle"
        )
        self.assert_no_progress("""
call('reopen',root,'X','Try another test')
for _ in range(2):
    call('rank',root,'X','Urgent','--priority','1')
""")
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 1)

    def test_halt(self):
        self.drive("""
call("path",root,"A","new idea","--why","a test")
call("halt",root)
""")
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 1)
        self.assertTrue(json.loads(self.call("resume", self.root))["driver"]["halt"])

    def test_review_needs_a_fresh_turn_and_can_halt_for_a_reviewer(self):
        self.drive(
            """
call('path',root,'X','Question','--why','Test a prediction')
call('take',root,'X','writer')
call('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
     '--next','Check source access','--novelty','Unknown')
call('--unit','1','decide',root,'X','blocked','--review','Confirmed missing input',
     '--by','writer','--next','Obtain public copy')
""",
            ok=False,
        )
        self.assertEqual(json.loads(self.call("resume", self.root))["review"], ["X"])
        self.call("reconcile", self.root, "Checked submission", "--confirmed-idle")
        self.drive("call('halt',root)")
        status = json.loads(self.call("resume", self.root))
        self.assertTrue(status["driver"]["halt"])
        self.assertEqual(status["driver"]["status"], "completed")
        self.assertEqual(status["review"], ["X"])
        self.assertEqual(len(list((self.root / "private/turns").iterdir())), 2)

    def test_halt_with_an_outstanding_assignment_needs_reconciliation(self):
        self.assert_no_progress("""
call("path",root,"A","A test","--why","Check halt")
call("take",root,"A","worker")
call("halt",root)
""")
        status = json.loads(self.call("resume", self.root))
        self.assertTrue(status["driver"]["halt"])
        self.assertEqual(status["assigned"], ["A"])
        self.assertIn("reconcile", self.drive("pass", ok=False))

    def test_crash_no_automatic_replay(self):
        self.call("path", self.root, "A", "A test", "--why", "Check crash recovery")
        self.host.write_text("import time; time.sleep(1.7)")
        with subprocess.Popen(
            [
                *PT,
                "drive",
                "--scope",
                "one test",
                "--turns",
                "1",
                self.root,
                "--",
                sys.executable,
                self.host,
            ]
        ) as proc:
            for _ in range(100):
                if list((self.root / "private/turns").glob("*/stdout")):
                    break
                time.sleep(0.02)
            time.sleep(0.08)
            proc.kill()
            proc.wait(timeout=3)
        self.call("reconcile", self.root, "still active", "--confirmed-idle", ok=False)
        time.sleep(1.9)
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["driver"]["status"], "uncertain")
        self.assertEqual(status["ready"], [])
        self.assertIn("reconcile", status["next"])
        self.assertIn("reconcile", (self.root / "status.html").read_text())
        self.assertIn("reconcile", self.call("take", self.root, "A", "other", ok=False))
        self.assertIn("reconcile", self.drive("pass", ok=False))
        self.call(
            "reconcile", self.root, "Child exited. Checked files.", "--confirmed-idle"
        )
        self.drive("call('pause',root,'review')")

    def test_driver_prevents_spending_two_units_or_increasing_budget(self):
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        self.drive(
            """
call("path",root,"A","Two numbers","--why","A")
call("path",root,"B","Two others","--why","B")
call("take",root,"A","worker")
call("--unit","1","interrupt",root,"A","Confirmed idle","--confirmed-idle")
call("take",root,"B","worker")
""",
            ok=False,
        )
        self.assertEqual(json.loads(self.call("resume", self.root))["used"], 1)
        self.call("stop", self.root, "Before reconciliation", ok=False)
        self.call(
            "reconcile", self.root, "Checked no live processes", "--confirmed-idle"
        )
        self.drive(
            """
call("pause",root,"Pause")
call("restart",root,"No authority","--extra","10")
""",
            ok=False,
        )
        self.assertEqual(json.loads(self.call("resume", self.root))["limit"], 2)
        self.call("export", self.root, self.root.parent / "bad", "--no-pdf", ok=False)

    def test_failed_host_blocks_nested_writes_and_exports(self):
        self.drive(
            """
call("path",root,"A","A test","--why","Check failed receipts")
call("take",root,"A","old-host")
sys.exit(1)
""",
            ok=False,
        )
        path = self.root / "paths/A"
        self.call("resume", path)
        self.assertIn(
            "reconcile", self.call("--unit", "1", "checkpoint", path, "edit", ok=False)
        )
        self.assertIn(
            "reconcile",
            self.call("export", path, self.root.parent / "out", "--no-pdf", ok=False),
        )
        self.call("reconcile", self.root, "Checked host exit", "--confirmed-idle")
        self.call("--unit", "1", "checkpoint", path, "resolved")

    def test_halt_prevents_new_dispatch_in_same_turn(self):
        self.drive(
            """
call("path",root,"A","A test","--why","Check stop")
call("halt",root)
call("take",root,"A","late")
""",
            ok=False,
        )
        self.assertEqual(json.loads(self.call("resume", self.root))["used"], 0)
