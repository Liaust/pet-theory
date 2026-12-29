import json
import os
import time
from zipfile import ZipFile
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "new study"
        self.cli("init", self.root, "Does a doubling stay positive?")
        self.script = self.root / "files/double.py"
        self.script.write_text("print(2 * 4)\n")
        self.cli("asset", self.root, "A1", "double.py", "One calculation")
        self.add(
            "sources",
            [
                dict(
                    id="S1",
                    title="Example",
                    url="https://example.org",
                    locator="opening",
                    note="For software testing only",
                )
            ],
        )
        self.add(
            "tests",
            dict(
                id="T1",
                hypothesis="Positive at 4",
                method="Multiply by 2",
                command="python3 double.py",
                status="planned",
                evidence=["A1"],
            ),
        )

    def cli(self, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, "-m", "pet_theory", *args], capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, expected, (args, proc.stderr))
        return proc.stdout

    def add(self, kind, value):
        src = self.base / "record.json"
        src.write_text(json.dumps(value))
        self.cli("add", self.root, kind, src)

    def test_interrupted(self):
        p = self.root / "research.json"
        doc = json.loads(p.read_bytes())
        doc["tests"][0]["status"] = "running"
        p.write_text(json.dumps(doc))
        self.assertIn("Uncertain", self.cli("resume", self.root))
        self.cli("run", self.root, "T1", "python3", "double.py", expected=2)
        self.cli("conclude", self.root, "T1", "interrupted", "No terminal receipt")

    def test_detect_changed_input(self):
        self.script.write_text("print(9)")
        self.cli("run", self.root, "T1", "python3", "double.py", expected=2)

    def test_failed_program(self):
        self.add(
            "tests",
            dict(
                id="T2",
                hypothesis="Fail",
                method="Deliberate failure",
                command="python3 -c 'exit(4)'",
                status="planned",
                evidence=["A1"],
            ),
        )
        self.cli("run", self.root, "T2", "python3", "-c", "exit(4)", expected=1)
        self.assertIn("failed", self.cli("resume", self.root))
        self.cli("conclude", self.root, "T2", "contradicted", "No", expected=2)

    def test_refuse_symlink(self):
        (self.root / "files/link").symlink_to(self.script)
        self.cli("asset", self.root, "A2", "link", "Oops", expected=2)
        self.cli("asset", self.root, "A2", "../research.json", "Oops", expected=2)

    def test_empty_figure_can_be_regenerated_before_pinning(self):
        record = self.root / "research.json"
        before = record.read_bytes()
        for name in ("plot.svg", "plot.PNG", "plot.pdf"):
            (self.root / "files" / name).touch()
            self.cli("asset", self.root, "A2", name, "Figure", expected=2)
            self.assertEqual(record.read_bytes(), before)
        (self.root / "files/plot.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><circle r="1"/></svg>'
        )
        self.cli("asset", self.root, "A2", "plot.svg", "Figure")
        (self.root / "files/empty.txt").touch()
        self.cli("asset", self.root, "A3", "empty.txt", "Expected empty output")

    def test_release(self):
        self.cli("checkpoint", self.root, "Try the control")
        self.assertIn("Try the control", self.cli("resume", self.root))
        self.cli("run", self.root, "T1", "python3", "different.py", expected=2)
        self.cli("run", self.root, "T1", "python3", "double.py")
        self.cli("run", self.root, "T1", "python3", "double.py", expected=2)
        self.cli("conclude", self.root, "T1", "supported", "8")
        self.add(
            "claims",
            [
                dict(
                    id="C1",
                    text="Positive",
                    limits="n=1",
                    evidence=["T1"],
                    status="supported",
                )
            ],
        )
        self.add(
            "links", [dict(**{"from": "C1"}, relation="uses", to="S1", note="Demo")]
        )
        self.assertIn("Multiply by 2", self.cli("show", self.root, "C1"))
        self.add(
            "paper",
            dict(
                title="Calculation",
                abstract="It worked [T1]",
                authors=["Fixtures"],
                limitations=["Only one value."],
                questions=["What about zero?"],
                sections=[dict(title="Method", body="A single example [S1].")],
            ),
        )
        secret = self.base / "secret"
        secret.write_text("private material")
        self.cli("pin", self.root, "S1", secret)
        (self.root / "files/unauthorized").write_text("private material")
        out = self.base / "study"
        self.cli("export", self.root, out, "--no-pdf")
        self.cli("verify", out)
        live = json.loads(self.cli("recall", self.root, "Positive"))
        self.assertEqual(live, json.loads(self.cli("recall", out, "Positive")))
        self.assertEqual({hit["id"] for hit in live["hits"]}, {"T1", "C1"})
        self.assertIn("Multiply by 2", self.cli("show", out, "C1"))
        self.cli("recall", out, "positive", "--path", "A", expected=2)
        runs = json.loads(self.cli("verify", out, "--receipts"))["runs"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["test"], "T1")
        self.assertEqual(runs[0]["directory"], "files/")
        self.assertEqual(runs[0]["inputs"][0]["file"], "files/double.py")
        self.assertEqual((out / runs[0]["output"]["file"]).read_text(), "8\n")
        self.cli("export", self.root, out, "--no-pdf", expected=2)
        for f in out.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"private material", f.read_bytes())
        self.cli("fork", out, out / "oops", "Change?", expected=2)
        self.cli("verify", out)
        self.assertFalse((out / "oops").exists())
        archive = self.base / "download.zip"
        (out / ".git").mkdir()
        (out / ".git/private").write_text("private material")
        self.cli("bundle", out, archive)
        self.cli("bundle", out, archive, expected=2)
        with ZipFile(archive) as z:
            self.assertNotIn(".git/private", z.namelist())
            z.extractall(self.base / "unpacked")
        self.cli("verify", self.base / "unpacked")
        os.mkfifo(out / "surprise")
        self.cli("verify", out, expected=2)
        (out / "surprise").unlink()
        child = self.base / "child"
        self.cli("fork", out, child, "What about zero?")
        new = json.loads((child / "research.json").read_bytes())
        self.assertEqual(
            new["parent"]["id"],
            json.loads((out / "research-pack.json").read_bytes())["id"],
        )
        self.assertNotIn("paper", new)
        self.cli("verify", out)
        (out / "files/double.py").write_text("changed")
        self.cli("verify", out, expected=2)
        self.cli("fork", out, self.base / "another", "Why?", expected=2)

    def test_pinned_source_changed(self):
        src = self.base / "source"
        src.write_text("original")
        self.cli("pin", self.root, "S1", src)
        (self.root / "private/sources/S1").write_text("revised")
        self.cli("resume", self.root, expected=2)

    def test_malformed_record(self):
        payload = self.base / "bad.json"
        payload.write_text('["missing object"]')
        self.cli("add", self.root, "claims", payload, expected=2)
        self.cli("resume", self.root)

    def test_source_without_url(self):
        self.add(
            "sources",
            dict(id="S2", title="Logbook", locator="page 8", note="Local source"),
        )
        self.cli("show", self.root, "S2")

    def test_missing_dependency(self):
        (self.root / "files/undeclared.txt").write_text("hidden input")
        self.add(
            "tests",
            dict(
                id="T2",
                hypothesis="Read",
                method="Deliberate omission",
                command="""python3 -c "print(open('undeclared.txt').read())" """,
                status="planned",
                evidence=["A1"],
            ),
        )
        self.cli(
            "run",
            self.root,
            "T2",
            "python3",
            "-c",
            "print(open('undeclared.txt').read())",
            expected=1,
        )
        self.assertIn(
            "FileNotFoundError", (self.root / "private/runs/T2/stderr").read_text()
        )

    def test_actual_coordinator_loss(self):
        script = self.root / "files/live.py"
        script.write_text(
            "import time, pathlib\npathlib.Path('active').touch()\nfor i in range(120):\n    if pathlib.Path('stop').exists(): break\n    time.sleep(.05)\n"
        )
        self.cli("asset", self.root, "A2", "live.py", "Slow test")
        self.add(
            "tests",
            dict(
                id="T2",
                hypothesis="Slow",
                method="Wait",
                command="python3 live.py",
                status="planned",
                evidence=["A2"],
            ),
        )
        self.cli("checkpoint", self.root, "Run T2")
        wd = self.root / "private/runs/T2/files"
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "pet_theory",
                "run",
                self.root,
                "T2",
                "python3",
                "live.py",
            ]
        )
        try:
            for _ in range(80):
                if (wd / "active").exists():
                    break
                time.sleep(0.05)
            self.assertTrue((wd / "active").exists())
            process.kill()
            process.wait(timeout=3)
            self.assertIn("Uncertain", self.cli("resume", self.root))
            self.cli(
                "conclude", self.root, "T2", "interrupted", "Lost receipt", expected=2
            )
        finally:
            if wd.exists():
                (wd / "stop").touch()
            if process.poll() is None:
                process.kill()
            process.wait(timeout=3)
        for _ in range(50):
            res = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pet_theory",
                    "conclude",
                    self.root,
                    "T2",
                    "interrupted",
                    "Lost receipt",
                ],
                capture_output=True,
            )
            if res.returncode == 0:
                break
            time.sleep(0.05)
        self.assertEqual(res.returncode, 0)
        self.assertNotEqual(json.loads(self.cli("resume", self.root))["next"], "Run T2")
