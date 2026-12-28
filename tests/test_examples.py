"""Public examples. Only execute the two reviewed programs pinned here."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from pet_theory.model import digest
from pet_theory.release import verify

SITE = Path(__file__).resolve().parents[1] / "site"
DATA = "68670cdb88a518704f1183cbf7e00ade02aad546a8391fe6ee448a7a40841468"
BASE = "04d6344afa18377eb90e33abc70f3579af8d01b244b66d7b8ee9fe032d26de15"


class ExampleHandoff(unittest.TestCase):
    def test_downloads(self):
        for name in ("study", "challenge"):
            root = SITE / name
            with self.subTest(pack=name), ZipFile(SITE / f"{name}.zip") as archive:
                verify(root)
                files = [p for p in root.rglob("*") if p.is_file()]
                self.assertCountEqual(
                    archive.namelist(), [f.relative_to(root).as_posix() for f in files]
                )
                for f in files:
                    self.assertEqual(
                        archive.read(f.relative_to(root).as_posix()), f.read_bytes()
                    )
                self.assertEqual((root / "paper.pdf").read_bytes()[:5], b"%PDF-")

    def test_handoff(self):
        study = verify(SITE / "study")
        child = verify(SITE / "challenge")
        self.assertEqual(digest(SITE / "study/research-pack.json"), BASE)
        self.assertEqual(
            child["parent"],
            dict(id=study["id"], question=study["question"], sha256=BASE),
        )
        self.assertEqual(child["tests"][0], study["tests"][0])
        for asset in study["artifacts"]:
            self.assertIn(asset, child["artifacts"])
        self.assertNotEqual(child["paper"], study["paper"])

    def replay(self, pack, test_index, script, pin, *args):
        root = SITE / pack
        manifest = verify(root)
        test = manifest["tests"][test_index]
        self.assertEqual(test["status"], "inconclusive")
        output = test["receipt"]["output"]
        files = {a["id"]: root / a["path"] for a in manifest["artifacts"]}
        with tempfile.TemporaryDirectory() as work:
            for filename, sha in ((script, pin), ("daily.csv", DATA)):
                path = Path(work) / filename
                shutil.copyfile(root / "files" / filename, path)
                self.assertEqual(digest(path), sha)
            actual = subprocess.run(
                [sys.executable, "-IBS", script, *args],
                cwd=work,
                capture_output=True,
                timeout=60,
                check=True,
            ).stdout
        self.assertEqual(actual, files[output].read_bytes())
        return json.loads(actual)

    def test_depth(self):
        result = self.replay(
            "study",
            0,
            "analyze.py",
            "65f4882ef3ea6f79dd49b771ff493eb2aaa3ddd58f2dd52b4da4a9c6137d3f7d",
        )
        self.assertEqual(result["complete_weeks"], 1564)
        self.assertEqual(result["difference_mm_day"], 0.036829)
        self.assertEqual(result["bootstrap_95_mm_day"], [-0.083459, 0.155192])

    def test_duration(self):
        result = self.replay(
            "challenge",
            1,
            "duration.py",
            "6005f0086921642740675166000e64a25751ad1f38fdec12d171a68527210ea0",
            ".",
        )
        self.assertEqual(result["baseline_manifest_sha256"], BASE)
        self.assertEqual(result["daily_csv_sha256"], DATA)
        self.assertEqual(result["weekend_minus_weekday"], 0.709719)
        self.assertEqual(result["bootstrap"]["interval_95"], [-4.710942, 6.40716])
