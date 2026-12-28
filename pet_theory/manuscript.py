"""A cross-path paper is a reading of a settled programme, never a new study."""

import re

from . import challenge, evidence, model, reader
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
            paths=list(view["reviews"]),
            records={k: [item["id"] for item in view[k]] for k in model.GROUPS},
        )
    return dict(
        template=dict(
            version=VERSION,
            programme_sha256=digest(root / "programme.json"),
            paper=dict(
                title="",
                authors=[""],
                abstract="",
                sections=[dict(title="", body="")],
                limitations=[""],
                questions=[""],
            ),
        ),
        guidance="Write only the template. Cite [path:ID] in prose. Include a reviewed claim with a linked trial and cite prior work. Read the underlying records and objections first.",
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
        for group in re.findall(r"\[([^\[\]\n]+)\]", paragraph):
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


def assemble(root, p, studies, doc):
    """Resolve citations and their evidence without merging path-local namespaces."""
    fields(doc, "version programme_sha256", optional="paper")
    check(
        doc["version"] == VERSION
        and doc["programme_sha256"] == digest(root / "programme.json"),
        "Manuscript belongs to a different programme revision. Recheck the evidence.",
    )
    paper = doc["paper"]
    model.paper_fields(paper)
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
    tested = False

    def resolve(key):
        nonlocal tested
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
                and item["id"] in challenge.examined(studies[path], latest)
            ):
                # The lead's notebook remains provisional. The coordinator's
                # later decision is visible alongside that original assessment.
                record["status"] = "provisional · candidate after challenge"
                tested = True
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
                    tested = True
        if kind == "tests" and "receipt" in item:
            record["receipt"] = dict(
                item["receipt"], output=f"{path}:{item['receipt']['output']}"
            )
        records[kind].append(record)

    for key in cited:
        resolve(key)
    check(
        tested,
        "Cite a reviewed claim and its linked completed test from the same submission",
    )
    check(
        any(index[key][1] == "sources" for key in cited),
        "Cite the closest source in the paper",
    )
    return dict(
        id=p["id"],
        version=VERSION,
        question=p["interest"],
        paper=paper,
        history=p["history"],
        reviews=reviews,
        **records,
    )


def render(out, p, studies, doc, pdf):
    view = assemble(out, p, studies, doc)
    (out / "paper.json").write_text(model.dump(doc), encoding="utf-8")
    page = out / "paper.html"
    page.write_text(reader._Reader(view).document(pdf), encoding="utf-8")
    if pdf:
        reader._pdf(page)
