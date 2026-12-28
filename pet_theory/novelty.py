"""A bounded search for prior work and an independent check of a challenged result."""

from . import challenge
from .model import check, fields, text

PLACEHOLDERS = {"-", "?", "n/a", "none", "unknown", "tbd", "unassessed", "unsearched"}


def template(row, study):
    from .programme import record_hash

    r = row["rounds"][-1]
    check(
        row["status"] == "review" and r["after"] == record_hash(study),
        "Use the current submitted study for novelty review",
    )
    return dict(
        path=row["id"],
        unit=r["unit"],
        digest=r["after"],
        claims=[],
        scope="",
        nearest="",
        difference="",
        importance="",
        historian="",
        searches=[dict(where="", query="", finding="") for _ in range(2)],
        limits="",
        replicator="",
        replication="",
        method="",
        finding="",
        comparison="",
        outcome="",
    )


def claims(note):
    """Only these claims in a validated round survived the extra review."""
    return set(note["claims"]) if note and note["outcome"] == "survives" else set()


def _key(value):
    return " ".join(value.casefold().split())


def _details(data, names):
    for name in names.split():
        check(
            _key(data[name]) not in PLACEHOLDERS,
            f"Give a specific novelty review entry for {name}",
        )


def validate(note, path, r, study, rounds):
    fields(
        note,
        "path digest scope nearest difference importance historian limits "
        "replicator replication method finding comparison outcome",
        "claims searches",
        "unit",
    )
    challenge.check_submission(note, path, r, "Novelty check")
    check(
        note["outcome"] == "survives",
        "Only promote a surviving result. Record prior work, mismatches or gaps in the path decision.",
    )
    check("challenge" in r, "A novelty check also needs an independent challenge")
    review = r["challenge"]
    challenge.validate(review, path, r, study, rounds, "candidate")
    _details(
        note,
        "scope difference importance historian limits replicator method finding comparison",
    )
    _details(review, "reviewer objection method finding prior_work")
    reviewers = {
        _key(who) for who in (review["reviewer"], note["historian"], note["replicator"])
    }
    check(
        len(reviewers) == 3
        and reviewers.isdisjoint(_key(prev["worker"]) for prev in rounds),
        "Use separate reviewers for challenge, history and replication, distinct from every lead on this path",
    )

    queries = set()
    for search in note["searches"]:
        fields(search, "where query finding")
        _details(search, "where query finding")
        queries.add(_key(search["query"]))
    check(
        len(queries) >= 2,
        "Try at least two distinct searches, including an alternative formulation",
    )
    check(
        _key(note["difference"]) != _key(note["importance"]),
        "Explain why the specific difference matters",
    )
    check(
        len({_key(note[k]) for k in ("method", "finding", "comparison")}) == 3,
        "Describe the independent check, its result and the comparison separately",
    )

    check(all(map(text, note["claims"])), "Expected claim IDs")
    covered = claims(note)
    check(
        covered and len(covered) == len(note["claims"]), "List distinct reviewed claims"
    )
    check(
        covered
        <= challenge.examined(
            study, r, source=note["nearest"], test=note["replication"]
        ),
        "Cite the closest source and a fresh decisive test checked in the challenge. "
        "Each reviewed claim must link to that test, and provisional claims to that source.",
    )
