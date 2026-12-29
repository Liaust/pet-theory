"""One coordinator, independent path notebooks, and a bounded ledger of work."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re
import tempfile
import uuid

from . import model, library, onboarding, shelf, directions, challenge, novelty
from .model import check, digest, dump, fields, read, text
from .workspace import atomic, find, save as save_study, start

VERSION = "programme-1"
DECISIONS = (
    "continue",
    "refuted",
    "exhausted",
    "known",
    "blocked",
    "paused",
    "candidate",
)
READY = ("queued", "continue")
BUSY = ("assigned", "review")
PENDING = ("planned", "running", "ran")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
SHA = re.compile(r"[0-9a-f]{64}")
PATH_ACTIONS = {"take", "submit", "decide", "interrupt", "reopen", "rank"}
ACTIONS = PATH_ACTIONS | {"path", "pause", "stop", "finish", "restart", "refresh"}


def event(obj, action, detail):
    check(text(detail), "Provide an explicit next action or reason")
    obj["history"].append(
        dict(
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            event=action,
            detail=detail,
        )
    )


def check_history(rows):
    check(rows, "Missing programme history")
    for item in rows:
        fields(item, "time event detail")


def number(value):
    return type(value) is int and value > 0


def record_hash(study):
    return hashlib.sha256(dump(study).encode()).hexdigest()


def ids(study):
    return {r["id"] for group in model.GROUPS for r in study[group]}


def path_ids(p):
    check(isinstance(p.get("paths"), list), "Missing programme paths")
    seen = set()
    for row in p["paths"]:
        key = row["id"]
        check(
            isinstance(key, str) and ID.fullmatch(key) and key.lower() not in seen,
            "Use a unique path ID, beginning with a letter, up to 48 characters",
        )
        seen.add(key.lower())
        yield key


def discoveries(p):
    """Return only current, examined claims from this programme, never a parent's."""
    return {
        f"{row['id']}:{key}": r["novelty_check"]
        for row in p["paths"]
        if row["status"] == "candidate"
        for r in row["rounds"][-1:]
        if r.get("discovery") == p["id"]
        for key in novelty.claims(r.get("novelty_check"))
    }


