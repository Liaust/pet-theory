import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Installation(unittest.TestCase):
    def test_agent_handoff_from_the_published_instructions(self):
        guide = (ROOT / "INSTALLATION.md").read_text()
        for host, directory in (("codex", ".agents"), ("claude", ".claude")):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp) / "my research"
                project.mkdir()
                self.assertIn(f'--host {host} --project "$project"', guide)
                result = subprocess.run(
                    [
                        sys.executable,
                        "-IB",
                        ROOT / "install.py",
                        "--host",
                        host,
                        "--project",
                        project,
                    ],
                    cwd=project,
                    input="",
                    text=True,
                    capture_output=True,
                    check=True,
                )
                skill = project / directory / "skills/pet-theory"
                self.assertIn(str(skill / "SKILL.md"), result.stdout)
                tool = [sys.executable, "-IB", skill / "scripts/pet.py"]
                doctor = json.loads(
                    subprocess.check_output([*tool, "doctor"], cwd=project)
                )
                self.assertTrue(doctor["workspace_supported"])
                state = json.loads(
                    subprocess.check_output(
                        [*tool, "setup", ".", "--show"], cwd=project
                    )
                )
                self.assertEqual(state["state"], "new")
                self.assertIn("references/onboarding.md", state["next"])
                self.assertEqual(list(project.iterdir()), [project / directory])
                # Check the shipped skill, without relying on the checkout's docs.
                linked = set(
                    re.findall(
                        r"\]\(references/([\w-]+\.md)\)",
                        (skill / "SKILL.md").read_text(),
                    )
                )
                self.assertEqual(
                    linked, {doc.name for doc in (skill / "references").glob("*.md")}
                )

    def test_isolated(self):
        for host, directory in (("codex", ".agents"), ("claude", ".claude")):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp) / "clean room"
                args = [
                    sys.executable,
                    "-I",
                    ROOT / "install.py",
                    "--project",
                    project,
                    "--host",
                    host,
                ]
                for _ in range(2):
                    subprocess.run(args, cwd=tmp, capture_output=True, check=True)
                skill = project / directory / "skills/pet-theory"
                self.assertTrue((skill / "SKILL.md").is_file())
                self.assertFalse(any(skill.rglob("daily.csv")))
                cmd = [sys.executable, "-I", skill / "scripts/pet.py"]
                subprocess.run(
                    [*cmd, "init", "experiment", "Can this resume?"],
                    cwd=project,
                    check=True,
                    capture_output=True,
                )
                state = subprocess.check_output(
                    [*cmd, "resume", "experiment"], cwd=project
                )
                self.assertIn(b"Can this resume?", state)
                custom = skill / "SKILL.md"
                custom.write_text("Keep changes")
                self.assertNotEqual(
                    subprocess.run(args, cwd=tmp, capture_output=True).returncode, 0
                )
                self.assertEqual(custom.read_text(), "Keep changes")

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".agents").symlink_to(tmp)
            run = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    ROOT / "install.py",
                    "--project",
                    target,
                    "--host",
                    "codex",
                ],
                capture_output=True,
            )
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse((target / "skills").exists())

    def test_project_install_avoids_global_settings_and_release_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            shared = Path(tmp) / "shared"
            pack = Path(tmp) / "pack"
            pack.mkdir()
            (pack / "SHA256SUMS").write_text("preserve")
            (pack / "programme.json").write_text("{}")
            for host, project in (
                ("codex", pack / "paths" / "new"),
                ("codex", home),
                ("claude", home),
                ("claude", shared),
                ("codex", pack),
            ):
                result = subprocess.run(
                    [
                        sys.executable,
                        "-IB",
                        ROOT / "install.py",
                        "--host",
                        host,
                        "--project",
                        project,
                    ],
                    env={
                        **os.environ,
                        "HOME": str(home),
                        "CLAUDE_CONFIG_DIR": str(shared / ".claude"),
                    },
                    capture_output=True,
                )
                self.assertNotEqual(result.returncode, 0)
            self.assertFalse(home.exists())
            self.assertFalse(shared.exists())
            self.assertEqual(
                {p.name for p in pack.iterdir()}, {"SHA256SUMS", "programme.json"}
            )
