"""Exercise the plugin entry points without installing either host."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class Plugins(unittest.TestCase):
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