def validate(p, studies):
    fields(
        p,
        "id version interest status next",
        "paths history",
        "used limit parent guided discovery",
    )
    check(type(p.get("discovery", False)) is bool, "Invalid discovery flag")
    check(type(p.get("guided", False)) is bool, "Invalid onboarding mode")
    check(
        p["version"] == VERSION and re.fullmatch("[a-f0-9]{32}", p["id"]),
        "Bad programme identity",
    )
    check(
        p["status"] in ("active", "paused", "stopped", "complete"),
        "Bad programme state",
    )
    check(
        number(p.get("limit"))
        and type(p.get("used")) is int
        and 0 <= p["used"] <= p["limit"],
        "Invalid work budget",
    )
    if "parent" in p:
        fields(p["parent"], "id interest sha256")
        check(SHA.fullmatch(p["parent"]["sha256"]), "Bad parent digest")
    check_history(p["history"])
    check(set(path_ids(p)) == set(studies), "Path inventory mismatch")
    prior = {}
    units = []
    for row in p["paths"]:
        fields(
            row,
            "id question why status next digest",
            "history evidence rounds",
            "priority origin origin_digest worker coverage remaining novelty review design",
        )
        if "design" in row:
            directions.validate(row["design"])
        for key in (
            "worker",
            "coverage",
            "remaining",
            "novelty",
            "review",
            "origin",
            "origin_digest",
        ):
            check(row[key] == "" or text(row[key]), f"Bad path {key}")
        check(number(row["priority"]), "Priority must be a positive integer")
        check_history(row["history"])
        key = row["id"]
        state = row["status"]
        check(state in (*READY, *BUSY, *DECISIONS), "Bad path state")
        check(p["status"] == "active" or state not in BUSY, "Unsettled programme")
        study = studies[key]
        check(study["question"] == row["question"], "Wrong study for " + key)
        if row["origin"]:
            check(
                row["origin"] in prior and row["origin_digest"] in prior[row["origin"]],
                "Unpinned origin",
            )
        else:
            check(not row["origin_digest"], "Missing origin")
        check(SHA.fullmatch(row["digest"]), "Bad path digest")
        if state != "assigned":
            check(
                row["digest"] == record_hash(study),
                "Study changed outside its assignment: " + key,
            )
            check(
                not any(t["status"] in PENDING for t in study["tests"]),
                "Resolve pending tests first",
            )
        all_ids = ids(study)
        check(set(row["evidence"]) <= all_ids, "Missing evidence")
        snapshots = {row["digest"]}
        for ix, r in enumerate(row["rounds"]):
            fields(
                r,
                "worker start before state",
                "inputs",
                "unit after evidence coverage remaining next novelty by review proposal design learned_from challenge discovery novelty_check",
            )
            if "discovery" in r:
                check(
                    isinstance(r["discovery"], str)
                    and re.fullmatch("[a-f0-9]{32}", r["discovery"])
                    and "design" in r,
                    "Missing discovery design or programme",
                )
                if r["state"] == "candidate":
                    check("novelty_check" in r, "Missing independent novelty check")
            if "novelty_check" in r:
                check(
                    r["state"] == "candidate" and "discovery" in r,
                    "Unexpected novelty assessment",
                )
                novelty.validate(
                    r["novelty_check"], key, r, study, row["rounds"][: ix + 1]
                )
            if "challenge" in r:
                check(r["state"] in DECISIONS, "Unsettled challenge")
                note = r["challenge"]
                challenge.validate(
                    note, key, r, study, row["rounds"][: ix + 1], r["state"]
                )
                check(
                    note["reviewer"] == r["by"] and note["finding"] == r["review"],
                    "Review disagrees with challenge",
                )
            if "design" in r:
                directions.validate(r["design"])
            if ix == 0 and "design" in row:
                check("design" in r, "Missing first test design")
            check(
                number(r["unit"]) and SHA.fullmatch(r["before"]), "Invalid assignment"
            )
            if "proposal" in r:
                check(text(r["proposal"]), "Bad proposed next step")
            units.append(r["unit"])
            check(set(r["inputs"]) <= all_ids, "Lost prior inputs")
            if ix:
                check(
                    row["rounds"][ix - 1]["after"] == r["before"],
                    "Missing previous snapshot",
                )
            final = ix == len(row["rounds"]) - 1
            if r["state"] in BUSY:
                check(final and r["state"] == state, "Orphaned assignment")
            if r["state"] != "assigned":
                check(
                    SHA.fullmatch(r["after"]) and set(r["evidence"]) <= all_ids,
                    "Invalid return",
                )
                snapshots.add(r["after"])
                if final:
                    check(row["digest"] == r["after"], "Unpinned return")
                for name in ("coverage", "remaining", "next", "novelty"):
                    check(text(r[name]), "Incomplete return")
                if r["state"] != "review":
                    check(
                        r["state"] in DECISIONS and text(r["by"]) and text(r["review"]),
                        "Missing decision",
                    )
                    gate(study, r, r["state"], r["by"], row["rounds"][: ix + 1])
            else:
                check(r["before"] == row["digest"], "Unpinned assignment")
        if row["rounds"]:
            last = row["rounds"][-1]
            check(
                state == last["state"]
                or (state == "continue" and last["state"] in DECISIONS),
                "Path and ledger disagree",
            )
            if last["state"] != "assigned":
                if "challenge" in last:
                    check(row["review"] == last["review"], "Stale challenge summary")
                check(
                    all(
                        row[k] == last[k]
                        for k in ("coverage", "remaining", "novelty", "evidence")
                    ),
                    "Stale path summary",
                )
        else:
            check(state == "queued", "Path has no work history")
        prior[key] = snapshots
    check(
        sorted(units) == list(range(1, len(units) + 1)) and len(units) == p["used"],
        "Unaccounted work units",
    )
    reviewed = {
        r["unit"]: row["id"]
        for row in p["paths"]
        for r in row["rounds"]
        if r["state"] in DECISIONS
    }
    for row in p["paths"]:
        for r in row["rounds"]:
            if "learned_from" in r:
                source = r["learned_from"]
                check(
                    number(source)
                    and source < r["unit"]
                    and source in reviewed
                    and reviewed[source] != row["id"],
                    "Expected an earlier reviewed unit from another path",
                )
    if p["status"] == "complete":
        if p.get("discovery"):
            check(
                discoveries(p),
                "A discovery needs a current, independently challenged contribution",
            )
        check(
            any(r["status"] == "candidate" for r in p["paths"]), "No reviewed candidate"
        )
    return p


def load(root, p=None):
    if p is None:
        manifest = root / "programme.json"
        check(
            root.is_dir()
            and not root.is_symlink()
            and manifest.is_file()
            and not manifest.is_symlink(),
            "Invalid programme manifest",
        )
        p = read(manifest)
    check(isinstance(p, dict), "Expected a programme object")
    studies = {}
    for key in path_ids(p):
        folder = root / "paths" / key
        manifest = folder / "research.json"
        check(
            not (root / "paths").is_symlink()
            and not folder.is_symlink()
            and manifest.is_file()
            and not manifest.is_symlink(),
            "Unexpected path link",
        )
        studies[key] = model.validate(read(manifest), folder)
    return validate(p, studies), studies


def render_status(root, p, studies):
    from .frontier import render

    has_library = (root / "private/library.json").is_file()
    if has_library:
        library.render(root, p, studies, library.load(root))
    atomic(root / "status.html", render(p, studies, has_library=has_library))


def save(root, p):
    from .frontier import render

    if p.get("guided") and p["status"] == "active" and not onboarding.load(root):
        p["next"] = (
            "Review prior findings and record permissions with onboard before dispatch."
        )
    _, studies = load(root, p)
    has_library = (root / "private/library.json").is_file()
    html = render(p, studies, has_library=has_library)
    if has_library:
        library.render(root, p, studies, library.load(root))
    current = root / "programme.json"
    if current.exists():
        target = root / "private/versions" / (digest(current) + ".json")
        if not target.exists():
            atomic(target, current.read_text(encoding="utf-8"))
    atomic(current, dump(p))
    atomic(root / "status.html", html)


