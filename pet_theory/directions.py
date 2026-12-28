"""Evidence for the coordinator's next decision. Never schedule or score a hypothesis."""

from collections import Counter

from . import library
from .model import check, fields


def arguments(parser):
    parser.add_argument(
        "--rival", help="strong alternative that can explain the same evidence"
    )
    parser.add_argument("--test", help="smallest check on which the accounts differ")
    parser.add_argument("--stop-if", help="observation or bound that changes the plan")


def design(args):
    record = dict(rival=args.rival, test=args.test, stop_if=args.stop_if)
    if all(v is None for v in record.values()):
        return None
    validate(record)
    return record


def validate(record):
    fields(record, "rival test stop_if")
    check(
        len({" ".join(v.casefold().split()) for v in record.values()}) == 3,
        "Distinguish the rival, test and stopping condition",
    )


def proposed(row):
    # A previous test is history. Never carry it forward as a fresh prediction.
    return row.get("design") if not row["rounds"] else None


def leads(data, limit, offset):
    """Expose existing comparisons for inspection. Never synthesize a dispute."""
    order = (
        "contradicts",
        "needs-review",
        "qualifies",
        "equivalent",
        "extends",
        "supports",
    )
    claims = {c["id"]: c for c in data["claims"]}

    def ref(key):
        return {k: claims[key][k] for k in ("id", "work", "text", "scope", "locator")}

    links = sorted(data["links"], key=lambda edge: order.index(edge["relation"]))
    return [
        dict(
            relation=e["relation"],
            note=e["note"],
            source=ref(e["from"]),
            target=ref(e["to"]),
        )
        for e in links[offset : offset + limit]
    ]


def related_review(p, assignment):
    """Keep the other study's evidence IDs and version separate from this assignment."""
    if "learned_from" not in assignment:
        return None
    for peer in p["paths"]:
        for source in peer["rounds"]:
            if source["unit"] == assignment["learned_from"]:
                return dict(
                    path=peer["id"],
                    unit=source["unit"],
                    question=peer["question"],
                    finding=source["coverage"],
                    objection=source["review"],
                    gap=source["remaining"],
                    evidence=source["evidence"],
                    digest=source["after"],
                    recheck=peer["status"] == "assigned"
                    or peer["digest"] != source["after"],
                )


def review(p, row, study):
    last = row["rounds"][-1]
    cited = set(last["evidence"])
    fresh = cited - set(last["inputs"])
    return dict(
        id=row["id"],
        unit=last["unit"],
        worker=last["worker"],
        question=row["question"],
        design=last.get("design"),
        related_review=related_review(p, last),
        coverage=last["coverage"],
        novelty=last["novelty"],
        remaining=last["remaining"],
        proposed_next=last["next"],
        evidence=last["evidence"],
        fresh_ids=sorted(fresh),
        new_tests=[
            dict(id=t["id"], status=t["status"])
            for t in study["tests"]
            if t["id"] in fresh
        ],
    )


