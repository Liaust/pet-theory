import json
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
        self.cli("export", self.root, out, "--no-pdf", expected=2)
        for f in out.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"private material", f.read_bytes())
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