def new(root, interest, limit, *, guided=True):
    check(
        text(interest) and number(limit),
        "State an interest and authorize at least one work unit",
    )
    check(
        not root.is_symlink()
        and (not root.exists() or (root.is_dir() and not any(root.iterdir()))),
        "Choose an empty programme directory",
    )
    root.mkdir(exist_ok=True, parents=True)
    (root / "private").mkdir(mode=0o700)
    (root / "private/versions").mkdir()
    (root / "paths").mkdir()
    p = dict(
        id=uuid.uuid4().hex,
        version=VERSION,
        interest=interest,
        limit=limit,
        used=0,
        status="active",
        next="Survey prior work and propose distinct, testable directions.",
        paths=[],
        history=[],
    )
    if guided:
        p["guided"] = True
        p["next"] = "Use onboard to review access, limits and research roles."
    event(p, "Opened", interest)
    save(root, p)
    return p


def revive(p, question, limit, parent_sha256):
    check(number(limit) and text(question), "State the interest and additional units")
    p = deepcopy(p)
    p.pop("discovery", None)
    p.update(
        parent=dict(id=p["id"], interest=p["interest"], sha256=parent_sha256),
        guided=True,
        id=uuid.uuid4().hex,
        interest=question,
        status="active",
        limit=p["used"] + limit,
        next="Check inherited results, then reopen or add a path with a specific test.",
    )
    event(p, "Fork", f"{question} · {limit} additional units")
    return p


def path(root, p, id, question, why, priority=5, origin=""):
    check(
        ID.fullmatch(id) and id.lower() not in {k.lower() for k in path_ids(p)},
        "Choose a unique, simple path ID",
    )
    check(
        number(priority) and text(why) and text(question),
        "Provide a question, rationale and positive priority",
    )
    check(p["status"] == "active", "Programme is not active")
    parent = find(p["paths"], origin) if origin else None
    if parent:
        check(
            parent["rounds"] and parent["status"] not in BUSY,
            "Wait for a reviewed parent result",
        )
    dest = root / "paths" / id
    check(
        not dest.exists() and not dest.is_symlink(),
        "Unregistered folder exists. Inspect it first.",
    )
    with tempfile.TemporaryDirectory(dir=root / "private") as tmp:
        from pathlib import Path

        stage = Path(tmp) / "notebook"
        study = start(stage, question)
        save_study(stage, study, "Opened", question)
        stage.rename(dest)
    row = dict(
        id=id,
        question=question,
        why=why,
        priority=priority,
        origin=origin,
        origin_digest=parent["digest"] if parent else "",
        status="queued",
        worker="",
        coverage="",
        remaining="",
        next=question,
        novelty="",
        review="",
        evidence=[],
        history=[],
        rounds=[],
        digest=record_hash(study),
    )
    p["paths"].append(row)
    event(row, "Proposed", why)
    event(p, "Path " + id, question)
    return row


def gate(study, r, verdict, by, rounds):
    evidence = set(r["evidence"])
    tests = [
        t
        for t in study["tests"]
        if t["id"] in evidence
        and t["id"] not in r["inputs"]
        and t["status"] not in (*PENDING, "interrupted", "failed")
        and text(t.get("result"))
    ]
    sources = [s for s in study["sources"] if s["id"] in evidence]
    if verdict == "known":
        check(sources, "Cite the prior source and its locator")
    if verdict in ("refuted", "exhausted", "candidate"):
        check(
            tests,
            "Cite a fresh completed test. Failed or missing attempts cannot settle a scientific path",
        )
    if verdict == "refuted":
        check(
            any(t["status"] == "contradicted" for t in tests),
            "Cite a contradicted hypothesis",
        )
    if "design" in r and verdict == "exhausted":
        check(
            any(t["status"] != "inconclusive" for t in tests),
            "An inconclusive result alone cannot establish exhaustion. Narrow the scope or pause.",
        )
    if verdict == "candidate":
        check(
            by.strip().casefold()
            not in {u["worker"].strip().casefold() for u in rounds},
            "A candidate needs a separate reviewer",
        )
        check(
            challenge.examined(study, r)
            if "challenge" in r
            else sources
            and any(
                c["id"] in evidence
                and c["status"] in ("supported", "observed", "contradicted")
                and set(c["evidence"]).intersection(
                    t["id"] for t in tests if t["status"] != "inconclusive"
                )
                for c in study["claims"]
            ),
            "Cite the prior literature, a decisive test and a linked claim",
        )
        check(
            r["novelty"].strip().lower()
            not in {"unknown", "unassessed", "none", "unsearched", "n/a"},
            "Assess the closest prior work first",
        )
    if verdict not in ("blocked", "paused"):
        check(evidence - set(r["inputs"]), "Cite fresh evidence for this unit")


