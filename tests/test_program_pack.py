"""Public handoff from a programme with one examined and one queued path."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from pet_theory import model, programme, program_pack, release, workspace


def reseal(root):
    # Simulate an untrusted author recomputing checksums after changing the pack.
    sums = root / "SHA256SUMS"
    files = sorted(f for f in root.rglob("*") if f.is_file() and f != sums)
    sums.write_text(release.sums(root, files))


class ProgrammePack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "working programme"
        self.pack = self.base / "public snapshot"
        self.child = self.base / "follow up"
        self.p = programme.new(self.root, "How does doubling work?", 5)
        self.row = programme.path(
            self.root, self.p, "A", "At four?", "Check a positive value"
        )
        self.study = self.root / "paths/A"
        self.record = self.study / "research.json"
        self.doc = model.read(self.record)
        programme.take(self.p, self.row, self.doc, "Lead")
        programme.save(self.root, self.p)

    def settle(self, *, paper=False):
        for path in ("private/sources/S", "files/unregistered", "private/runs/stderr"):
            (self.study / path).write_text("private material")
        (self.root / "private/versions/old").write_text("private material")
        (self.study / "files/calc.py").write_text("print(2 * 4)\n")
        self.doc.update(
            rights="Credit the dataset creator.",
            artifacts=[workspace.artifact(self.study, "A1", "calc.py", "Example")],
            sources=[
                dict(
                    id="S",
                    title="Example",
                    locator="Row 1",
                    note="Example only",
                    sha256=model.digest(self.study / "private/sources/S"),
                )
            ],
            tests=[
                dict(
                    id="T",
                    hypothesis="Positive at four",
                    method="Double four",
                    command="python3 calc.py",
                    evidence=["A1"],
                    status="observed",
                    result="8",
                )
            ],
        )
        if paper:
            self.doc["claims"] = [
                dict(
                    id="C",
                    text="Positive",
                    limits="At four",
                    status="observed",
                    evidence=["T"],
                )
            ]
            self.doc["paper"] = dict(
                title="Doubling four",
                authors=["Test"],
                abstract="An example [T].",
                limitations=["One input."],
                questions=["Zero?"],
                sections=[dict(title="Method", body="See [A1].")],
            )
        # Preserve these exact bytes, even though the workspace normally indents them.
        self.record.write_text(json.dumps(self.doc))
        programme.submit(
            self.row, self.doc, ["T"], "Four", "Other values", "Unknown", "Try zero"
        )
        programme.decide(
            self.row, self.doc, "paused", "Reviewer", "One case", "Try zero"
        )
        programme.path(
            self.root, self.p, "B", "At zero?", "Check the boundary", origin="A"
        )
        self.p.update(status="paused", next="Check zero.")
        programme.save(self.root, self.p)

    def test_partial_dossier_round_trip(self):
        self.settle()
        archive, copy = self.base / "bundle.zip", self.base / "unpacked"
        with patch(
            "subprocess.Popen", side_effect=AssertionError("Executed imported code")
        ):
            program_pack.export(self.root, self.pack, pdf=False)
            self.assertEqual(program_pack.verify(self.pack), self.p)
            self.assertIn(
                "Credit the dataset creator.", (self.pack / "README.md").read_text()
            )
            self.assertNotIn("status.html", (self.pack / "index.html").read_text())
            (self.pack / ".git").mkdir()
            (self.pack / ".git/config").write_text("private material")
            program_pack.bundle(self.pack, archive)
            with ZipFile(archive) as z:
                self.assertEqual(
                    set(z.namelist()),
                    {
                        "README.md",
                        "pack.json",
                        "programme.json",
                        "SHA256SUMS",
                        "index.html",
                        "paths/A/research.json",
                        "paths/A/files/calc.py",
                        "paths/B/research.json",
                    },
                )
                for name in z.namelist():
                    self.assertNotIn(b"private material", z.read(name))
                z.extractall(copy)
            self.child.mkdir()
            program_pack.fork(copy, self.child, "Does this generalize?", 2)
            child, studies = programme.load(self.child)
            self.assertEqual(studies["A"], self.doc)
            self.assertEqual(
                (child["used"], child["limit"], child["status"]), (1, 3, "active")
            )
            self.assertNotEqual(child["id"], self.p["id"])
            self.assertEqual(
                child["parent"]["sha256"], model.digest(copy / "programme.json")
            )
            self.assertEqual(
                (self.child / "private/parent.json").read_bytes(),
                (copy / "programme.json").read_bytes(),
            )
            self.assertEqual(
                (self.child / "paths/A/research.json").read_bytes(),
                self.record.read_bytes(),
            )
            self.assertTrue((self.child / "paths/B/private/versions").is_dir())
            self.assertFalse(any((self.child / "paths/A/private/sources").iterdir()))
            self.assertTrue((self.child / "paths/A/status.html").is_file())
            (self.child / "paths/A/files/calc.py").write_text("changed")
            self.assertEqual(program_pack.verify(copy), self.p)

    def test_reader_and_manifest_alias(self):
        self.settle(paper=True)
        program_pack.export(self.root, self.pack, pdf=False)
        path = self.pack / "paths/A"
        self.assertIn(
            'href="paths/A/index.html"', (self.pack / "index.html").read_text()
        )
        self.assertIn('href="research-pack.json"', (path / "index.html").read_text())
        self.assertFalse((path / "paper.pdf").exists())
        self.assertEqual(release.verify(path)["id"], self.doc["id"])
        release.bundle(path, self.base / "substudy.zip")
        (path / "research-pack.json").write_text("{}")
        reseal(path)
        reseal(self.pack)
        with self.assertRaisesRegex(ValueError, "manifest differs"):
            program_pack.verify(self.pack)

    def test_refuse_open_work_and_unresolved_trials(self):
        with self.assertRaises(ValueError):
            program_pack.export(self.root, self.pack, pdf=False)
        self.settle()
        for state in ("planned", "running", "ran"):
            with self.subTest(state=state):
                self.doc["tests"][0]["status"] = state
                self.record.write_text(model.dump(self.doc))
                self.row["digest"] = self.row["rounds"][-1]["after"] = (
                    programme.record_hash(self.doc)
                )
                (self.root / "programme.json").write_text(model.dump(self.p))
                with self.assertRaises(ValueError):
                    program_pack.export(self.root, self.pack, pdf=False)
        self.assertFalse(self.pack.exists())

    def test_standalone_fork_pins_unmodified_manifest_bytes(self):
        self.settle(paper=True)
        program_pack.export(self.root, self.pack, pdf=False)
        source = self.pack / "paths/A"
        original = source / "research-pack.json"
        self.assertNotEqual(original.read_text(), model.dump(self.doc))
        self.child.mkdir(mode=0o700)
        prior = self.child.stat()
        release.fork(source, self.child, "Does this generalize?")
        self.assertTrue(os.path.samestat(prior, self.child.stat()))
        self.assertEqual(self.child.stat().st_mode, prior.st_mode)
        parent = self.child / "private/parent.json"
        inherited = model.read(self.child / "research.json")
        self.assertEqual(parent.read_bytes(), original.read_bytes())
        self.assertEqual(model.digest(parent), inherited["parent"]["sha256"])
        self.assertNotIn("paper", inherited)
        self.assertEqual(self.p, program_pack.verify(self.pack))

    def test_programme_fork_into_current_directory_preserves_handles(self):
        self.settle()
        program_pack.export(self.root, self.pack, pdf=False)
        self.child.mkdir(mode=0o700)
        prior = self.child.stat()
        program_pack.fork(self.pack, self.child, "New?", 1)
        self.assertTrue(os.path.samestat(prior, self.child.stat()))
        self.assertEqual(self.child.stat().st_mode, prior.st_mode)
        self.assertTrue((self.child / "programme.json").is_file())

    def test_standalone_fork_is_atomic_and_refuses_symlink_destination(self):
        self.settle(paper=True)
        program_pack.export(self.root, self.pack, pdf=False)
        source = self.pack / "paths/A"
        with patch.object(release, "copy_files", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                release.fork(source, self.child, "More?")
        self.assertFalse(self.child.exists())
        self.child.mkdir()
        alias = self.base / "alias"
        alias.symlink_to(self.child)
        with self.assertRaises(ValueError):
            release.fork(source, alias, "More?")
        self.assertEqual(list(self.child.iterdir()), [])

    def test_check_metadata_before_copying(self):
        self.settle()
        manifest = self.root / "programme.json"
        moved = self.root / "previous"
        manifest.rename(moved)
        manifest.symlink_to(moved)
        with self.assertRaises(ValueError):
            program_pack.export(self.root, self.pack, pdf=False)
        manifest.unlink()
        moved.rename(manifest)
        program_pack.export(self.root, self.pack, pdf=False)
        sums = self.pack / "SHA256SUMS"
        moved = self.base / "checksums"
        sums.rename(moved)
        sums.symlink_to(moved)
        with self.assertRaises(ValueError):
            program_pack.verify(self.pack)

    def test_failed_print_leaves_no_dossier(self):
        self.settle()
        with patch("pet_theory.reader.browser_path", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "--no-pdf"):
                program_pack.export(self.root, self.pack, pdf=True)
        self.assertFalse(self.pack.exists())
        program_pack.export(self.root, self.pack, pdf=False)
        (self.pack / "report.pdf").write_text("missing PDF header")
        reseal(self.pack)
        with self.assertRaisesRegex(ValueError, "Invalid PDF"):
            program_pack.verify(self.pack)

    def test_bad_standalone_paper_fails_even_after_resealing(self):
        self.settle(paper=True)
        release.export(self.study, self.doc, self.pack, pdf=False)
        for malformed in ("missing PDF header", "%PDF-1.6\ntruncated"):
            (self.pack / "paper.pdf").write_text(malformed)
            reseal(self.pack)
            with self.assertRaisesRegex(ValueError, "Invalid PDF"):
                release.verify(self.pack)

    def test_refuse_traversal_and_nonregular_entries(self):
        self.settle()
        program_pack.export(self.root, self.pack, pdf=False)
        target = self.pack / "paths/A/research.json"
        target.unlink()
        target.symlink_to(self.record)
        with self.assertRaises(ValueError):
            program_pack.verify(self.pack)
        target.unlink()
        os.mkfifo(target)
        with self.assertRaises(ValueError):
            program_pack.verify(self.pack)
        target.unlink()
        shutil.copyfile(self.record, target)
        for key in ("../escape", "/tmp", "a/b", "A\\B", ".."):
            with self.subTest(key=key):
                self.row["id"] = key
                (self.pack / "programme.json").write_text(model.dump(self.p))
                reseal(self.pack)
                with self.assertRaises(ValueError):
                    program_pack.verify(self.pack)

    def test_no_overwrites_or_writes_inside_original(self):
        self.settle()
        program_pack.export(self.root, self.pack, pdf=False)
        for action, args in (
            (program_pack.export, (self.root, self.root / "out", False)),
            (program_pack.export, (self.root, self.pack, False)),
            (program_pack.fork, (self.pack, self.pack / "child", "New?", 1)),
            (program_pack.fork, (self.pack, self.root, "New?", 1)),
            (program_pack.bundle, (self.pack, self.pack / "offline.zip")),
            (program_pack.bundle, (self.pack, self.record)),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                action(*args)
        self.assertEqual(program_pack.verify(self.pack), self.p)

    def test_resealed_unregistered_or_changed_file(self):
        self.settle()
        program_pack.export(self.root, self.pack, pdf=False)
        extra = self.pack / "paths/A/files/extra"
        extra.touch()
        reseal(self.pack)
        with self.assertRaises(ValueError):
            program_pack.fork(self.pack, self.child, "New?", 1)
        self.assertFalse(self.child.exists())
        extra.unlink()
        (self.pack / "paths/A/files/calc.py").write_text("changed")
        reseal(self.pack)
        with self.assertRaises(ValueError):
            program_pack.verify(self.pack)

    @unittest.skipUnless(
        shutil.which("chromium") and shutil.which("pdftotext"), "Needs PDF tools"
    )
    def test_printed_report_and_paper(self):
        self.settle(paper=True)
        program_pack.export(self.root, self.pack, pdf=True)
        self.assertIn('href="report.pdf"', (self.pack / "index.html").read_text())
        for path, phrase in (
            ("report.pdf", "How does doubling work?"),
            ("paths/A/paper.pdf", "Doubling four"),
        ):
            data = subprocess.check_output(
                ["pdftotext", self.pack / path, "-"], text=True, timeout=15
            )
            self.assertIn(phrase.casefold(), " ".join(data.split()).casefold())
            if path == "report.pdf":
                first_page = data.split("\f")[0]
                self.assertIn(
                    json.loads((self.pack / "programme.json").read_text())["id"],
                    first_page,
                )
                self.assertIn("Open at submission", data)
            self.assertNotIn(str(self.base), data)
            if shutil.which("pdfinfo"):
                links = subprocess.check_output(
                    ["pdfinfo", "-url", self.pack / path], text=True, timeout=15
                )
                self.assertNotIn("file:", links)
