"""Evidence for the coordinator's next decision. Never schedule or score a hypothesis."""

from collections import Counter

from . import library
from .model import GROUPS, check, evidence_ids, fields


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


def _wording(value):
    return " ".join(value.casefold().split())


def validate(record):
    fields(record, "rival test stop_if")
    check(
        len({_wording(v) for v in record.values()}) == 3,
        "Distinguish the rival, test and stopping condition",
    )


def proposed(row):
    # A previous test is history. Never carry it forward as a fresh prediction.
    return row.get("design") if not row["rounds"] else None


def _ordered(links):
    order = (
        "contradicts",
        "needs-review",
        "qualifies",
        "equivalent",
        "extends",
        "supports",
    )
    return sorted(links, key=lambda edge: order.index(edge["relation"]))


def leads(data, limit, offset):
    """Expose existing comparisons for inspection. Never synthesize a dispute."""
    claims = {c["id"]: c for c in data["claims"]}

    def ref(key):
        return {k: claims[key][k] for k in ("id", "work", "text", "scope", "locator")}

    links = _ordered(data["links"])
    return [
        dict(
            relation=e["relation"],
            note=e["note"],
            source=ref(e["from"]),
            target=ref(e["to"]),
        )
        for e in links[offset : offset + limit]
    ]


def literature_checks(data, sources):
    """Offer leads on the cited edition. A shared URL cannot establish a revision."""
    works = {w["sha256"]: w["id"] for w in data["works"] if "sha256" in w}
    matches = {s["id"]: works[s["sha256"]] for s in sources if s.get("sha256") in works}
    if not matches:
        return None
    papers = set(matches.values())
    keys = {c["id"] for c in data["claims"] if c["work"] in papers}
    links = _ordered(e for e in data["links"] if e["from"] in keys or e["to"] in keys)
    return dict(
        same_revision=matches,
        total_links=len(links),
        links=[
            dict(e, note=e["note"][:240] + "…") if len(e["note"]) > 240 else e
            for e in links[:3]
        ],
    )


def _lesson(peer, source):
    """Distinguish a skeptic's objection from the finding that answered it."""
    challenge = source.get("challenge")
    item = dict(
        path=peer["id"],
        unit=source["unit"],
        state=source["state"],
        finding=source["coverage"],
        objection=challenge["objection"] if challenge else source["review"],
        gap=source["remaining"],
        prior_work=challenge["prior_work"] if challenge else source["novelty"],
        recheck=peer["rounds"][-1]["unit"] != source["unit"]
        or peer["digest"] != source["after"],
    )
    if challenge:
        item.update(response=challenge["finding"], outcome=challenge["outcome"])
    if assessment := source.get("novelty_check"):
        item.update(
            nearest=assessment["nearest"],
            difference=assessment["difference"],
            importance=assessment["importance"],
            scope=assessment["scope"],
            search_limits=assessment["limits"],
        )
    return item


def related_review(p, assignment):
    """Keep the other study's evidence IDs and version separate from this assignment."""
    if "learned_from" not in assignment:
        return None
    for peer in p["paths"]:
        for source in peer["rounds"]:
            if source["unit"] == assignment["learned_from"]:
                return dict(
                    _lesson(peer, source),
                    question=peer["question"],
                    evidence=source["evidence"],
                    digest=source["after"],
                )


def origin_changed(parent, digest):
    """The notebook revision alone cannot distinguish multiple reviews."""
    return (
        parent["digest"] != digest
        or parent["status"] in ("review", "assigned")
        or sum(r.get("after") == digest for r in parent["rounds"]) != 1
    )


