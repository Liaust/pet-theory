"""A cross-path paper is a reading of a settled programme, never a new study."""

import re

from . import challenge, evidence, model, novelty, programme, reader, typeset
from .model import check, digest, fields, read

VERSION = "manuscript-1"


def prepare(root, p, studies, file=None):
    """Offer the agent a short writing brief or check a completed manuscript."""
    check(p["status"] != "active", "Settle the programme before drafting the paper")
    if file is not None:
        doc = read(file)
        evidence.protect_excerpts(root, doc)
        view = assemble(root, p, studies, doc)
        return dict(
            title=doc["paper"]["title"],
            formal=view["formal"],
            paths=list(view["reviews"]),
            records={k: [item["id"] for item in view[k]] for k in model.GROUPS},
        )
    return dict(
        interest=p["interest"],
        template=dict(
            version=VERSION,
            programme_sha256=digest(root / "programme.json"),
            formal=[],
            paper=dict(
                title="",
                authors=[""],
                abstract="",
                sections=[dict(title="", body="")],
                limitations=[""],
                questions=[""],
            ),
        ),
        guidance="Read references/scientific-writing.md and the underlying records and objections. Write only the template. Cite a reviewed claim and prior work as [path:ID] in the abstract or body. Leave formal empty unless mapping existing Lean declarations.",
        discovery_required=p.get("discovery", False),
        candidates={
            key: dict(
                nearest=key.split(":")[0] + ":" + note["nearest"],
                difference=note["difference"],
                importance=note["importance"],
                scope=note["scope"],
                limits=note["limits"],
            )
            for key, note in sorted(programme.discoveries(p).items())
        },
        closing_note=p["next"],
        paths=[
            dict(
                path=row["id"],
                status=row["status"],
                question=row["question"],
                finding=row["coverage"],
                review=row["review"],
                remaining=row["remaining"],
                evidence=row["evidence"],
            )
            for row in p["paths"]
        ],
    )


def _cited(paper):
    prose = [
        paper["abstract"],
        *(s["body"] for s in paper["sections"]),
        *paper["limitations"],
        *paper["questions"],
    ]
    for paragraph in prose:
        # A subscript like x[i] has no bearing on the evidence index.
        paragraph = re.sub(r"\\\(.*?\\\)|\\\[.*?\\\]", " ", paragraph, flags=re.S)
        for group in re.findall(r"(?<!\\)\[([^\[\]\n]+)\]", paragraph):
            # Leave numerical intervals and mathematical expressions alone.
            if ":" not in group and not re.fullmatch(
                r"[A-Za-z][\w-]*(?:,\s*[A-Za-z][\w-]*)*", group
            ):
                continue
            for raw in group.split(","):
                key = raw.strip()
                check(
                    re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*:[A-Za-z][A-Za-z0-9_-]*", key),
                    f"Use [path:ID] in programme papers, found [{group}]",
                )
                yield key


def _formal(rows, cited, index):
    """Check claim and file references. Never interpret or run the supplied Lean."""
    check(isinstance(rows, list), "Expected a list of formalization mappings")
    seen = set()
    for row in rows:
        fields(row, "claim artifact declaration coverage limits")
        key, artifact, name = row["claim"], row["artifact"], row["declaration"]
        check(key in cited and index[key][1] == "claims", "Map a directly cited claim")
        check(
            artifact in index
            and index[artifact][:2] == (index[key][0], "artifacts")
            and index[artifact][2]["path"].endswith(".lean"),
            "Map a pinned .lean file from the claim's path",
        )
        check(
            re.fullmatch(r"[^\W\d][\w']*(?:\.[^\W\d][\w']*)*", name),
            "Give a Lean declaration name",
        )
        check(
            row["coverage"] in ("partial", "full"),
            "Use partial or full coverage for this claim",
        )
        check((key, name) not in seen, "Duplicate formalization mapping")
        seen.add((key, name))
    return rows


