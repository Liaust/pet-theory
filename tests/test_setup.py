"""Follow the project pointer across the installer and both hosts."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("skills/pet-theory")
TOOLS = SKILL / "scripts/pet.py"


class ProjectSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.project = self.tmp / "first lab"
        self.form = self.tmp / "review.json"
        self.entry = self.project / ".pet-theory/setup.json"
        self.install = [ROOT / "install.py", "--project", self.project]
        self.pt = self.project / ".agents" / TOOLS
        self.claude = self.project / ".claude" / TOOLS
        self.template = json.loads(self.call(*self.install, "--template"))
        self.template["hosts"] = ["codex", "claude"]
        self.assertFalse(self.project.exists())

    def call(self, *args, ok=True, keys=""):
        proc = subprocess.run(
            [sys.executable, "-IB", *args],
            input=keys,
            text=True,
            cwd=self.tmp,
            capture_output=True,
            timeout=20,
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode == 0, ok, proc.stderr + proc.stdout[:200])
        return proc.stdout if ok else proc.stderr

    def save(self, data):
        self.form.write_text(json.dumps(data))
        return self.form

    def test_setup_patch_resume_and_local_privacy(self):
        self.template.update(interest="I like corvids", limit=7, programme="crows")
        self.template["profile"].update(
            institution_hint=True,
            objective="discover",
            options=["outsider"],
            output="preprint",
        )
        self.call(*self.install, "--config", self.save(self.template))
        for tool in (self.pt, self.claude):
            state = json.loads(self.call(tool, "setup", self.project, "--show"))
            self.assertEqual(state["programme"], "crows")
            self.assertEqual(state["state"], "ready")
            for ref in ("institutional-access", "scientific-writing", "novelty"):
                self.assertTrue(
                    (tool.parents[1] / "references" / f"{ref}.md").is_file()
                )
        lab = self.project / "crows"
        self.assertEqual(self.entry.stat().st_mode & 0o077, 0)
        self.assertIn("private/", (lab / ".gitignore").read_text())
        profile = lab / "private/onboarding.json"
        self.assertEqual(profile.stat().st_mode & 0o077, 0)
        original = profile.read_bytes()
        self.call(
            self.pt, "onboard", lab, self.save({"downloads": True}), "--patch", ok=False
        )
        self.assertEqual(original, profile.read_bytes())
        self.call(self.claude, "onboard", lab, self.save({"search": True}), "--patch")
        result = json.loads(self.call(self.pt, "onboard", lab))
        self.assertEqual(result["current"], dict(self.template["profile"], search=True))
        self.assertIn(
            "institutional-access.md", self.call(self.claude, "weigh", lab, "--turn")
        )
        self.call(
            self.pt,
            "setup",
            self.project,
            "--config",
            self.save(self.template),
            ok=False,
        )
        self.call(self.pt, "setup", lab, "--show", ok=False)
        self.entry.write_text(json.dumps({"id": "bad", "programme": "crows"}))
        self.call(self.pt, "setup", self.project, "--show", ok=False)

    def test_pending_requires_confirmation_and_allows_reduced_scope(self):
        self.template["profile"].update(downloads=True, max_pdfs=7)
        self.call(*self.install, "--config", self.save(self.template))
        args = [self.pt, "setup", self.project]
        pending = json.loads(self.call(*args, "--show"))
        self.assertEqual(pending["suggestions"], self.template)
        self.call(*args, "--start", "I like ants", ok=False)
        self.assertFalse((self.project / "lab").exists())
        self.template["profile"].update(downloads=False, max_pdfs=0)
        self.call(*args, "--config", self.save(self.template))
        self.call(*args, "--start", "I like ants", "--confirm")
        self.assertEqual(
            json.loads(self.call(self.claude, "onboard", self.project / "lab"))[
                "current"
            ],
            self.template["profile"],
        )
        self.call(*args, "--start", "Different", "--confirm", ok=False)

    def test_interactive_cancel_and_review(self):
        self.call(*self.install, keys="q\n", ok=False)
        self.assertFalse(self.project.exists())
        self.call(*self.install, keys="3\nCrows\n4\ny\n")
        saved = json.loads(self.call(self.pt, "onboard", self.project / "lab"))
        self.assertEqual(
            saved["current"], dict(self.template["profile"], objective="discover")
        )

    def test_preflight_both_hosts_and_invalid_config(self):
        for bad in (
            dict(self.template, programme="../out"),
            dict(self.template, limit=True),
            dict(
                self.template, profile=dict(self.template["profile"], options=["magic"])
            ),
        ):
            self.call(*self.install, "--config", self.save(bad), ok=False)
            self.assertFalse(self.project.exists())
        file = self.project / ".claude" / SKILL / "SKILL.md"
        file.parent.mkdir(parents=True)
        file.write_text("custom")
        self.call(*self.install, "--config", self.save(self.template), ok=False)
        self.assertFalse(self.pt.exists())
        self.assertEqual(file.read_text(), "custom")
        self.assertFalse(self.entry.exists())