def submit(row, study, evidence, coverage, remaining, novelty, next):
    check(row["status"] == "assigned", "Return an assigned path only")
    check(
        all(text(e) for e in (coverage, remaining, novelty, next)), "Incomplete return"
    )
    check(
        len(set(evidence)) == len(evidence) and set(evidence) <= ids(study),
        "Cite distinct local evidence IDs",
    )
    check(
        not any(t["status"] in PENDING for t in study["tests"]),
        "Resolve every pending attempt",
    )
    check(
        all(text(t.get("result")) for t in study["tests"]),
        "Use restore-result for a legacy imported test without a result",
    )
    check(
        "paper" not in study
        or (study["sources"] and study["tests"] and study["claims"]),
        "A path paper needs sources, tests and claims. Use shelve to keep the draft private.",
    )
    h = record_hash(study)
    vals = dict(
        coverage=coverage,
        remaining=remaining,
        novelty=novelty,
        next=next,
        evidence=evidence,
    )
    row["rounds"][-1].update(state="review", after=h, proposal=next, **vals)
    row.update(status="review", digest=h, **vals)
    event(row, "Returned", coverage + " · Proposed next test: " + next)


def decide(row, study, verdict, by, review, next):
    check(
        row["status"] == "review" and verdict in DECISIONS,
        "Expected a submitted unit for review",
    )
    check(
        text(by) and text(review) and text(next),
        "Provide reviewer, critique and next step",
    )
    r = row["rounds"][-1]
    gate(study, r, verdict, by, row["rounds"])
    r.setdefault("proposal", r["next"])
    r.update(state=verdict, by=by, review=review, next=next)
    row.update(status=verdict, review=review, next=next)
    event(row, verdict, by + " · " + review + " · " + next)


def take(p, row, study, worker, design=None):
    check(
        row["status"] in READY,
        "Path unavailable. Reconcile assigned work, review a return or explicitly reopen a path.",
    )
    check(
        text(worker) and p["used"] < p["limit"], "Missing worker or work limit reached"
    )
    design = design or directions.proposed(row)
    if design is not None:
        directions.validate(design)
    p["used"] += 1
    row.update(status="assigned", worker=worker)
    event(row, "Assigned", f"Unit {p['used']} · {worker} · {row['next']}")
    row["rounds"].append(
        dict(
            unit=p["used"],
            worker=worker,
            start=row["history"][-1]["time"],
            before=row["digest"],
            inputs=sorted(ids(study)),
            state="assigned",
            **({"design": dict(design)} if design else {}),
        )
    )


def authorize(folder, unit, action, file=None):
    if (
        folder.parent.name != "paths"
        or not (folder.parent.parent / "programme.json").exists()
    ):
        check(unit is None, "Unit outside a programme")
        return
    check(not (folder.parent.parent / "SHA256SUMS").exists(), "Fork the release first")
    from .driver import guard

    p = read(folder.parent.parent / "programme.json")
    guard(folder.parent.parent, p, action)
    if action == "export":
        from . import evidence

        evidence.protect_excerpts(folder.parent.parent, read(folder / "research.json"))
        return
    profile = onboarding.load(folder.parent.parent)
    if action == "run" and (profile or p.get("guided")):
        check(
            profile and profile["code"],
            "Action disabled by onboarding choices",
        )
    if action == "pin" and (profile or p.get("guided")):
        with file.open("rb") as source:
            check(
                file.suffix.lower() != ".pdf" and b"%PDF-" not in source.read(1024),
                "Use the shared attach and use commands for PDFs.",
            )
    row = find(p["paths"], folder.name)
    check(
        p["status"] == "active"
        and row["status"] == "assigned"
        and row["rounds"][-1]["unit"] == unit,
        "Only the assigned worker may write. Supply --unit N before the command.",
    )


def summary(p, studies):
    rows = sorted(p["paths"], key=lambda r: (r["priority"], r["id"]))
    remaining = p["limit"] - p["used"]
    open_units = [a["id"] for a in rows if a["status"] == "assigned"]
    review = [a["id"] for a in rows if a["status"] == "review"]
    ready = [a["id"] for a in rows if a["status"] in READY]
    fresh_fork = "parent" in p and p["history"][-1]["event"] == "Fork"
    if p["status"] != "active":
        todo = p["status"] + " · " + p["next"]
    elif review:
        todo = "Review " + ", ".join(review) + " before allocating more work."
    elif open_units:
        todo = (
            "Reconcile assigned work ("
            + ", ".join(open_units)
            + ") against actual workers. Never redispatch automatically."
        )
    elif not remaining:
        todo = "Work limit reached. Stop and report, or obtain authorization to extend."
    elif fresh_fork:
        todo = (
            "Compare the new question with the inherited findings and closing note. "
            "Choose, reopen or branch a path before spending another unit."
        )
    elif not rows:
        todo = "Survey prior work and propose competing explanations. Use weigh before choosing a first test."
    elif ready:
        todo = (
            "Use weigh to compare "
            + ", ".join(ready[:3])
            + " against prior results before selecting the next test."
        )
    else:
        todo = "Look for a stronger direction, reopen a path on new evidence, or give a reason to stop."
    result = dict(
        interest=p["interest"],
        status=p["status"],
        next=todo,
        used=p["used"],
        limit=p["limit"],
        ready=ready if remaining and p["status"] == "active" else [],
        review=review,
        assigned=open_units,
        paths=[
            dict(
                id=r["id"],
                status=r["status"],
                question=r["question"],
                next=r["next"],
                unit=r["rounds"][-1]["unit"] if r["rounds"] else None,
                worker=r["worker"],
                priority=r["priority"],
                origin=r["origin"],
                pending=[
                    t["id"] for t in studies[r["id"]]["tests"] if t["status"] in PENDING
                ],
                revisit_origin=bool(r["origin"])
                and directions.origin_changed(
                    find(rows, r["origin"]), r["origin_digest"]
                ),
            )
            for r in rows
        ],
    )
    if fresh_fork and len(p["history"]) > 1:
        prior = p["history"][-2]
        if prior["event"] in ("pause", "stop", "finish"):
            result["parent_closing_note"] = prior["detail"]
    return result