def assemble(root, p, studies, doc, *, existing=False):
    """Resolve citations and their evidence without merging path-local namespaces."""
    fields(doc, "version programme_sha256", optional="paper formal")
    check(
        doc["version"] == VERSION
        and doc["programme_sha256"] == digest(root / "programme.json"),
        "Manuscript belongs to a different programme revision. Recheck the evidence.",
    )
    paper = doc["paper"]
    model.paper_fields(paper)
    typeset.validate_math(paper)
    index = {
        f"{path}:{item['id']}": (path, kind, item)
        for path, study in studies.items()
        for kind in model.GROUPS
        for item in study[kind]
    }
    paths = {row["id"]: row for row in p["paths"]}
    cited = list(dict.fromkeys(_cited(paper)))
    records = {kind: [] for kind in model.GROUPS}
    reviews = {}
    seen = set()
    tested = set()

    def resolve(key):
        if key in seen:
            return
        check(key in index, f"Unresolved programme citation [{key}]")
        seen.add(key)
        path, kind, item = index[key]
        row = paths[path]
        check(row["rounds"], f"No review on {path}")
        reviews[path] = row
        record = dict(item, id=key)
        if "evidence" in item:
            record["evidence"] = [f"{path}:{ref}" for ref in item["evidence"]]
            for ref in record["evidence"]:
                resolve(ref)
        if kind == "claims":
            rounds = [r for r in row["rounds"] if item["id"] in r["evidence"]]
            check(rounds, f"Claim [{key}] was never submitted for review")
            latest = row["rounds"][-1]
            if (
                item["status"] == "provisional"
                and row["status"] == "candidate"
                and item["id"]
                in (
                    novelty.claims(latest["novelty_check"])
                    if "novelty_check" in latest
                    else challenge.examined(studies[path], latest)
                )
            ):
                # The lead's notebook remains provisional. The coordinator's
                # later decision is visible alongside that original assessment.
                record["status"] = "provisional · candidate after challenge"
                tested.add(key)
            # A later submission can dispute the old finding using new tests.
            # Include those checks without changing the original evidence links.
            for followup in rounds[1:]:
                for ref in followup["evidence"]:
                    other = f"{path}:{ref}"
                    if index[other][1] == "tests":
                        resolve(other)
            for ref in record["evidence"]:
                _, group, trial = index[ref]
                if (
                    group == "tests"
                    and trial["status"] in ("supported", "observed", "contradicted")
                    and item["status"] in ("supported", "observed", "contradicted")
                    and any(trial["id"] in r["evidence"] for r in rounds)
                ):
                    tested.add(key)
        if kind == "tests" and "receipt" in item:
            record["receipt"] = dict(
                item["receipt"], output=f"{path}:{item['receipt']['output']}"
            )
        records[kind].append(record)

    for key in cited:
        resolve(key)
    formal = _formal(doc.get("formal", []), cited, index)
    for mapping in formal:
        resolve(mapping["artifact"])
    # Older editions allowed the only result or source in the limitations
    # or open questions. Keep those editions verifiable and forkable.
    main = (
        set(cited)
        if existing and not p.get("discovery")
        else set(_cited(dict(paper, limitations=[], questions=[])))
    )
    if p.get("discovery"):
        check(
            p["status"] == "complete"
            and any(
                key in main and f"{index[key][0]}:{note['nearest']}" in main
                for key, note in programme.discoveries(p).items()
            ),
            "Forced Novelty needs a completed programme. Cite the surviving claim and its nearest work in the main text, or export a report without --paper.",
        )
    check(
        tested.intersection(main),
        "In the abstract or body, cite a reviewed claim linked to a completed test from the same submission",
    )
    check(
        any(index[key][1] == "sources" for key in main),
        "Cite the closest source in the abstract or body",
    )
    return dict(
        id=p["id"],
        version=VERSION,
        question=p["interest"],
        paper=paper,
        history=p["history"],
        reviews=reviews,
        formal=formal,
        **records,
    )


def render(out, view, doc, pdf):
    (out / "paper.json").write_text(model.dump(doc), encoding="utf-8")
    page = out / "paper.html"
    page.write_text(reader._Reader(view).document(pdf), encoding="utf-8")
    if pdf:
        reader._pdf(page)
