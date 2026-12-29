"""Private programme configuration through the public skill launcher."""

import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

BASE = Path(__file__).resolve().parents[1]
PT = [sys.executable, "-IB", str(BASE / "skills/pet-theory/scripts/pet.py")]


class OnboardingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.lab = self.temp / "My lab"
        self.saved = self.lab / "private/onboarding.json"
        self.source = self.temp / "choices.json"
        self.call("discover", self.lab, "Stellar winds", "--limit", "3", "--guided")
        self.form = json.loads(self.call("onboard", self.lab))
        self.base = self.form["template"]

    def call(self, *args, ok=True, **env):
        result = subprocess.run(
            [*PT, *args],
            cwd=self.temp,
            text=True,
            capture_output=True,
            timeout=10,
            env={**os.environ, **env},
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(
            result.returncode, 0 if ok else 2, result.stderr + result.stdout
        )
        return result.stdout if ok else result.stderr

    def choose(self, ok=True, **changes):
        self.source.write_text(json.dumps({**self.base, **changes}))
        return self.call("onboard", self.lab, self.source, ok=ok)

    def test_preview_has_no_authority(self):
        self.assertFalse(self.form["configured"])
        self.assertIsNone(self.form["current"])
        self.assertEqual(self.form["programme"]["limit"], 3)
        self.assertTrue(self.form["questions"])
        for key in (
            "search",
            "downloads",
            "institution",
            "zotero",
            "code",
            "delegate",
            "drive",
        ):
            self.assertIs(self.base[key], False)
        self.assertEqual(self.base["mapping"], "essential")
        team = json.loads(self.call("team", self.lab))
        self.assertIsNone(team["actual"])
        self.assertIn("host", team["capabilities"])
        self.assertEqual(team["requested"]["helper"]["effort"], "low")
        self.call("team", self.lab, "--write", "codex", ok=False)
        self.assertFalse(self.saved.exists())
        self.assertFalse((self.lab / ".codex").exists())
        self.choose(**self.form["suggested"])
        self.assertEqual(
            json.loads(self.call("team", self.lab))["current"], self.form["suggested"]
        )

    def test_scope_revocation_and_transplant(self):
        self.choose(
            institution=True,
            browser="handoff",
            downloads=True,
            max_pdfs=5,
            mapping="focused",
            max_papers=2,
            drive=True,
            autonomy="bounded",
            max_turns=3,
            preset="economical",
        )
        team = json.loads(self.call("team", self.lab))
        self.assertTrue(team["current"]["institution"])
        self.assertEqual(team["requested"]["lead"]["effort"], "medium")
        self.assertEqual(self.saved.stat().st_mode & 0o077, 0)
        other = self.temp / "other"
        self.call("discover", other, "Other field", "--limit", "1")
        shutil.copyfile(self.saved, other / "private/onboarding.json")
        self.call("team", other, ok=False)
        self.choose()
        self.assertEqual(
            json.loads(self.call("onboard", self.lab))["current"], self.base
        )
        self.assertEqual(
            json.loads(self.call("team", self.lab))["programme"]["used"], 0
        )

    def test_guided_assignment_requires_choices_and_holds_them_stable(self):
        state = json.loads(self.call("resume", self.lab))
        self.assertEqual(state["onboarding"], "required")
        for key in ("A", "B"):
            self.call(
                "path", self.lab, key, f"Question {key}", "--why", "Check prior work"
            )
        self.call("take", self.lab, "A", "lead-a", ok=False)
        self.choose(**self.form["suggested"])
        self.call("take", self.lab, "A", "solo")
        self.call("take", self.lab, "B", "second", ok=False)
        self.choose(ok=False, delegate=True, max_workers=2)
        self.assertEqual(
            json.loads(self.call("team", self.lab))["current"], self.form["suggested"]
        )

    def test_invalid_choices_leave_current_permissions_intact(self):
        self.choose(search=True)
        before = self.saved.read_bytes()
        for change in (
            dict(search=1),
            dict(extra="secret"),
            dict(autonomy="always"),
            dict(institution=True),
            dict(browser="selected"),
            dict(max_workers=1),
            dict(delegate=True, max_workers=True),
            dict(drive=True, max_turns=1),
            dict(downloads=True),
            dict(max_pdfs=-1),
            dict(mapping="focused"),
            dict(max_papers=3),
            dict(preset="custom"),
            dict(roles={"typo": {}}),
            dict(roles={"lead": {"effort": 5}}),
            dict(roles={"critic": {"prompt": "secret"}}),
            dict(roles={"helper": {"model": "sk-secret"}}),
            dict(roles={"helper": {"model": "gpt-5-sk-secret"}}),
            dict(roles={"helper": {"model": "claude-opus-token-secret"}}),
            dict(roles={"coordinator": {"model": "https://private"}}),
            dict(roles={"lead": {"model": "gpt-5\nother = 'secret'"}}),
        ):
            with self.subTest(change=change):
                error = self.choose(ok=False, **change)
                self.assertNotIn("secret", error)
        for text in ('{"search":true}', '{"search":true,' + json.dumps(self.base)[1:]):
            self.source.write_text(text)
            self.call("onboard", self.lab, self.source, ok=False)
        self.assertEqual(self.saved.read_bytes(), before)

    def test_role_files_and_private_handoff(self):
        self.choose(
            delegate=True,
            max_workers=1,
            preset="custom",
            roles={"critic": {"model": "gpt-5", "effort": "high"}},
        )
        self.call("team", self.lab, "--write", "claude", ok=False)
        self.assertFalse((self.lab / ".claude").exists())
        result = json.loads(self.call("team", self.lab, "--write", "codex"))
        self.assertEqual(len(result["created"]), 4)
        roles = self.lab / ".codex/agents"
        keep = (roles / "pet-critic.toml").stat()
        retry = json.loads(self.call("team", self.lab, "--write", "codex"))
        self.assertEqual(retry["created"], [])
        missing = roles / "pet-lead.toml"
        missing.unlink()
        repair = json.loads(self.call("team", self.lab, "--write", "codex"))
        self.assertEqual(repair["created"], [str(missing)])
        self.assertEqual(
            (roles / "pet-critic.toml").stat().st_mtime_ns, keep.st_mtime_ns
        )
        critic = tomllib.loads((roles / "pet-critic.toml").read_text())
        self.assertEqual(critic["model"], "gpt-5")
        self.assertEqual(critic["model_reasoning_effort"], "high")
        self.assertIn("independently", critic["developer_instructions"])
        self.assertNotIn("Stellar winds", critic["developer_instructions"])
        self.choose(
            delegate=True,
            max_workers=2,
            preset="frontier",
            roles={"helper": {"model": "haiku", "effort": "inherit"}},
        )
        self.call("team", self.lab, "--write", "claude")
        helper = (self.lab / ".claude/agents/pet-helper.md").read_text()
        self.assertTrue(helper.startswith("---\n"))
        self.assertIn('model: "haiku"', helper)
        self.assertNotIn("effort:", helper)
        self.assertIn(
            'effort: "xhigh"', (self.lab / ".claude/agents/pet-lead.md").read_text()
        )
        pack = self.temp / "pack"
        fork = self.temp / "fork"
        self.call("pause", self.lab, "Inspect coverage")
        self.call("export", self.lab, pack, "--no-pdf")
        self.call("verify", pack)
        for name in ("private", ".codex", ".claude"):
            self.assertFalse((pack / name).exists())
        self.assertNotIn("haiku", (pack / "programme.json").read_text())
        self.call("fork", pack, fork, "Try again", "--limit", "1")
        self.assertFalse(json.loads(self.call("team", fork))["configured"])

    def test_incomplete_allowance_cannot_silently_grant_access(self):
        broken = self.lab / "private/library.json"
        broken.write_text("{")
        self.choose(ok=False, code=True)
        self.assertFalse(self.saved.exists())
        broken.unlink()
        self.choose(delegate=True, max_workers=1)
        before = self.saved.read_bytes()
        self.source.write_text('{"code":true}')
        (self.lab / "private/focus.json").write_text("{")
        self.call("onboard", self.lab, self.source, "--patch", ok=False)
        self.assertEqual(before, self.saved.read_bytes())
        self.call("team", self.lab, "--write", "codex", ok=False)
        self.assertFalse((self.lab / ".codex").exists())

    def test_refuse_redirects_existing_files_and_global_targets(self):
        self.choose(delegate=True, max_workers=1)
        cfg = self.lab / ".codex"
        target = self.temp / "outside"
        target.mkdir()
        args = ("team", self.lab, "--write", "codex")
        self.call(*args, ok=False, HOME=str(self.lab))
        self.call(*args, ok=False, CODEX_HOME=str(cfg))
        self.call(*args, ok=False, CODEX_HOME=str(self.lab))
        self.assertFalse(cfg.exists())
        cfg.symlink_to(target)
        self.call(*args, ok=False)
        cfg.unlink()
        cfg.mkdir()
        roles = cfg / "agents"
        roles.symlink_to(target)
        self.call(*args, ok=False)
        roles.unlink()
        roles.mkdir()
        existing = roles / "pet-helper.toml"
        existing.symlink_to(target / "missing")
        self.call(*args, ok=False)
        self.assertEqual(list(target.iterdir()), [])
        existing.unlink()
        existing.write_text("keep")
        self.call(*args, ok=False)
        self.assertEqual(list(roles.iterdir()), [existing])
        self.assertEqual(existing.read_text(), "keep")
        self.saved.unlink()
        self.saved.symlink_to(target / "missing")
        self.call("team", self.lab, ok=False)
        self.choose(ok=False)
        self.assertTrue(self.saved.is_symlink())

    def test_active_host_cannot_change_choices(self):
        self.choose(delegate=True, max_workers=1)
        before = self.saved.read_bytes()
        private = self.lab / "private"
        with (private / "driver.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            (private / "driver.json").write_text(
                json.dumps(dict(status="running", turn="a" * 32))
            )
            self.call("team", self.lab)
            self.choose(ok=False, code=True)
            self.call("team", self.lab, "--write", "codex", ok=False)
        self.assertEqual(before, self.saved.read_bytes())
        self.assertFalse((self.lab / ".codex").exists())