def recovery(root, p, row, study):
    """Reconstruct an open unit from its notebook without issuing a new brief."""
    from .driver import live

    assignment = row["rounds"][-1]
    folder = root / "paths" / row["id"]
    fresh = ids(study) - set(assignment["inputs"])
    pending = [
        dict(id=t["id"], status=status)
        for status in ("running", "ran", "planned")
        for t in study["tests"]
        if t["status"] == status
    ]
    return dict(
        id=row["id"],
        unit=assignment["unit"],
        worker=assignment["worker"],
        started=assignment["start"],
        study_locked=live(folder / "private", "lock"),
        question=row["question"],
        design=assignment.get("design"),
        related_review=directions.related_review(p, assignment),
        previous_review=row["review"],
        next=row["next"],
        last_notebook_checkpoint=next(
            (h for h in reversed(study["history"]) if h["event"] == "Next"), None
        ),
        fresh_ids=sorted(fresh)[:10],
        fresh_count=len(fresh),
        pending=pending[:10],
        pending_count=len(pending),
    )


def register(cmd):
    start = cmd("discover", "start an open research programme", "interest")
    start.add_argument(
        "--guided",
        action="store_true",
        default=True,
        help="require a reviewed profile before assigning research (default)",
    )
    start.add_argument("--limit", type=int, required=True)
    create = cmd("path", "propose a new direction", "id", "question")
    create.add_argument("--why", required=True)
    create.add_argument("--priority", type=int, default=5)
    create.add_argument("--origin", default="")
    directions.arguments(create)
    assign = cmd("take", "reserve one unit and emit a path brief", "id", "worker")
    directions.arguments(assign)
    assign.add_argument(
        "--learn-from", help="include the latest reviewed unit from this other path"
    )
    compare = cmd(
        "weigh",
        "compare directions, evidence and pending objections without dispatching",
    )
    compare.add_argument(
        "--limit", type=int, help="page size (default 3, or 1 for --brief returns)"
    )
    compare.add_argument("--offset", type=int, default=0)
    compare.add_argument(
        "--brief",
        action="store_true",
        help=(
            "compact JSON, page with --offset and --limit. "
            "Include cited records with --evidence"
        ),
    )
    compare.add_argument(
        "--evidence",
        action="store_true",
        help="include the cited records once for each pending review on this page",
    )
    compare.add_argument(
        "--turn",
        action="store_true",
        help="include local permissions and remaining resources for a fresh session",
    )
    ret = cmd("submit", "pin results for a separate decision", "id")
    for option in ("coverage", "remaining", "novelty", "next"):
        ret.add_argument("--" + option, required=True)
    ret.add_argument("--evidence", nargs="*", default=[])
    cmd("challenge", "copy a submitted unit for a separate reviewer", "id", "out")
    replica = cmd(
        "replicate",
        "prepare a fresh check without the submitted answer",
        "id",
        "test",
        "out",
    )
    replica.add_argument(
        "--question",
        required=True,
        help="neutral task including definitions and tolerance",
    )
    replica.add_argument(
        "--inputs", nargs="+", default=[], help="only approved input IDs from this test"
    )
    judge = cmd("decide", "assess the submission and select the next direction", "id")
    judge.add_argument("verdict", choices=DECISIONS)
    judge.add_argument("--next", required=True)
    judge.add_argument("--by")
    judge.add_argument("--review")
    judge.add_argument("--challenge", help="completed review.json for this submission")
    judge.add_argument(
        "--novelty-check",
        help="independent prior-art and replication review for a candidate",
    )
    cmd(
        "interrupt",
        "close an abandoned assignment after reconciliation",
        "id",
        "reason",
    ).add_argument("--confirmed-idle", action="store_true", required=True)
    cmd("reopen", "reopen a settled direction on new information", "id", "reason")
    cmd("rank", "adjust a path's priority and record why", "id", "reason").add_argument(
        "--priority", type=int, required=True
    )
    cmd("refresh", "refresh programme status from the path notebooks")
    for name, help in (
        ("pause", "pause a settled programme"),
        ("stop", "close with a field report, no contribution required"),
        ("finish", "record a reviewed candidate and close"),
        ("restart", "resume after explicit authorization"),
    ):
        parser = cmd(name, help, "reason")
        if name == "restart":
            parser.add_argument("--extra", type=int, default=0)