def compare(root, p, studies, summary, host, profile, limit, offset):
    """Use current records only. Snapshot a choice only on path creation or assignment."""
    check(
        1 <= limit <= 20 and offset >= 0, "Use a limit of 1–20 and a nonnegative offset"
    )
    rows = {r["id"]: r for r in p["paths"]}
    state = dict(
        interest=p["interest"],
        units_left=p["limit"] - p["used"],
        status=p["status"],
        assigned=summary["assigned"],
        pending_review=summary["review"],
        outcomes=dict(Counter(r["status"] for r in p["paths"])),
    )
    # Keep the operational resume short after the first fork action. Comparisons
    # still need the immediate parent's caveat throughout the investigation.
    if "parent" in p:
        prior_paper = root / "private/parent-paper.json"
        if prior_paper.is_file() and not prior_paper.is_symlink():
            from .model import read

            edition = read(prior_paper)
            if edition["programme_sha256"] == p["parent"]["sha256"]:
                paper = edition["paper"]
                state["prior_paper"] = dict(
                    title=paper["title"],
                    questions=paper["questions"][:limit],
                    file="private/parent-paper.json",
                )
        for pos in range(len(p["history"]) - 1, 0, -1):
            if p["history"][pos]["event"] == "Fork":
                prior = p["history"][pos - 1]
                if prior["event"] in ("pause", "stop", "finish"):
                    state["prior_scope"] = prior["detail"]
                break

    def result(step, task, **details):
        return dict(state, step=step, task=task, **details)

    if host and (
        host["status"] in ("failed", "uncertain")
        or (host["status"] == "running" and host["halt"])
    ):
        return result(
            "reconcile",
            "Inspect the host and outstanding work before any further dispatch.",
        )
    if p["status"] != "active":
        return result("closed", p["next"])
    if p.get("guided") and profile is None:
        return result("onboard", "Agree scope in the agent before starting research.")
    if summary["review"]:
        waiting = summary["review"][offset : offset + limit]
        return result(
            "review",
            "Compare the prediction against the actual test. Check the rival, prior work and scope before deciding.",
            returns=[review(p, rows[key], studies[key]) for key in waiting],
        )
    if summary["assigned"]:
        return result(
            "reconcile",
            "Check live workers before allocating more work. Never duplicate an uncertain assignment.",
        )
    if not state["units_left"]:
        return result(
            "report",
            "Settle the programme or request an explicit extension. Record unchecked directions.",
        )
    ready = summary["ready"]
    tests = {key: Counter(t["status"] for t in studies[key]["tests"]) for key in rows}
    choices = []
    for key in ready[offset : offset + limit]:
        r = rows[key]
        item = dict(
            id=key, question=r["question"], priority=r["priority"], opening=r["why"]
        )
        if proposed(r):
            item["design"] = proposed(r)
        if r["rounds"]:
            item.update(
                last_review=r["review"],
                remaining=r["remaining"],
                next=r["next"],
                tests=dict(tests[key]),
                previous_test=r["rounds"][-1].get("design"),
            )
        if r["origin"]:
            item["origin"] = r["origin"]
            item["recheck_origin"] = rows[r["origin"]]["digest"] != r["origin_digest"]
        choices.append(item)
    latest = sorted(
        (r for r in p["paths"] if r["rounds"]), key=lambda r: -r["rounds"][-1]["unit"]
    )
    recent = [
        dict(
            id=r["id"],
            state=r["rounds"][-1]["state"],
            finding=r["coverage"],
            objection=r["review"],
            challenge=r["rounds"][-1].get("challenge"),
            gap=r["remaining"],
            next=r["next"],
        )
        for r in latest[offset : offset + limit]
    ]
    data = library.load(root)
    comparisons = leads(data, limit, offset)
    hints = []
    if not ready:
        hints.append("Seek a new testable direction or explain what would reopen one.")
    elif len(ready) == 1 and len(rows) == 1:
        hints.append(
            "Only one path so far. Look for an independent mechanism or a counterexample."
        )
    if any(item.get("recheck_origin") for item in choices):
        hints.append(
            "The upstream evidence changed. Check applicability before reusing a result."
        )
    if any(item.get("previous_test") for item in choices):
        hints.append("Define what the next test can change before repeating a path.")
    if comparisons:
        hints.append(
            "These links are interpretations. Recheck both sources before treating a difference as a research gap."
        )
    if profile and profile["autonomy"] == "ask":
        hints.append("Confirm this assignment with the researcher before taking it.")
    return result(
        "compare" if ready else "discover",
        "Which affordable test would change a decision? Seek prior answers and try to defeat the leading explanation.",
        window=dict(
            offset=offset,
            limit=limit,
            choices=len(ready),
            recent=len(latest),
            links=len(data["links"]),
        ),
        choices=choices,
        recent=recent,
        comparisons=comparisons,
        reminders=hints,
    )