def _prior_checks(p, row, item):
    """Recall one reviewed unit per explicit connection, even outside the page."""
    test = (item.get("design") or {}).get("test")
    if row["status"] == "continue":
        test = row["next"]
    wording = _wording(test) if test else None
    if not (wording or row["rounds"] or row["origin"]):
        return
    linked = {r["learned_from"] for r in row["rounds"] if "learned_from" in r}
    related = item.get("related_review")
    matches = {}

    def remember(reason, peer, source):
        if reason not in matches or source["unit"] > matches[reason][1]["unit"]:
            matches[reason] = peer, source

    for peer in p["paths"]:
        origin = peer["id"] == row["origin"]
        if origin:
            versions = [
                s["unit"]
                for s in peer["rounds"]
                if s.get("after") == row["origin_digest"]
            ]
            if len(versions) > 1:
                item["ambiguous_origin"] = dict(
                    path=peer["id"],
                    matching_units=len(versions),
                    first=versions[0],
                    last=versions[-1],
                )
        for source in peer["rounds"]:
            if source["state"] in ("review", "assigned"):
                continue
            if origin and len(versions) == 1 and source["unit"] == versions[0]:
                remember("origin", peer, source)
            if source["unit"] in linked:
                if not related:
                    remember("learned_from", peer, source)
                if peer["rounds"][-1]["unit"] != source["unit"]:
                    remember("changed_link", peer, source)
            if peer["id"] == row["id"]:
                if "challenge" in source:
                    remember("challenge", peer, source)
                if row["status"] == "review":
                    remember("previous_decision", peer, source)
            design = source.get("design")
            if wording and design and _wording(design["test"]) == wording:
                remember("same_test_wording", peer, source)

    checks = {}
    for reason, (peer, source) in matches.items():
        unit = source["unit"]
        if related and unit == related["unit"]:
            related.setdefault("via", ["learned_from"]).append(reason)
            continue
        if unit not in checks:
            checks[unit] = dict(_lesson(peer, source), via=[])
        if reason == "previous_decision":
            checks[unit]["requested_next"] = source["next"]
        checks[unit]["via"].append(reason)
    if checks:
        item["prior_checks"] = list(checks.values())


def _other_tests(study, selected):
    """Keep local checks outside the citation graph separate from submitted evidence."""
    others = [t for t in reversed(study["tests"]) if t["id"] not in selected]
    if not others:
        return None
    # Reserve one of three places for an explicit contradiction, even if old.
    sample = others[:3]
    contrary = next((t for t in others if t["status"] == "contradicted"), None)
    if contrary and contrary not in sample:
        sample[-1] = contrary

    def excerpt(value):
        return value if not value or len(value) <= 180 else value[:179] + "…"

    return dict(
        count=len(others),
        sample=[
            dict(
                id=t["id"],
                status=t["status"],
                hypothesis=excerpt(t["hypothesis"]),
                result=excerpt(t.get("result")),
            )
            for t in sample
        ],
    )


def review(p, row, study, *, literature=None):
    last = row["rounds"][-1]
    cited = set(last["evidence"])
    fresh = cited - set(last["inputs"])
    item = dict(
        id=row["id"],
        unit=last["unit"],
        worker=last["worker"],
        question=row["question"],
        opening=row["why"],
        design=last.get("design"),
        related_review=related_review(p, last),
        coverage=last["coverage"],
        novelty=last["novelty"],
        remaining=last["remaining"],
        proposed_next=last["next"],
        evidence=last["evidence"],
        fresh_ids=sorted(fresh),
    )
    if literature is not None:
        selected = evidence_ids(study, cited)
        item["records"] = {
            group: [r for r in study[group] if r["id"] in selected] for group in GROUPS
        }
        item["records"]["links"] = [
            link
            for link in study["links"]
            if link["from"] in selected or link["to"] in selected
        ]
        item["omissions"] = study["omissions"]
        if others := _other_tests(study, selected):
            item["uncited_tests"] = others
        if checks := literature_checks(literature, item["records"]["sources"]):
            item["literature_checks"] = checks
    else:
        item["new_tests"] = [
            dict(
                id=t["id"],
                hypothesis=t["hypothesis"],
                status=t["status"],
                result=t.get("result"),
            )
            for t in study["tests"]
            if t["id"] in fresh
        ]
    _prior_checks(p, row, item)
    return item