def change(args, root, p, studies):
    a = args.action
    discovery = (onboarding.load(root) or {}).get("objective") == "discover"
    if a == "restart":
        check(
            p["status"] in ("paused", "stopped", "complete"),
            "Programme is already active",
        )
        check(
            args.extra >= 0 and p["limit"] + args.extra > p["used"],
            "Obtain more units first",
        )
        p.pop("discovery", None)
        p.update(status="active", limit=p["limit"] + args.extra)
        event(p, "Restart", args.reason + f" · {args.extra} additional units")
        return
    check(p["status"] == "active", "Programme is closed or paused")
    if a in ("pause", "stop", "finish"):
        if discovery:
            p["discovery"] = True
        check(
            all(r["status"] not in BUSY for r in p["paths"]),
            "Reconcile all outstanding assignments and reviews before closing",
        )
        if a == "finish":
            if discovery:
                check(
                    discoveries(p),
                    "Forced Novelty needs a new, challenged contribution with a novelty check. Use stop for a bounded report.",
                )
            check(
                any(r["status"] == "candidate" for r in p["paths"]),
                "A paper is optional. Use stop for a field report without a candidate.",
            )
            check(
                all(r["status"] not in READY for r in p["paths"]),
                "Account for outstanding work or stop with a report",
            )
        p.update(
            status={"pause": "paused", "stop": "stopped", "finish": "complete"}[a],
            next=args.reason,
        )
        event(p, a, args.reason)
        return
    if a == "path":
        design = directions.design(args)
        row = path(
            root, p, args.id, args.question, args.why, args.priority, args.origin
        )
        if design:
            row["design"] = design
        return
    row = find(p["paths"], args.id)
    study = studies[args.id]
    if a == "take":
        source = None
        if args.learn_from is not None:
            peer = find(p["paths"], args.learn_from)
            check(
                peer is not row
                and peer["rounds"]
                and peer["rounds"][-1]["state"] in DECISIONS,
                "Choose a different path with a settled review",
            )
            source = peer["rounds"][-1]["unit"]
        take(p, row, study, args.worker, directions.design(args))
        if discovery:
            check(
                "design" in row["rounds"][-1],
                "Forced Novelty needs --rival, --test and --stop-if before taking a unit",
            )
            row["rounds"][-1]["discovery"] = p["id"]
        if source is not None:
            row["rounds"][-1]["learned_from"] = source
    elif a == "rank":
        check(number(args.priority), "Priority must be positive")
        row["priority"] = args.priority
        event(row, "Priority " + str(args.priority), args.reason)
    elif a == "reopen":
        check(
            row["status"] in DECISIONS and row["status"] != "continue",
            "Reopen only a settled path",
        )
        row.update(status="continue", next=args.reason)
        event(row, "Reopened", args.reason)
    else:
        check(
            row["rounds"] and row["rounds"][-1]["unit"] == args.unit,
            "Supply the current --unit N before the command",
        )
        if a == "submit":
            submit(
                row,
                study,
                args.evidence,
                args.coverage,
                args.remaining,
                args.novelty,
                args.next,
            )
        elif a == "decide":
            current = row["rounds"][-1]
            check(
                not args.novelty_check
                or (args.challenge and args.verdict == "candidate"),
                "Use --novelty-check with a candidate and --challenge",
            )
            if args.verdict == "candidate" and (discovery or "discovery" in current):
                check(
                    args.challenge and args.novelty_check,
                    "Forced Novelty requires --challenge and --novelty-check. Record a limited decision if unavailable.",
                )
            if args.challenge is not None:
                from . import evidence

                check(
                    args.by is None and args.review is None,
                    "Use --challenge alone or the pair --by and --review",
                )
                check(row["status"] == "review", "Expected a submitted unit for review")
                note = read(args.challenge)
                challenge.validate(
                    note, row["id"], current, study, row["rounds"], args.verdict
                )
                evidence.protect_excerpts(root, note)
                current["challenge"] = note
                if args.novelty_check:
                    check(
                        "design" in current,
                        "Test a design before submitting a discovery",
                    )
                    extra = read(args.novelty_check)
                    novelty.validate(extra, row["id"], current, study, row["rounds"])
                    evidence.protect_excerpts(root, extra)
                    current.update(novelty_check=extra, discovery=p["id"])
                decide(
                    row,
                    study,
                    args.verdict,
                    note["reviewer"],
                    note["finding"],
                    args.next,
                )
            else:
                check(
                    args.verdict != "candidate" or "design" not in current,
                    "Use challenge to have a separate reviewer test the proposed contribution",
                )
                decide(row, study, args.verdict, args.by, args.review, args.next)
        elif a == "interrupt":
            submit(
                row,
                study,
                [],
                "Interrupted. " + args.reason,
                "Check unreviewed evidence.",
                "Unassessed",
                args.reason,
            )
            decide(
                row,
                study,
                "paused",
                "Coordinator",
                "Interrupted after checking worker state",
                args.reason,
            )
        else:
            raise ValueError("Unknown programme action")
    event(p, row["id"] + " · " + a, row["history"][-1]["detail"])


