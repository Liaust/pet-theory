"""Exercise the plugin entry points without installing either host."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class Plugins(unittest.TestCase):
    @unittest.skipUnless(
        shutil.which("npm") and shutil.which("npx"), "Requires npm and npx"
    )
    def test_terminal_package_installs_offline_without_examples(self):
        package = read("package.json")
        # Claude Code automatically exposes a plugin's bin/ on PATH.
        self.assertNotEqual(Path(package["bin"]["pet-theory"]).parts[0], "bin")
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "new investigation"
            project.mkdir()
            env = dict(
                os.environ,
                npm_config_cache=str(Path(tmp) / "cache"),
                npm_config_offline="true",
                npm_config_update_notifier="false",
            )
            output = subprocess.check_output(
                [
                    "npm",
                    "pack",
                    "--silent",
                    "--ignore-scripts",
                    "--pack-destination",
                    tmp,
                ],
                cwd=ROOT,
                env=env,
                text=True,
                timeout=45,
            )
            package_file = Path(tmp) / output.strip().splitlines()[-1]
            subprocess.run(
                ["npx", "--yes", "--package=" + str(package_file), "pet-theory"],
                cwd=project,
                env=env,
                input="3\nBirds\n4\ny\n",
                text=True,
                timeout=45,
                check=True,
                capture_output=True,
            )
            self.assertFalse(any(project.rglob("daily.csv")))
            self.assertFalse(any(project.rglob("*.pdf")))
            for host in (".claude", ".agents"):
                base = project / host / "skills/pet-theory"
                script = base / "scripts/pet.py"
                state = json.loads(
                    subprocess.check_output(
                        [sys.executable, "-IB", script, "setup", ".", "--show"],
                        cwd=project,
                    )
                )
                self.assertEqual(state["interest"], "Birds")
                for ref in ("novelty", "institutional-access", "scientific-writing"):
                    self.assertTrue((base / "references" / (ref + ".md")).is_file())
                self.assertTrue(
                    (base / "scripts/runtime/site/reviewer-2.svg").is_file()
                )

    def test_marketplaces_share_one_skill(self):
        codex = read(".agents/plugins/marketplace.json")
        claude = read(".claude-plugin/marketplace.json")
        self.assertEqual(codex["name"], claude["name"])
        self.assertEqual(codex["name"], "liaust-pet-theory")
        (codex_entry,) = codex["plugins"]
        (claude_entry,) = claude["plugins"]
        self.assertEqual(codex_entry["source"], {"source": "local", "path": "./"})
        self.assertEqual(claude_entry["source"], "./")
        self.assertEqual(codex_entry["policy"]["installation"], "AVAILABLE")
        portable = read("plugin.json")
        native = read(".claude-plugin/plugin.json")
        for manifest, entry in ((portable, codex_entry), (native, claude_entry)):
            self.assertEqual(manifest["name"], entry["name"])
            self.assertEqual(manifest["name"], "pet-theory")
        self.assertEqual(portable["version"], native["version"])
        self.assertTrue(claude["description"] and claude_entry["description"])
        interface = portable["extensions"]["com.openai"]["interface"]
        for field in ("composerIcon", "logo"):
            icon = (ROOT / interface[field]).read_bytes()
            self.assertEqual(icon[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(icon[16:24], (512).to_bytes(4, "big") * 2)
        setup = portable["extensions"]["com.openai"]["onboardingSkill"]
        skill = ROOT / "skills/pet-theory/SKILL.md"
        self.assertTrue(skill.samefile(ROOT / setup))
        self.assertIn("name: pet-theory\n", skill.read_text(encoding="utf-8"))

    def test_clean_project_uses_plugin_runtime(self):
        plugin = read("plugin.json")
        skill = ROOT / plugin["extensions"]["com.openai"]["onboardingSkill"]
        script = skill.parent / "scripts/pet.py"
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "Empty project"
            project.mkdir()

            def run(*args):
                return subprocess.check_output(
                    [sys.executable, "-IB", script, *args], cwd=project, text=True
                )

            doctor = json.loads(run("doctor"))
            self.assertEqual(
                doctor["version"], plugin["version"].replace("-alpha.", "a")
            )
            self.assertEqual(list(project.iterdir()), [])
            run("discover", "lab", "Tidal pools", "--limit", "3", "--guided")
            form = json.loads(run("onboard", "lab"))
            self.assertFalse(form["configured"])
            self.assertEqual(form["programme"]["interest"], "Tidal pools")
            self.assertEqual(json.loads(run("resume", "lab"))["paths"], [])
            self.assertFalse(any(project.rglob("daily.csv")))
            self.assertEqual(list(project.iterdir()), [project / "lab"])
