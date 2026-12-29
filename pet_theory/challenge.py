"""A review handoff pins one submission and never opens a worker or runs a test."""

from pathlib import Path
import shutil
import tempfile

from . import evidence, model, release
from .model import check, dump, fields, text

OUTCOMES = ("survives", "narrower", "fails", "known", "unresolved")


def replication(root, row, study, args):
    """Prepare data for a new calculation without copying the lead's notebook."""
    from .programme import record_hash

    check(row["status"] == "review", "Select a submission awaiting review")
    latest = row["rounds"][-1]
    check(
        latest["unit"] == args.unit and latest["after"] == record_hash(study),
        "Select the current submission with --unit N",
    )
    test = next((t for t in study["tests"] if t["id"] == args.test), None)
    check(
        test
        and args.test in latest["evidence"]
        and args.test not in latest["inputs"]
        and test["status"] in ("supported", "observed", "contradicted", "inconclusive")
        and text(test.get("result")),
        "Select a new completed test cited in this submission",
    )
    check(
        text(args.question), "Give a neutral question with assumptions and tolerances"
    )
    outputs = {t["receipt"]["output"] for t in study["tests"] if "receipt" in t}
    outputs.update(
        link["from"]
        for link in study["links"]
        if link["relation"] == "replay:generated-by"
    )
    chosen = set(args.inputs)
    check(
        len(chosen) == len(args.inputs) and chosen <= set(test["evidence"]) - outputs,
        "Select distinct test inputs only. Recorded outputs cannot be shared here.",
    )
    sources = [
        {k: s[k] for k in ("id", "title", "locator", "sha256") if k in s}
        for s in study["sources"]
        if s["id"] in chosen
    ]
    packet = dict(
        path=row["id"],
        unit=args.unit,
        test=args.test,
        digest=latest["after"],
        question=args.question,
        sources=sources,
        files=[],
    )
    out = release._destination(root, args.out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "replication"
        stage.mkdir()
        for item in study["artifacts"]:
            if item["id"] not in chosen:
                continue
            src = model.artifact_path(root / "paths" / row["id"], item["path"])
            dest = stage / f"input-{len(packet['files']) + 1}{src.suffix}"
            shutil.copyfile(src, dest)
            check(model.digest(dest) == item["sha256"], "Replication input changed")
            packet["files"].append(
                dict(id=item["id"], file=dest.name, sha256=item["sha256"])
            )
        evidence.protect_excerpts(root, packet)
        (stage / "task.json").write_text(dump(packet), encoding="utf-8")
        stage.rename(out)
    return dict(
        folder=str(out),
        next="Inspect the task and inputs for disclosures or clues. Give only the approved folder and access limits to a fresh investigator. Compare their independent result before sharing the reference.",
    )


def packet(root, row, study, unit, out):
    from .programme import record_hash

    check(
        row["status"] == "review" and row["rounds"][-1]["unit"] == unit,
        "Select a submitted path with its current --unit N",
    )
    r = row["rounds"][-1]
    submission = dict(
        path=row["id"],
        unit=unit,
        digest=r["after"],
        question=row["question"],
        design=r.get("design"),
        evidence=r["evidence"],
        coverage=r["coverage"],
        remaining=r["remaining"],
        novelty=r["novelty"],
    )
    form = dict(
        path=row["id"],
        unit=unit,
        digest=r["after"],
        reviewer="",
        objection="",
        method="",
        finding="",
        prior_work="",
        outcome="",
        evidence=[],
    )
    evidence.protect_excerpts(root, [submission, study])
    out = release._destination(root, out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "review"
        stage.mkdir()
        for filename, data in (
            ("submission.json", submission),
            ("research.json", study),
            ("review.json", form),
        ):
            (stage / filename).write_text(dump(data), encoding="utf-8")
        release.copy_files(root / "paths" / row["id"], stage, study)
        copied = model.validate(model.read(stage / "research.json"), stage)
        check(record_hash(copied) == r["after"], "Changed submission")
        stage.rename(out)
    return dict(
        folder=str(out),
        outcomes=OUTCOMES,
        next="Review files for disclosure. Give a separate reviewer the approved constraints from the original interest, the intended consequence from the path opening, this folder and the challenge guide. Inspect their return before deciding.",
    )


def examined(study, r, *, source=None, test=None):
    """Return challenged claims, optionally restricted to one prior source and test."""
    note = r.get("challenge")
    if not note or note["outcome"] != "survives":
        return set()
    ids = set(note["evidence"])
    sources = {
        s["id"]
        for s in study["sources"]
        if s["id"] in ids and (source is None or s["id"] == source)
    }
    if not sources:
        return set()
    tests = {
        t["id"]
        for t in study["tests"]
        if t["id"] in ids
        and (test is None or t["id"] == test)
        and t["id"] not in r["inputs"]
        and t["status"] in ("supported", "observed", "contradicted")
        and text(t.get("result"))
    }
    return {
        c["id"]
        for c in study["claims"]
        if c["id"] in ids
        and tests.intersection(c["evidence"])
        and (
            c["status"] in ("supported", "observed", "contradicted")
            or (c["status"] == "provisional" and sources.intersection(c["evidence"]))
        )
    }


def check_submission(note, path, r, label):
    check(
        type(note.get("unit")) is int
        and note["unit"] == r["unit"]
        and note["path"] == path
        and note["digest"] == r["after"],
        f"{label} is for a different path, unit or submission",
    )


def validate(note, path, r, study, rounds, verdict):
    fields(
        note,
        "path digest reviewer objection method finding prior_work outcome",
        "evidence",
        "unit",
    )
    check_submission(note, path, r, "Challenge")
    check(note["outcome"] in OUTCOMES, "Choose one of " + ", ".join(OUTCOMES))
    check(
        note["reviewer"].strip().casefold()
        not in {prev["worker"].strip().casefold() for prev in rounds},
        "Ask a separate reviewer or record a self-review with --by and --review",
    )
    check(all(map(text, note["evidence"])), "Expected evidence IDs")
    ids = set(note["evidence"])
    check(
        ids and len(ids) == len(note["evidence"]) and ids <= set(r["evidence"]),
        "Reference distinct evidence IDs from the submission",
    )
    if verdict == "candidate":
        check(
            note["outcome"] == "survives",
            "Resolve the objection and resubmit before promoting this result",
        )
        check(
            examined(study, dict(r, challenge=note)),
            "Challenge the prior source, claim and linked new test together",
        )
    if verdict == "known":
        check(
            note["outcome"] == "known",
            "Record the prior result that settles the question",
        )
