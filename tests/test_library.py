"""Walk the public interface from an empty folder to a second agent's copy."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from pet_theory import release, evidence, library, shelf

BASE = Path(__file__).resolve().parents[1]
PAPERS = [BASE / "site" / name / "paper.pdf" for name in ("study", "challenge")]


class LiteratureTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.lab = self.base / "lab"
        self.data = self.base / "input.json"
        subprocess.run(
            [
                sys.executable,
                "-IB",
                BASE / "install.py",
                "--host",
                "codex",
                "--project",
                self.base,
            ],
            check=True,
            capture_output=True,
        )
        self.pt = self.base / ".agents/skills/pet-theory/scripts/pet.py"
        self.call("discover", "lab", "What does rainier mean?", "--limit", "3")
        self.form = self.ask("onboard", "lab")["template"]
        self.rows = [
            dict(title="Amount", doi="https://doi.org/10.1234/MAIN"),
            dict(title="Duration", doi="10.1234/longer", references=["10.1234/main"]),
            dict(title="Amount", doi="10.1234/main", openalex="W12345"),
        ]

    def call(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-IB", self.pt, *args],
            cwd=self.base,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(
            result.returncode,
            0 if ok else 2,
            str(args) + result.stderr + result.stdout[:400],
        )
        return result.stdout if ok else result.stderr

    def send(self, *args, value, ok=True):
        self.data.write_text(json.dumps(value))
        return self.call(*args, self.data, ok=ok)

    def ask(self, *args):
        return json.loads(self.call(*args))

    def configure(self, name="lab", **extra):
        self.send("onboard", name, value={**self.form, **extra})

    def test_restrict_public_search_to_selected_providers(self):
        self.configure(search=True, search_providers=["crossref"])
        profile = self.ask("onboard", "lab")["current"]
        # Asta snippets and OpenAlex citation traversal share their provider's grant.
        with patch.object(shelf, "providers") as remote:
            data = library.new()
            for action, provider in (
                ("search", "asta"),
                ("search", "snippets"),
                ("lookup", "asta"),
                ("search", "openalex"),
                ("related", None),
            ):
                args = SimpleNamespace(
                    action=action, provider=provider, query="rain", limit=1
                )
                with self.assertRaisesRegex(ValueError, "was not approved"):
                    shelf.ingest(args, data, profile)
            self.assertFalse(remote.mock_calls)
            remote.search.return_value = [self.rows[0]]
            query = SimpleNamespace(
                action="search", provider="crossref", query="rain", limit=1
            )
            result = shelf.ingest(query, data, profile)
            remote.search.assert_called_once_with("crossref", "rain", 1)
            self.assertEqual(result["results"][0]["title"], "Amount")
        for invalid in (["asta", "asta"], ["snippets"], "openalex", [], [False]):
            self.send(
                "onboard",
                "lab",
                "--patch",
                value={"search_providers": invalid},
                ok=False,
            )
        self.send("onboard", "lab", "--patch", value={"institution_hint": True})
        turn = self.ask("weigh", "lab", "--turn", "--brief")
        self.assertEqual(turn["permissions"]["search_providers"], ["crossref"])
        self.assertFalse(turn["permissions"]["institution"])
        self.assertIn("institutional-access.md", str(turn["instructions"]))

    def test_previous_profiles_keep_their_search_setting(self):
        original = dict(self.form)
        original.pop("search_providers")
        for search in (False, True):
            self.send("onboard", "lab", value=dict(original, search=search))
            current = self.ask("onboard", "lab")["current"]
            self.assertEqual(current, dict(self.form, search=search))

    def test_online_reading_is_private_and_distinct_from_a_pinned_pdf(self):
        self.configure()
        self.send("register", "lab", value=self.rows + [dict(title="No landing page")])
        note = "PRIVATE_TABLE_2. Appendix unchecked."
        self.call("reviewed", "lab", "W1", note, "--online", ok=False)
        self.configure(search=True)
        self.call("reviewed", "lab", "W3", note, "--online", ok=False)
        self.call("reviewed", "lab", "W1", note, ok=False)
        self.call("reviewed", "lab", "W1", note, "--online")
        record = self.ask("library", "lab", "W1")["record"]
        self.assertEqual(record["status"], "read online")
        self.assertEqual(record["online_review"], note)
        self.assertFalse(record["available"])
        self.assertNotIn("sha256", record)
        self.call("pages", "lab", "W1", "1", ok=False)
        self.call("path", "lab", "A", "Daylight?", "--why", "Read the totals")
        self.call("take", "lab", "A", "lead")
        self.call(
            "--unit",
            "1",
            "use",
            "lab",
            "W1",
            "A",
            "S1",
            "--locator",
            "Table 2",
            "--note",
            "Compare totals",
        )
        self.call("--unit", "1", "interrupt", "lab", "A", "Idle", "--confirmed-idle")
        self.call("pause", "lab", "Recheck the primary document")
        self.call("export", "lab", "out", "--no-pdf", "--include-library")
        self.call("verify", "out")
        guide = (self.base / "out/README.md").read_text()
        self.assertIn("no passage-level claim map", guide)
        self.assertIn("Recheck the primary document", guide)
        self.assertIn("--receipts", guide)
        for path in (self.base / "out").rglob("*"):
            if path.is_file():
                self.assertNotIn(note.encode(), path.read_bytes())
        reader = (self.base / "out/library.html").read_text()
        self.assertIn("<b>cited</b>", reader)
        self.assertNotIn("<b>read online</b>", reader)

    def test_denial_and_limits(self):
        self.assertEqual(self.ask("resume", "lab")["onboarding"], "required")
        self.send("register", "lab", value=self.rows, ok=False)
        self.configure(mapping="focused", max_papers=1)
        self.assertNotIn("plan-map", " ".join(self.ask("weigh", "lab")["reminders"]))
        self.configure()
        self.call("lookup", "lab", "10.1234/test", ok=False)
        self.call("zotero", "lab", self.data, ok=False)
        self.send("register", "lab", value=self.rows)
        self.call("attach", "lab", "W1", PAPERS[0], "--via", "provided", ok=False)
        self.call("focus", "lab", "W1", ok=False)
        self.configure(downloads=True, max_pdfs=1)
        for via in ("institution", "zotero"):
            self.call("attach", "lab", "W1", PAPERS[0], "--via", via, ok=False)
        self.call("fetch", "lab", "W1", "https://arxiv.org/pdf/1234.0001", ok=False)
        self.call("attach", "lab", "W1", PAPERS[0], "--via", "provided")
        self.call("attach", "lab", "W2", PAPERS[1], "--via", "provided", ok=False)
        self.assertEqual(self.ask("resume", "lab")["library"]["local_pdfs"], 1)
        self.call("path", "lab", "A", "Amount?", "--why", "Define endpoints")
        self.call("take", "lab", "A", "coordinator")
        self.call(
            "--unit", "1", "run", "lab/paths/A", "T1", "python3", "file.py", ok=False
        )
        self.send("--unit", "1", "register", "lab", value=self.rows, ok=False)
        self.call("--unit", "1", "interrupt", "lab", "A", "Idle", "--confirmed-idle")
        self.send("--unit", "1", "onboard", "lab", value=self.form, ok=False)
        self.call(
            "--unit",
            "1",
            "attach",
            "lab",
            "W1",
            PAPERS[0],
            "--via",
            "provided",
            ok=False,
        )
        self.call("pause", "lab", "Read a second study")
        self.call(
            "--unit", "1", "restart", "lab", "Late worker", "--extra", "5", ok=False
        )
        self.configure()
        (self.lab / "private/onboarding.json").unlink()
        self.assertEqual(self.ask("resume", "lab")["onboarding"], "required")

    def test_public_revision_and_interrupted_attachment(self):
        cfg = dict(self.form, search=True, downloads=True, max_pdfs=1)
        self.configure(**cfg)
        self.send("register", "lab", value=self.rows)
        data = library.load(self.lab)
        url = "https://arxiv.org/pdf/1234.1234"
        with patch.object(evidence, "public_pdf", return_value=PAPERS[0].read_bytes()):
            stored = evidence.acquire(self.lab, data, cfg, "W1", "public", url=url)
        self.assertEqual(library.public_view(data)["works"][0]["pdf_url"], url)
        data["works"][0]["pdf_url"] = "https://example.org/pdf/private"
        with self.assertRaises(ValueError):
            library.validate(data, public=True)
        # Simulate interruption between storing the file and committing the catalogue.
        summary = self.ask("resume", "lab")["library"]
        self.assertEqual(summary["unregistered_pdfs"], [stored.name])
        self.assertEqual(summary["allowance"]["remaining_pdfs"], 0)
        self.call("attach", "lab", "W1", stored, "--via", "provided")
        self.assertEqual(self.ask("resume", "lab")["library"]["local_pdfs"], 1)
        self.assertNotIn("pdf_url", self.ask("library", "lab", "W1")["record"])

    def test_cached_attachment_does_not_confirm_a_new_public_url(self):
        cfg = dict(self.form, downloads=True, max_pdfs=1)
        self.configure(**cfg)
        self.send("register", "lab", value=self.rows)
        self.call("attach", "lab", "W1", PAPERS[0], "--via", "provided")
        db = library.load(self.lab)
        url = "https://arxiv.org/pdf/1234.1234"
        with patch.object(evidence, "public_pdf") as get:
            with self.assertRaisesRegex(ValueError, "permission"):
                evidence.acquire(self.lab, db, cfg, "W1", "public", url=url)
            cfg["search"] = True
            with self.assertRaises(ValueError):
                evidence.acquire(self.lab, db, cfg, "W1", "public", url="file:///x")
            get.assert_not_called()
            get.return_value = PAPERS[1].read_bytes()
            with self.assertRaisesRegex(ValueError, "Revision changed"):
                evidence.acquire(self.lab, db, cfg, "W1", "public", url=url)
            self.assertNotIn("pdf_url", db["works"][0])
            get.return_value = PAPERS[0].read_bytes()
            for _ in range(2):
                evidence.acquire(self.lab, db, cfg, "W1", "public", url=url)
            self.assertEqual(get.call_count, 2)
            self.assertEqual(db["works"][0]["pdf_url"], url)
            self.assertEqual(len(list(library.copies(self.lab).glob("*.pdf"))), 1)

    def test_resolver_links_and_imported_references_preserve_work_identity(self):
        old = library.new()
        old["works"].append(
            dict(id="W1", title="Early title", url="https://doi.org/10.1234/ABC")
        )
        matched = library.add(old, [dict(title="Published title", doi="10.1234/abc")])
        self.assertEqual(matched, ["W1"])
        self.assertEqual(old["works"][0]["doi"], "10.1234/abc")
        self.configure()
        for row in (
            dict(doi="10.1234/a", url="https://doi.org/10.1234/b"),
            dict(openalex="W12", url="https://openalex.org/W13"),
            dict(doi="10.1234/../b"),
            dict(references=[42]),
        ):
            self.send("register", "lab", value=dict(row, title="Wrong"), ok=False)
        self.assertFalse(self.ask("library", "lab")["works"])
        self.send(
            "register",
            "lab",
            value=[
                dict(
                    title="A",
                    url="https://doi.org/10.1234/ABC",
                    references=["https://openalex.org/W123"],
                ),
                dict(title="B", url="https://openalex.org/W123"),
                dict(title="A", doi="10.1234/abc"),
                dict(title="B", doi="10.1234/b", openalex="W123"),
                dict(title="C", openalex="W124"),
            ],
        )
        db = self.ask("library", "lab")
        self.assertEqual(len(db["works"]), 3)
        self.assertEqual(db["works"][2]["url"], "https://openalex.org/W124")
        self.assertEqual(db["citations"], [{"from": "W1", "to": "W2"}])
        released = library.public_view(library.load(self.lab))
        released["works"][1]["url"] = "https://openalex.org/W124/"
        with self.assertRaisesRegex(ValueError, "conflict"):
            library.validate(released, public=True)
        # A conflicting URL imported by an older version must not block other works.
        (self.lab / "private/library.json").write_text(json.dumps(released))
        self.call("path", "lab", "A", "Same work?", "--why", "Check prior art")
        self.call("take", "lab", "A", "reader")
        use = ("--unit", "1", "use", "lab")
        notes = ("--locator", "Abstract", "--note", "Bibliography")
        self.call(*use, "W1", "A", "S1", *notes)
        error = self.call(*use, "W2", "A", "S2", *notes, ok=False)
        self.assertIn("W2 openalex conflicts", error)

    def test_metadata_and_inputs(self):
        self.configure(downloads=True, max_pdfs=2)
        self.send("register", "lab", value=self.rows)
        data = self.ask("library", "lab", "W1")
        self.assertEqual(data["record"]["openalex"], "W12345")
        self.assertEqual(data["links"], [{"from": "W2", "to": "W1"}])
        self.assertNotIn("references", data["neighbors"][0])
        for bad in [
            dict(url="https://e.org/?token=private"),
            dict(openalex=27),
            dict(doi="wrong"),
            dict(references="oops"),
        ]:
            self.send("register", "lab", value={"title": "Test", **bad}, ok=False)
        self.send(
            "register",
            "lab",
            value=[
                {"title": t, "url": "https://example.org/issue"} for t in ["One", "Two"]
            ],
            ok=False,
        )
        self.assertEqual(len(self.ask("library", "lab")["works"]), 2)
        page = self.ask("library", "lab", "--limit", "1", "--offset", "1")
        self.assertEqual(page["window"]["totals"]["works"], 2)
        self.assertEqual(page["works"][0]["id"], "W2")
        self.call("attach", "lab", "W1", self.data, "--via", "public", ok=False)
        for link in [
            "http://arxiv.org/pdf/test",
            "https://wrong.arxiv.org/pdf/file",
            "https://arxiv.org/pdf/one?token=secret",
            "https://127.0.0.1/a.pdf",
        ]:
            with self.assertRaises(ValueError):
                evidence.public_pdf(link)
        self.assertEqual(evidence.passages(["something"], "missing", 1), [])
        self.assertEqual(
            evidence.passages(["alpha", "alpha and beta"], "alpha beta", 1)[0]["page"],
            2,
        )

    def test_control_byte_in_a_diagram_does_not_shift_physical_pages(self):
        body = "Table 1\n\x00H\x00\f label\n\f\fResults here\n\f\f"
        self.assertEqual(
            evidence.split_pages(body),
            ["Table 1 \x00H\x00 label", "", "Results here", ""],
        )
        self.assertEqual(evidence.split_pages("p1\n\fp2\n"), ["p1", "p2"])

    def test_context_pages_follow_labels_and_expose_gaps_without_a_model(self):
        body = "Results for spacing. See Fig. 2 and Table 1."
        caption = "FIGURE 2: baseline."
        unrelated = "Figure 3: something else."
        table = "Table 1: measurements, settings, and uncertainty."
        rows = [body, unrelated, caption, table]
        plan = evidence.context_plan
        chosen, info = plan(rows, "spacing", len(body) + len(caption))
        self.assertEqual(chosen, [1, 3])
        self.assertEqual(info["related_pages_outside_selection"], [4])
        self.assertEqual(info["matched_pages"], 1)
        self.assertEqual(plan(rows, "unmentioned", 10000)[0], [])
        chosen, info = plan(rows, "spacing", 5)
        self.assertFalse(chosen)
        self.assertEqual(info["omitted_matches"], 1)
        for terms, budget in [("", 100), ("spacing", 0), ("spacing", -1)]:
            with self.assertRaises(ValueError):
                plan(rows, terms, budget)

    def test_map_reports_disconnected_claims_without_inventing_edges(self):
        data = dict(
            claims=[dict(id=f"K{i}") for i in range(1, 7)],
            links=[
                {"from": a, "to": b}
                for a, b in (("K2", "K1"), ("K3", "K2"), ("K1", "K3"), ("K4", "K6"))
            ],
        )
        self.assertEqual(
            library.claim_groups(data),
            dict(
                count=3,
                examples=["K1", "K4", "K5"],
                isolated_count=1,
                isolated_examples=["K5"],
            ),
        )
        self.assertEqual(len(data["links"]), 4)

    def test_context_distinguishes_numbered_results_and_preserves_a_direct_hit(self):
        body = "Spacing was different, p<0.05. See Theorem 2.1"
        other = "Theorem 2.5: methods for different sample with results and threshold assumptions."
        right = "Theorem 2.1: no threshold."
        chosen, info = evidence.context_plan(
            [body, other, right], "spacing", len(other)
        )
        self.assertEqual(chosen, [1, 3])
        self.assertEqual(info["related_pages_outside_selection"], [])
        ref = other.replace("2.5", "2.1")
        self.assertEqual(
            evidence.context_plan([body, ref], "spacing", len(ref))[0], [1]
        )
        first = "The result holds only when"
        second = "the arrivals are independent."
        chosen, info = evidence.context_plan([first, second], "result", len(first))
        self.assertEqual(chosen, [1])
        self.assertEqual(info["possible_continuations"], [2])
        self.assertEqual(info["continuation_chars"], len(second))

    @unittest.skipUnless(shutil.which("pdftotext"), "Poppler required")
    def test_map_reuse_export_and_reattach(self):
        self.configure(downloads=True, max_pdfs=2, mapping="focused", max_papers=1)
        self.send("register", "lab", value=self.rows)
        first = self.ask("weigh", "lab", "--turn", "--brief")
        self.assertEqual(first["literature"]["works"], 2)
        self.assertEqual(first["literature"]["pinned"], 0)
        self.assertIn("plan-map", " ".join(first["reminders"]))
        self.assertNotIn("pt search", " ".join(first["reminders"]))
        self.assertNotIn("pt fetch", " ".join(first["reminders"]))
        claims = []
        for i, path in enumerate(PAPERS, 1):
            wid = f"W{i}"
            self.call("attach", "lab", wid, path, "--via", "provided")
            first = self.ask("pages", "lab", wid, "1")["untrusted_pages"]["1"]
            quote = first.split("ABSTRACT ")[1][:68]
            claims.append(
                dict(
                    work=wid,
                    id=f"K{i}",
                    page=1,
                    locator="PDF p. 1, Methods",
                    text=f"Illustrative assertion {i}",
                    scope="This site only",
                    quote=quote,
                )
            )
        plan = self.ask(
            "plan-map", "lab", "--terms", "precipitation weekend", "--count", "1"
        )
        self.assertLess(plan["selected_chars"], plan["full_chars"])
        self.assertGreater(plan["papers"][0]["selected_already_returned_chars"], 0)
        before = self.ask("reading", "lab")
        self.call("pages", "lab", "W1", "1")
        after = self.ask("reading", "lab")
        self.assertEqual(before["unique_chars"], after["unique_chars"])
        self.assertGreater(after["repeated_chars"], 0)
        self.assertIn(
            "precipitation",
            self.ask("passages", "lab", "W1", "precipitation")["untrusted_passages"][0][
                "passage"
            ].lower(),
        )
        batch = dict(
            claims=claims,
            links=[
                {
                    "from": "K2",
                    "to": "K1",
                    "relation": "extends",
                    "note": "Duration follows amount.",
                }
            ],
        )
        self.send("map", "lab", value=batch, ok=False)
        self.call("focus", "lab", "W1")
        self.assertEqual(self.ask("onboard", "lab")["allowance"]["remaining_papers"], 0)
        self.call("focus", "lab", "W2", ok=False)
        self.configure(downloads=True, max_pdfs=2, mapping="focused", max_papers=2)
        self.call("focus", "lab", "W1", "W2")
        bad_batch = dict(
            claims=[dict(c, quote="PRIVATE fabricated excerpt") for c in claims],
            links=[],
        )
        err = self.send("map", "lab", value=bad_batch, ok=False)
        self.assertIn("K1 (W1 p. 1)", err)
        self.assertIn("K2 (W2 p. 1)", err)
        self.assertNotIn("PRIVATE", err)
        copied = dict(claims[1], scope=claims[1]["quote"].upper())
        err = self.send(
            "map", "lab", value=dict(batch, claims=[claims[0], copied]), ok=False
        )
        self.assertIn("K2 scope (W2 p. 1)", err)
        self.assertNotIn(copied["scope"], err)
        self.assertFalse(library.load(self.lab)["claims"])
        self.assertFalse(list((self.lab / "private").glob("passage-*.txt")))
        for bad in [
            dict(page=3),
            dict(locator="PDF p. 12, Methods"),
            dict(quote="This invented passage was never written"),
            dict(scope=""),
            dict(locator=1),
            dict(text=claims[0]["quote"]),
        ]:
            self.send(
                "map",
                "lab",
                value=dict(claims=[{**claims[0], **bad}], links=[]),
                ok=False,
            )
        # A legacy conflict must stop release but not work on another paper.
        original = library.load(self.lab)
        original["works"].append(
            dict(
                id="W3", title="Other", doi="10.1234/a", url="https://doi.org/10.1234/b"
            )
        )
        local = self.lab / "private/library.json"
        local.write_text(json.dumps(original))
        self.send("map", "lab", value=dict(claims=claims[:1], links=[]))
        with self.assertRaisesRegex(ValueError, "W3 doi conflicts"):
            library.public_view(library.load(self.lab))
        original = library.load(self.lab)
        original["works"].pop()
        local.write_text(json.dumps(original))
        for _ in range(2):
            saved = json.loads(self.send("map", "lab", value=batch))
            self.assertEqual(saved["claim_groups"]["count"], 1)
        args = (
            "plan-map",
            "lab",
            "W1",
            "--terms",
            "ABSTRACT",
            "--context-chars",
            "4000",
        )
        before = self.ask("reading", "lab")
        plan = self.ask(*args)
        self.assertLessEqual(plan["selected_chars"], 4000)
        self.assertNotIn(claims[0]["quote"], json.dumps(plan))
        self.assertIn(1, plan["papers"][0]["already_returned_in_full"])
        self.assertEqual(plan["papers"][0]["claims_on_selected_pages"], ["K1"])
        self.assertEqual(before, self.ask("reading", "lab"))
        self.call(*args, "--count", "1", ok=False)
        anchor = self.ask("check-anchor", "lab", "K1")
        self.assertTrue(anchor["verified"])
        self.assertEqual(anchor["locator"], "PDF p. 1 · Methods")
        self.call("reviewed", "lab", "W1", "SECRET_SAMPLING_NOTE")
        self.assertEqual(self.ask("library", "lab", "K1")["neighbors"][0]["id"], "K2")
        for bad in [
            dict(to="K999"),
            dict(relation="proves"),
            dict(relation="supports", note=claims[0]["quote"]),
        ]:
            self.send(
                "map",
                "lab",
                value=dict(claims=[], links=[{**batch["links"][0], **bad}]),
                ok=False,
            )
        for n, key in enumerate(("A", "B"), 1):
            self.call("path", "lab", key, key + "?", "--why", "Focus on assumptions")
            self.call("take", "lab", key, "solo")
            unit = ["--unit", str(n)]
            bind = [
                *unit,
                "use",
                "lab",
                "W1",
                key,
                "S1",
                "--locator",
                "Abstract",
                "--claim",
                "K1",
                "--note",
            ]
            self.call(*bind, claims[0]["quote"], ok=False)
            self.call(*bind, "Amount compared with duration")
            self.call(*bind, "Amount compared with duration")
            self.call(*unit, "pin", "lab/paths/" + key, "S1", PAPERS[0], ok=False)
            self.call(
                *unit,
                "submit",
                "lab",
                key,
                "--coverage",
                "Abstract",
                "--remaining",
                "Rest",
                "--novelty",
                "Already reported",
                "--next",
                "Check raw data",
                "--evidence",
                "S1",
            )
            returned = self.ask("weigh", "lab", "--turn", "--brief", "--evidence")
            check = returned["returns"][0]["literature_checks"]
            self.assertEqual(check["same_revision"], {"S1": "W1"})
            self.assertEqual(check["links"], batch["links"])
            self.assertNotIn(claims[0]["quote"], json.dumps(check))
            self.assertNotIn("SECRET_SAMPLING_NOTE", json.dumps(returned))
            self.assertNotIn(
                "literature_checks", self.ask("weigh", "lab")["returns"][0]
            )
            self.call(
                *unit,
                "decide",
                "lab",
                key,
                "known",
                "--by",
                "solo",
                "--review",
                "Descriptive only",
                "--next",
                "Check generalization",
            )
        self.assertEqual(
            self.ask("library", "lab", "W1")["record"]["paths"], ["A", "B"]
        )
        self.assertEqual(len(list(self.lab.rglob("*.pdf"))), 2)
        self.call("pause", "lab", "Try other stations")
        self.call("export", "lab", "small", "--no-pdf")
        self.assertFalse((self.base / "small/library.json").exists())
        self.assertIn("No shared library", self.call("library", "small", ok=False))
        self.call("export", "lab", "public", "--no-pdf", "--include-library")
        self.assertIn(
            "normalized excerpt digests", (self.base / "public/README.md").read_text()
        )
        self.call("bundle", "public", "out.zip")
        with ZipFile(self.base / "out.zip") as archive:
            for name in archive.namelist():
                self.assertNotIn("private", name)
                self.assertNotIn(b"SECRET_SAMPLING_NOTE", archive.read(name))
                for c in claims:
                    self.assertNotIn(c["quote"].encode(), archive.read(name))
            archive.extractall(self.base / "received")
        self.call("verify", "received")
        mapped = self.ask("library", "received", "K1")
        self.assertEqual(mapped["evidence"][0]["paths"], ["A", "B"])
        self.assertFalse(mapped["evidence"][0]["available"])
        hits = self.ask("library", "received", "--query", mapped["record"]["text"])
        self.assertIn(mapped["record"], hits["claims"])
        self.call("check-anchor", "received", "K1", ok=False)
        self.assertFalse((self.base / "received/private").exists())
        self.call("fork", "received", "child", "New stations", "--limit", "1")
        self.assertEqual(self.ask("resume", "child")["onboarding"], "required")
        self.assertEqual(self.ask("reading", "child")["returned_chars"], 0)
        self.assertFalse(self.ask("check-anchor", "child", "K1")["verified"])
        self.configure("child", downloads=True, max_pdfs=1)
        self.configure(
            "child", downloads=True, max_pdfs=1, mapping="focused", max_papers=1
        )
        self.call("path", "child", "D", "New site?", "--why", "Replication")
        self.call("take", "child", "D", "reader")
        args = (
            "--unit",
            "3",
            "use",
            "child",
            "W1",
            "D",
            "S0",
            "--locator",
            "Abstract",
            "--note",
            "Bibliography only",
        )
        self.call(*args, "--claim", "K1", ok=False)
        meta = self.ask(*args)
        self.assertIn("url", meta)
        self.assertNotIn("sha256", meta)
        self.assertFalse(self.ask("check-anchor", "child", "W1")["verified"])
        self.send(
            "map",
            "child",
            value=dict(
                claims=[], links=[{**batch["links"][0], "relation": "qualifies"}]
            ),
            ok=False,
        )
        self.call("attach", "child", "W1", PAPERS[1], "--via", "provided", ok=False)
        self.call("attach", "child", "W1", PAPERS[0], "--via", "provided")
        self.assertTrue(self.ask("check-anchor", "child", "K1")["verified"])
        report = self.ask("check-anchor", "child", "W1")
        self.assertTrue(report["verified"])
        self.assertEqual(report["anchors"], [self.ask("check-anchor", "child", "K1")])
        self.assertNotIn(claims[0]["quote"], json.dumps(report))
        local = self.base / "child/private/library.json"
        original = local.read_bytes()
        legacy = json.loads(original)
        for field in ("offset", "length"):
            del legacy["claims"][0][field]
        local.write_text(json.dumps(legacy))
        old = self.ask("check-anchor", "child", "K1")
        self.assertFalse(old["verified"])
        self.assertIn("range", old["reason"])
        forged = json.loads(original)
        forged["claims"][0].update(offset=999999, span_sha256=library.fingerprint(""))
        local.write_text(json.dumps(forged))
        self.call("check-anchor", "child", "K1", ok=False)
        self.assertIn("K1", self.call("check-anchor", "child", "W1", ok=False))
        local.write_bytes(original)
        self.call(
            "--unit",
            "3",
            "use",
            "child",
            "W1",
            "D",
            "S1",
            "--claim",
            "K1",
            "--locator",
            "Abstract",
            "--note",
            claims[0]["quote"],
            ok=False,
        )
        local.write_text(json.dumps(legacy))
        self.call("focus", "child", "W1")
        self.send("map", "child", value=dict(claims=[claims[0]], links=[]))
        self.assertTrue(self.ask("check-anchor", "child", "K1")["verified"])
        target = self.base / "received"
        path = target / "library.json"
        obj = json.loads(path.read_text())
        obj["claims"][0]["source_sha256"] = "0" * 64
        path.write_text(json.dumps(obj))
        self.call("library", "received", "K1", ok=False)
        sums = target / "SHA256SUMS"
        sums.write_text(
            release.sums(
                target,
                sorted(f for f in target.rglob("*") if f.is_file() and f != sums),
            )
        )
        self.call("verify", "received", ok=False)
        self.call("library", "received", "K1", ok=False)
        (self.lab / "private/passage-K1.txt").write_text("wrong")
        self.call("check-anchor", "lab", "K1", ok=False)
        self.call("export", "lab", "bad", "--no-pdf", "--include-library", ok=False)
        self.assertFalse((self.base / "bad").exists())