def compare(
    root,
    p,
    studies,
    summary,
    host,
    profile,
    limit,
    offset,
    *,
    one_return=False,
    evidence=False,
):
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
        # A driver turn can decide only one return. Keep other windows intact,
        # especially open-worker recovery and the parent paper's questions.
        waiting = summary["review"][offset : offset + (1 if one_return else limit)]
        literature = library.load(root) if evidence else None
        return result(
            "review",
            "Compare the prediction against the actual test. Check the rival, prior work and scope before deciding.",
            returns=[
                review(p, rows[key], studies[key], literature=literature)
                for key in waiting
            ],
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
                tests=dict(Counter(t["status"] for t in studies[key]["tests"])),
                previous_test=r["rounds"][-1].get("design"),
            )
        if r["origin"]:
            item["origin"] = r["origin"]
            item["recheck_origin"] = origin_changed(
                rows[r["origin"]], r["origin_digest"]
            )
        _prior_checks(p, r, item)
        choices.append(item)
    latest = sorted(
        (r for r in p["paths"] if r["rounds"]), key=lambda r: -r["rounds"][-1]["unit"]
    )
    recent = [
        dict(
            id=r["id"],
            state=r["rounds"][-1]["state"],
            unit=r["rounds"][-1]["unit"],
            finding=r["coverage"],
            objection=r["rounds"][-1]
            .get("challenge", {})
            .get("objection", r["review"]),
            challenge=r["rounds"][-1].get("challenge"),
            gap=r["remaining"],
            next=r["next"],
        )
        for r in latest[offset : offset + limit]
    ]
    data = library.load(root)
    comparisons = leads(data, limit, offset)
    hints = []
    if profile:
        works = data["works"]
        pinned = sum("sha256" in w for w in works)
        state["literature"] = dict(
            works=len(works), pinned=pinned, claims=len(data["claims"])
        )
        if profile["search"] and not works:
            hints.append(
                "Check the nearest prior answer before choosing a test. Use pt search or lookup and inspect the original. Record gaps if access fails."
            )
        if profile["downloads"] and not pinned:
            route = "pt fetch or attach" if profile["search"] else "pt attach"
            hints.append(
                f"Within permission and allowance, keep the decisive edition with {route}. Check the actual pages."
            )
        if (
            profile["mapping"] != "essential"
            and not data["claims"]
            and (profile["downloads"] or any(library.local(root, w) for w in works))
        ):
            hints.append(
                "If a disputed premise changes the test, use pt plan-map on the relevant PDFs, then focus within allowance. See references/library.md."
            )
    if not ready:
        hints.append("Seek a new testable direction or explain what would reopen one.")
    elif len(ready) == 1 and len(rows) == 1:
        hints.append(
            "Only one path so far. Look for an independent mechanism or a counterexample."
        )
    prior_checks = [prior for item in choices for prior in item.get("prior_checks", [])]
    if any("ambiguous_origin" in item for item in choices):
        hints.append(
            "Multiple parent reviews share a notebook revision. Inspect the parent before attributing a particular finding."
        )
    if any(prior["recheck"] for prior in prior_checks):
        hints.append(
            "A newer unit exists. Check what changed before relying on an earlier review."
        )
    if any("same_test_wording" in prior["via"] for prior in prior_checks):
        hints.append(
            "A prior design used the same test wording. Check what ran and what a repeat would resolve."
        )
    elif any(item.get("previous_test") for item in choices):
        hints.append("Define what the next test can change before repeating a path.")
    if comparisons:
        hints.append(
            "These links are interpretations. Recheck both sources before treating a difference as a research gap."
        )
    if profile and profile["autonomy"] == "ask":
        hints.append(
            "Save the first proposal with pt path --why --rival --test --stop-if before asking. Wait for approval before pt take."
            if not rows
            else "Confirm this assignment with the researcher before taking it."
        )
    return result(
        "compare" if ready else "discover",
        "Rule out known answers. Which affordable test would lead to different next steps depending on its result?"
        if rows
        else "Find a puzzle in this field. What does prior work explain, what else fits and where would their predictions differ?",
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