def show(p, studies, key):
    path, separator, local = key.partition(":")
    row = find(p["paths"], path)
    if not separator:
        return row
    return dict(
        path=path,
        status=row["status"],
        reviewed_in=[
            r["unit"]
            for r in row["rounds"]
            if r["state"] != "assigned" and local in r["evidence"]
        ],
        **model.neighborhood(studies[path], local),
    )


def command(args, root, locked):
    a = args.action
    if args.unit is not None and (
        a in ACTIONS - {"submit", "decide", "interrupt"}
        or a in ("discover", "fork", "bundle", "export", "manuscript")
    ):
        check(
            False, "Only the coordinator can change programme scope, dispatch or export"
        )
    if a == "discover":
        new(root, args.interest, args.limit, guided=args.guided)
        print(root / "status.html")
        return
    if a in ("show", "library") and (root / "SHA256SUMS").exists():
        from . import program_pack

        if a == "library":
            return shelf.browse(args, program_pack.bibliography(root))
        print(dump(program_pack.show(root, args.id)), end="")
        return
    if a in ("verify", "fork", "bundle"):
        from . import program_pack

        if a == "fork":
            check(
                args.limit is not None, "Set --limit to the number of additional units"
            )
            program_pack.fork(root, args.out, args.question, args.limit)
        elif a == "verify" and args.trace is not None:
            print(dump(program_pack.trace(root, args.trace)), end="")
        elif a == "verify" and args.receipts:
            print(dump(program_pack.receipts(root)), end="")
        elif a == "verify":
            print("Verified programme " + program_pack.verify(root)["id"])
        else:
            program_pack.bundle(root, args.out)
            print(args.out)
        return
    check(
        not (root / "SHA256SUMS").exists(),
        "This is a release. Verify and fork it first.",
    )
    with locked(root, inspection=a in ("resume", "weigh")) as lock_fd:
        p, studies = load(root)
        from .driver import guard, exclusive, state

        if a == "weigh":
            check(
                lock_fd is not None,
                "Coordinator busy. Inspect resume and retry after the current write.",
            )
            profile = onboarding.load(root)
            host = state(root)
            limit = 3 if args.limit is None else args.limit
            result = directions.compare(
                root,
                p,
                studies,
                summary(p, studies),
                host,
                profile,
                limit,
                args.offset,
                one_return=args.brief and args.limit is None,
                evidence=args.evidence,
            )
            if args.turn:
                from .evidence import allowance

                result.update(permissions=profile, driver=host, used=p["used"])
                if result["assigned"]:
                    start = args.offset
                    result["recovery"] = [
                        recovery(root, p, find(p["paths"], key), studies[key])
                        for key in result["assigned"][start : start + limit]
                    ]
                if profile:
                    result["allowance"] = allowance(root, profile)
            if profile and (
                profile["objective"] != "explore"
                or profile["options"]
                or profile["institution_hint"]
                or profile["institution"]
                or profile["output"] != "reader"
            ):
                result["instructions"] = onboarding.instructions(profile)
            if args.brief:
                print(
                    json.dumps(
                        result,
                        separators=(",", ":"),
                        ensure_ascii=False,
                        allow_nan=False,
                    )
                )
            else:
                print(dump(result), end="")
            return

        if args.unit is not None and (
            a in onboarding.ACTIONS or a in shelf.ACTIONS - {"use"}
        ):
            check(
                a in shelf.READ_ONLY | {"pages", "passages", "plan-map"}
                or (
                    a in onboarding.ACTIONS
                    and not getattr(args, "file", None)
                    and not getattr(args, "write", None)
                ),
                "Only the coordinator can change shared resources. Use an assigned unit for use.",
            )

        if a in onboarding.ACTIONS:
            if getattr(args, "file", None) or getattr(args, "write", None):
                guard(root, p, a)
                with exclusive(root / "private"):
                    check(
                        not any(r["status"] == "assigned" for r in p["paths"]),
                        "Settle current workers before changing access",
                    )
                    onboarding.command(args, root)
                    if a == "onboard":
                        before = (p.get("guided"), p["next"])
                        p["guided"] = True
                        if p["status"] == "active":
                            p["next"] = summary(p, studies)["next"]
                        if before != (p["guided"], p["next"]):
                            save(root, p)
            else:
                onboarding.command(args, root)
            return
        if a not in ("resume", "show", "refresh") and a not in shelf.READ_ONLY:
            guard(root, p, a)
        if a in shelf.ACTIONS:
            return shelf.command(args, root, p, studies, locked)
        profile = onboarding.load(root)
        needs_setup = p.get("guided", False) and profile is None
        if a == "take":
            check(
                not needs_setup, "Run onboard first. A fork needs fresh authorization."
            )
            if profile:
                slots = profile["max_workers"] if profile["delegate"] else 1
                check(
                    sum(r["status"] == "assigned" for r in p["paths"]) < slots,
                    "Simultaneous assignment limit reached",
                )
        if a in ("resume", "refresh"):
            result = summary(p, studies)
            if profile or needs_setup:
                result["onboarding"] = "required" if needs_setup else "configured"
                if needs_setup:
                    result["ready"] = []
                    result["next"] = (
                        "Review prior findings and record permissions with onboard before dispatch."
                    )
                    p = dict(p, next=result["next"])
            if (root / "private/library.json").exists():
                result["library"] = library.overview(root, library.load(root))
            host_state = state(root)
            if host_state:
                result["driver"] = host_state
                if host_state["status"] in ("failed", "uncertain"):
                    result["ready"] = []
                    result["next"] = (
                        "Inspect the last host turn and weigh --turn. Confirm the host "
                        "and calculations are idle before using reconcile. Settle each "
                        "assigned unit separately."
                    )
                    p = dict(p, next=result["next"])
                elif host_state["status"] == "running":
                    result["ready"] = []
                    # The CLI can show transient state. A saved tracker cannot
                    # tell whether this host is still running when opened later.
                    result["next"] = (
                        "Stop requested. Wait for the current host to return."
                        if host_state["halt"]
                        else "Host turn active. Inspect its progress without dispatching more work."
                    )
            if lock_fd is not None:
                render_status(root, p, studies)
            print(dump(result), end="")
        elif a == "replicate":
            row = find(p["paths"], args.id)
            print(
                dump(challenge.replication(root, row, studies[args.id], args)), end=""
            )
        elif a == "challenge":
            row = find(p["paths"], args.id)
            study = studies[row["id"]]
            packet = challenge.packet(root, row, study, args.unit, args.out)
            if (profile or {}).get("objective") == "discover" or "discovery" in row[
                "rounds"
            ][-1]:
                atomic(args.out / "novelty.json", dump(novelty.template(row, study)))
                packet["novelty"] = (
                    "Use references/novelty.md. Separate the skeptic, historian and replicator. Return novelty.json only if the result survives."
                )
            print(dump(packet), end="")
        elif a == "show":
            print(dump(show(p, studies, args.id)), end="")
        elif a == "manuscript":
            from . import manuscript

            print(dump(manuscript.prepare(root, p, studies, args.check)), end="")
        elif a == "export":
            from . import program_pack

            check(p["status"] != "active", "Pause, finish or stop before export")
            check(
                args.paper or not (args.latex or args.tex_only),
                "Use --paper to include a preprint",
            )
            preferred = args.paper and (profile or {}).get("output") == "preprint"
            program_pack.export(
                root,
                args.out,
                not args.no_pdf,
                include_library=args.include_library,
                paper=args.paper,
                preprint=args.latex or args.tex_only or preferred,
                compile_tex=not args.tex_only
                and (args.latex or (preferred and program_pack.has_tex())),
            )
            print(args.out / "index.html")
            edition = args.out / "preprint"
            if edition.is_dir():
                if (edition / "paper.pdf").is_file():
                    print(edition / "paper.pdf")
                else:
                    print("Preprint sources only:", edition / "paper.tex")
                    if not args.tex_only and not args.no_pdf:
                        print("Install pdflatex for the preprint PDF.")
        else:
            check(a in ACTIONS, "Use an individual path directory for a study command")
            from contextlib import nullcontext

            if a in PATH_ACTIONS:
                find(p["paths"], args.id)
            with (
                locked(root / "paths" / args.id) if a in PATH_ACTIONS else nullcontext()
            ):
                # A path writer may have finished while the coordinator was loading.
                if a in PATH_ACTIONS:
                    p, studies = load(root)
                change(args, root, p, studies)
                if a == "path":
                    studies[args.id] = read(root / "paths" / args.id / "research.json")
                if p["status"] == "active":
                    p["next"] = summary(p, studies)["next"]
                save(root, p)
            if a == "take":
                row = find(p["paths"], args.id)
                print(
                    dump(
                        dict(
                            unit=p["used"],
                            worker=row["worker"],
                            folder=str(root / "paths" / args.id),
                            interest=p["interest"],
                            question=row["question"],
                            why=row["why"],
                            next=row["next"],
                            remaining=row["remaining"],
                            previous_review=row["review"],
                            prior_evidence=row["evidence"],
                            instructions=onboarding.instructions(profile),
                            related_review=directions.related_review(
                                p, row["rounds"][-1]
                            ),
                            input_digest=row["digest"],
                            origin=row["origin"],
                            origin_digest=row["origin_digest"],
                            design=row["rounds"][-1].get("design"),
                        )
                    ),
                    end="",
                )
