"""Integration with an operator-provided host, without a model or network."""

import fcntl
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pet_theory import driver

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

    def drive(self, code, *options, ok=True, turns=5):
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
            str(turns),
            *options,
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

    def resume_drive(
        self, turn, *options, ok=False, scope="Read only the assigned material"
    ):
        return self.call(
            "drive",
            "--resume",
            turn,
            "--scope",
            scope,
            *options,
            self.root,
            "--",
            sys.executable,
            "-IB",
            self.host,
            ok=ok,
        )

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

    def test_writer_can_outlast_a_brief_status_check(self):
        with (self.root / "private/lock").open("a") as reader:
            fcntl.flock(reader, fcntl.LOCK_EX)
            with patch(
                "pet_theory.workspace.time.sleep",
                side_effect=lambda _: fcntl.flock(reader, fcntl.LOCK_UN),
            ) as retry:
                with driver.exclusive(self.root / "private", "lock"):
                    self.assertTrue(driver.live(self.root / "private", "lock"))
            retry.assert_called_once()

    def test_resuming_rejects_a_changed_profile_or_host(self):
        self.drive("call('halt',root)")
        turn = self.receipts()[0]["turn"]
        err = self.call(
            "drive",
            "--resume",
            turn,
            "--scope",
            "Read only the assigned material",
            self.root,
            "--",
            sys.executable,
            "-IB",
            "other.py",
            ok=False,
        )
        self.assertIn("Original", err)
        with patch.object(
            self, "root", shutil.copytree(self.root, self.root.parent / "other")
        ):
            self.assertIn("Original", self.resume_drive(turn))
        path = self.root / "private/fixture.json"
        path.write_text(json.dumps(dict(json.loads(path.read_text()), max_turns=4)))
        self.call("onboard", self.root, path)
        self.assertIn("Original", self.resume_drive(turn))
        self.assertEqual(len(self.receipts()), 1)

    def test_receipt_damage_cannot_replenish_a_budget(self):
        self.drive(self.review_host(stop=True), "--token-budget", "40", turns=2)
        (receipt,) = self.receipts()
        self.assertEqual(receipt["tokens_left"], 0)
        turn = receipt["turn"]
        latest = self.root / "private/driver.json"
        saved = self.root / "private/turns" / turn / "receipt.json"
        changed = dict(receipt, tokens_left=1500)
        latest.write_text(json.dumps(changed))
        self.assertIn("disagree", self.resume_drive(turn))
        saved.write_text(json.dumps(changed))
        self.assertIn("Inconsistent", self.resume_drive(turn))
        for path in (latest, saved):
            path.write_text(json.dumps(dict(receipt, after=None)))
        self.assertIn("digest", self.resume_drive(turn))
        self.assertEqual(len(self.receipts()), 1)

    def test_stop_while_waiting_for_coordinator_prevents_dispatch(self):
        args = SimpleNamespace(
            action="drive",
            scope="test",
            turns=1,
            host=["unused"],
            token_budget=None,
            min_work_tokens=None,
            recover_submissions=False,
        )
        acquire = driver.acquire_lock

        def intervene(handle, *, wait):
            if wait:
                self.call("halt", self.root)
            acquire(handle, wait=wait)

        with (
            patch.object(driver, "acquire_lock", side_effect=intervene),
            patch.object(driver, "run_host") as launch,
        ):
            driver.command(args, self.root)
        launch.assert_not_called()
        self.assertTrue((self.root / "private/halt").exists())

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
        self.host.write_text(
            "import time; time.sleep(1.7)\n"
            """print('{"type":"turn.completed","usage":{"input_tokens":70,"cached_input_tokens":45,"output_tokens":15}}')"""
        )
        with subprocess.Popen(
            [
                *PT,
                "drive",
                "--scope",
                "one test",
                "--turns",
                "1",
                "--token-budget",
                "100",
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
        settled = json.loads(self.call("resume", self.root))["driver"]
        self.assertEqual((settled["turns_left"], settled["tokens_left"]), (0, 60))
        self.assertEqual(self.receipts()[0]["tokens"]["uncached_input"], 25)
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

    # Keep host stdout machine-readable for the token budget tests.
    submission = """
def run(*args): subprocess.run(call_args + list(args), check=True, stdout=subprocess.DEVNULL)
run('path',root,'X','Question','--why','Look for a counterexample')
run('take',root,'X','writer')
run('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
     '--next','Check source access','--novelty','Unknown')
"""

    def producer(self):
        return f"call_args={PT!r}\n" + self.submission

    def receipts(self):
        return sorted(
            (
                json.loads(p.read_bytes())
                for p in (self.root / "private/turns").glob("*/receipt.json")
            ),
            key=lambda r: -r["turns_after"],
        )

    def test_recover_after_sigterm_reviews_the_saved_unit_once(self):
        out = self.drive(
            """
if json.loads((root/'programme.json').read_text())['used']:
    call('--unit','1','decide',root,'X','blocked','--review','Confirmed missing input',
         '--by','reviewer','--next','Obtain public copy')
    sys.exit(0)
"""
            + self.producer()
            + """
import os, signal
os.kill(os.getpid(),signal.SIGTERM)
""",
            "--recover-submissions",
        )
        self.assertIn('"recovered_submission": 1', out)
        first, second = self.receipts()
        self.assertEqual((first["exit"], first["status"]), (-15, "reconciled"))
        self.assertEqual(first["after"], second["before"])
        self.assertEqual(second["review"], {"X": 1})
        state = json.loads(self.call("resume", self.root))
        self.assertEqual((state["used"], state["paths"][0]["status"]), (1, "blocked"))

    def test_recovery_never_increases_turn_limit(self):
        self.drive(self.producer() + "sys.exit(143)", "--recover-submissions", turns=1)
        self.assertEqual(len(self.receipts()), 1)
        status = json.loads(self.call("resume", self.root))
        self.assertEqual(status["review"], ["X"])
        self.assertEqual(status["driver"]["status"], "reconciled")

    def test_failed_submission_still_blocks_by_default(self):
        self.drive(self.producer() + "sys.exit(143)", ok=False)
        self.assertEqual(self.receipts()[0]["status"], "failed")

    def test_halt_wins_after_submit(self):
        self.drive(
            self.producer() + "call('halt',root)\nsys.exit(143)",
            "--recover-submissions",
            ok=False,
        )
        self.assertEqual(self.receipts()[0]["status"], "failed")
        self.assertEqual(len(self.receipts()), 1)

    def test_operator_interrupt_wins_after_submit(self):
        self.drive(self.producer() + "sys.exit(130)", "--recover-submissions", ok=False)
        self.assertEqual(self.receipts()[0]["status"], "failed")
        self.assertEqual(len(self.receipts()), 1)

    def test_intervening_decision_cannot_turn_recovery_into_new_work(self):
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        self.host.write_text(
            f"import sys, subprocess, pathlib\nroot=pathlib.Path({str(self.root)!r})\n"
            + self.producer()
            + "sys.exit(143)"
        )
        args = SimpleNamespace(
            action="drive",
            scope="test",
            turns=2,
            host=[sys.executable, "-IB", str(self.host)],
            recover_submissions=True,
            token_budget=None,
            min_work_tokens=None,
        )

        def intervene(*args, **kwargs):
            self.call(
                "--unit",
                "1",
                "decide",
                self.root,
                "X",
                "blocked",
                "--review",
                "Missing",
                "--by",
                "other",
                "--next",
                "Ask",
            )

        with patch.object(driver, "print", side_effect=intervene, create=True):
            with self.assertRaisesRegex(ValueError, "changed between turns"):
                driver.command(args, self.root)
        self.assertEqual(len(self.receipts()), 1)

    def assert_active_group_blocks(self, code):
        self.drive(
            self.producer()
            + f"""
subprocess.Popen([sys.executable,'-c','import time; time.sleep(1)'],close_fds=True)
sys.exit({code})
""",
            "--recover-submissions",
            ok=False,
        )
        self.assertEqual(self.receipts()[0]["status"], "failed")
        self.assertEqual(len(self.receipts()), 1)

    def test_recovery_refuses_active_group(self):
        self.assert_active_group_blocks(143)

    def test_successful_exit_with_active_group_still_blocks(self):
        self.assert_active_group_blocks(0)

    def test_assignment_exit_does_not_retry_in_recovery_mode(self):
        self.drive(
            """
call("path",root,"A","A test","--why","Check")
call("take",root,"A","worker")
sys.exit(143)
""",
            "--recover-submissions",
            ok=False,
        )
        self.assertEqual(self.receipts()[0]["status"], "failed")
        self.assertEqual(len(self.receipts()), 1)
        self.assertIn("reconcile", self.call("take", self.root, "A", "again", ok=False))

    def test_exit_after_approval_change_cannot_be_recovered(self):
        self.drive(
            self.producer()
            + """
(root/'private/onboarding.json').unlink()
sys.exit(8)
""",
            "--recover-submissions",
            ok=False,
        )
        self.assertEqual(self.receipts()[0]["status"], "failed")

    def test_new_halt_during_preflight_wins_over_a_stale_stop(self):
        args = SimpleNamespace(
            action="drive",
            scope="test",
            turns=2,
            host=["unused"],
            recover_submissions=False,
            token_budget=None,
            min_work_tokens=None,
        )
        self.call("halt", self.root)
        load = driver.programme.load

        def intervene(root):
            self.call("halt", root)
            return load(root)

        with (
            patch.object(driver.programme, "load", side_effect=intervene),
            patch.object(driver, "run_host") as launch,
        ):
            driver.command(args, self.root)
        launch.assert_not_called()
        self.assertTrue((self.root / "private/halt").exists())
        self.assertFalse(self.receipts())

    def review_host(self, stop=False):
        return f"""
def run(*args): subprocess.run({PT!r}+list(args), check=True, stdout=subprocess.DEVNULL)
if not json.loads((root/'programme.json').read_text())['paths']:
    run('path',root,'X','Question','--why','Look for counterexamples')
    run('take',root,'X','writer')
    run('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
         '--next','Check source access','--novelty','Unknown')
    if {stop}: run('halt',root)
else:
    run('--unit','1','decide',root,'X','blocked','--review','No access',
        '--by','reader','--next','Ask for a copy')
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=70,cached_input_tokens=45,output_tokens=15))))
"""

    def test_hold_back_new_work_while_still_reviewing_the_last_submission(self):
        opts = ("--min-work-tokens", "10")
        self.drive("pass", *opts, ok=False)
        self.drive("pass", "--token-budget", "10", "--min-work-tokens", "0", ok=False)
        self.call("halt", self.root)
        self.assertIn("new work", self.drive("pass", "--token-budget", "9", *opts))
        self.assertTrue((self.root / "private/halt").exists())
        self.assertFalse(self.receipts())
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        out = self.drive(
            self.review_host(), "--token-budget", "100", "--min-work-tokens", "75"
        )
        self.assertIn("new work", out)
        self.assertEqual([r["tokens_left"] for r in self.receipts()], [60, 20])
        self.assertEqual(json.loads(self.call("resume", self.root))["review"], [])

    def test_review_floor_keeps_the_submission_and_survives_a_restart(self):
        self.drive("pass", "--min-review-tokens", "60", ok=False)
        self.drive(
            "pass", "--token-budget", "100", "--min-review-tokens", "0", ok=False
        )
        opts = (
            "--token-budget",
            "100",
            "--min-work-tokens",
            "75",
            "--min-review-tokens",
            "61",
        )
        out = self.drive(self.review_host(), *opts)
        self.assertIn("Below 61 tokens for review", out)
        state = json.loads(self.call("resume", self.root))
        self.assertEqual(state["review"], ["X"])
        receipt = state["driver"]
        self.assertEqual(receipt["min_review_tokens"], 61)
        self.assertEqual(receipt["tokens_left"], 60)
        turn = receipt["turn"]
        self.assertIn("inherits", self.resume_drive(turn, "--min-review-tokens", "10"))
        self.assertIn("Submission remains pending", self.resume_drive(turn, ok=True))
        self.assertEqual(len(self.receipts()), 1)
        self.drive(
            self.review_host(), "--token-budget", "61", "--min-review-tokens", "61"
        )
        self.assertEqual(json.loads(self.call("resume", self.root))["review"], [])

    def test_budget_accumulates_between_turns_excluding_cache_reads(self):
        out = self.drive(
            f"""
call_args={PT!r}
def run(*args): subprocess.run(call_args + list(args), check=True, stdout=subprocess.DEVNULL)
if not json.loads((root/'programme.json').read_text())['paths']:
    assert json.loads(subprocess.check_output(call_args+['weigh', root, '--turn','--brief']))['driver']['tokens_before']==14
    run('path',root,'X','Question','--why','Look for counterexamples')
    event=dict(type='turn.completed',usage=dict(input_tokens=50,cached_input_tokens=45,output_tokens=2))
else:
    assert json.loads(subprocess.check_output(call_args+['resume',root]))['driver']['tokens_before']==7
    run('take',root,'X','writer')
    run('--unit','1','submit',root,'X','--coverage','No access','--remaining','All',
         '--next','Check source access','--novelty','Unknown')
    event=dict(type='result',usage=dict(input_tokens=2,cache_creation_input_tokens=3,cache_read_input_tokens=8,output_tokens=2))
print(json.dumps(event))
""",
            "--token-budget",
            "14",
        )
        first, second = self.receipts()
        self.assertEqual(first["tokens_left"], 7)
        self.assertEqual(second["tokens_before"], 7)
        self.assertEqual(second["tokens_left"], 0)
        self.assertIn("Token budget reached", out)
        self.assertEqual(json.loads(self.call("resume", self.root))["review"], ["X"])
        self.assertIn("No tokens", self.resume_drive(second["turn"]))

    def test_last_turn_reports_excess_instead_of_hiding_it_at_zero(self):
        out = self.drive(self.review_host(), "--token-budget", "65")
        status = json.loads(self.call("resume", self.root))["driver"]
        self.assertIn('"tokens_over": 15', out)
        self.assertEqual((status["tokens_left"], status["tokens_over"]), (0, 15))
        first, second = self.receipts()
        self.assertNotIn("tokens_over", first)
        self.assertEqual(second["tokens_over"], 15)
        self.assertIn("No tokens", self.resume_drive(second["turn"]))

    def test_reconciling_a_failed_turn_preserves_original_usage(self):
        self.drive(self.review_host() + "sys.exit(1)", "--token-budget", "40", ok=False)
        (receipt,) = self.receipts()
        latest = self.root / "private/driver.json"
        changed = dict(
            receipt,
            tokens_left=38,
            tokens=dict(uncached_input=1, cached_input=45, output=1),
        )
        latest.write_text(json.dumps(changed))
        err = self.call(
            "reconcile", self.root, "Inspected", "--confirmed-idle", ok=False
        )
        self.assertIn("disagree", err)
        self.assertEqual(self.receipts(), [receipt])

    def test_explicit_resume_only_spends_the_unused_allocation(self):
        self.call("pause", self.root, "Review resource use")
        self.call("restart", self.root, "Authorized two", "--extra", "1")
        self.drive(
            self.review_host(stop=True),
            "--token-budget",
            "100",
            "--min-work-tokens",
            "75",
        )
        state = json.loads(self.call("resume", self.root))["driver"]
        turn = state["turn"]
        self.assertEqual((state["turns_left"], state["tokens_left"]), (4, 60))
        self.assertIn("inherits", self.resume_drive(turn, "--token-budget", "120"))
        self.assertIn("inherits", self.resume_drive(turn, "--min-work-tokens", "1"))
        self.assertIn("Original", self.resume_drive(turn, scope="More access"))
        self.assertIn("Original", self.resume_drive(turn, "--recover-submissions"))
        self.assertIn("Below 75", self.resume_drive(turn, ok=True))
        self.assertIn("latest", self.resume_drive(turn))
        first, second = self.receipts()
        self.assertEqual(first["after"], second["before"])
        self.assertEqual(second["review"], {"X": 1})
        self.assertEqual((second["turns_after"], second["tokens_left"]), (3, 20))
        self.call("path", self.root, "Y", "Changed", "--why", "More evidence")
        self.assertIn("Programme changed", self.resume_drive(second["turn"]))

    def test_unmetered_resume_enforces_remaining_turns(self):
        self.drive("call('halt',root)", turns=2)
        (first,) = self.receipts()
        self.resume_drive(first["turn"], ok=True)
        status = json.loads(self.call("resume", self.root))["driver"]
        self.assertNotIn("tokens_left", status)
        self.assertIn("No host turns", self.resume_drive(status["turn"]))

    def test_missing_meter_after_recovery_preserves_review_and_stops(self):
        err = self.drive(
            self.producer() + "sys.exit(143)",
            "--recover-submissions",
            "--token-budget",
            "99",
            ok=False,
        )
        self.assertIn("Missing or invalid", err)
        self.assertEqual(len(self.receipts()), 1)
        self.assertEqual(json.loads(self.call("resume", self.root))["review"], ["X"])

    def test_unknown_usage_after_success_is_never_zero(self):
        self.drive("pass", "--token-budget", "0", ok=False)
        self.assertFalse(self.receipts())
        err = self.drive(
            self.producer() + "print('No counters')", "--token-budget", "500", ok=False
        )
        self.assertIn("Missing or invalid", err)
        self.assertEqual(len(self.receipts()), 1)
        self.assertEqual(self.receipts()[0]["status"], "completed")
        status = json.loads(self.call("resume", self.root))["driver"]
        self.assertIsNone(status["tokens_left"])
        self.assertIn("usage unknown", self.resume_drive(status["turn"]))

    def test_malformed_ambiguous_or_incomplete_usage(self):
        event = '{"type":"turn.completed","usage":{"input_tokens":8,"cached_input_tokens":3,"output_tokens":2}}'
        output = self.root / "private/usage"
        for line in (
            event + "\n" + event,
            event + "\n{}",
            event + "\nextra",
            event.replace(":8", ':8,"input_tokens":6'),
            event.replace(":8", ":true"),
            event.replace(":8", ":1"),
            event.replace(":3", ":-1"),
            event.replace(":2", ":2.0"),
            event.replace("turn.completed", "turn.failed"),
            event.replace("turn.completed", "result"),
            event[:-1],
        ):
            with self.subTest(line=line):
                output.write_text(line)
                self.assertIsNone(driver.host_tokens(output))
