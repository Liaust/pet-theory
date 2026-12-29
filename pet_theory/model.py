"""Format v1. Only declared release fields can cross the private workspace boundary."""

from graphlib import CycleError, TopologicalSorter
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def parse_json(raw, source):
    def unique(pairs):
        check(len(dict(pairs)) == len(pairs), f"Duplicate key in {source}")
        return dict(pairs)

    return json.loads(raw, object_pairs_hook=unique)


def read(path):
    return parse_json(Path(path).read_text(encoding="utf-8"), path)


def dump(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def text(value):
    return (
        isinstance(value, str)
        and value.strip()
        and not any(ord(ch) < 32 and ch not in "\n\r\t" for ch in value)
    )


def fields(obj, strings="", arrays="", optional=""):
    check(isinstance(obj, dict), "Expected a JSON object")
    for key in strings.split():
        check(text(obj.get(key)), f"Missing or empty text: {key}")
    for key in arrays.split():
        check(isinstance(obj.get(key), list), f"Expected an array: {key}")
    extra = set(obj).difference(strings.split(), arrays.split(), optional.split())
    check(not extra, f"Unexpected fields: {sorted(extra)}")


def artifact_path(root, name):
    """Use only plain files under files/. No hidden files or symbolic links."""
    check(isinstance(name, str) and name.startswith("files/"), "Expected files/<name>")
    target = root
    for part in name.split("/"):
        check(
            re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part),
            f"Unsafe filename: {part}",
        )
        target /= part
        check(not target.is_symlink(), f"Symbolic link: {target}")
    check(target.is_file(), f"Missing file: {target}")
    return target


GROUPS = ("sources", "tests", "claims", "artifacts")
REPLAY = {"replay:guide", "replay:external", "replay:generated-by", "replay:compares"}


def _check_replay(study, by_id):
    tests = {t["id"]: t for t in study["tests"]}
    guides = {}
    producers = {}
    dependencies = TopologicalSorter()
    for key, t in tests.items():
        if "receipt" in t:
            receipt = t["receipt"]
            output = receipt["output"]
            check(output not in producers, f"Conflicting generators for {output}")
            producers[output] = key
            dependencies.add(key, *receipt["inputs"])
    for link in study["links"]:
        start, end, relation = link["from"], link["to"], link["relation"]
        if relation not in REPLAY:
            continue
        kinds = by_id[start], by_id[end]
        error = f"Invalid {relation} link from {start} to {end}"
        if relation == "replay:guide":
            check(kinds[0] in ("tests", "claims"), error)
            check(kinds[1] == "artifacts", error)
            check(
                guides.setdefault(start, end) == end, f"Conflicting guides for {start}"
            )
        elif relation == "replay:external":
            check(kinds[0] == "tests" and kinds[1] in ("sources", "artifacts"), error)
        elif relation == "replay:generated-by":
            check(kinds == ("artifacts", "tests"), error)
            check(
                producers.setdefault(start, end) == end,
                f"Conflicting generators for {start}",
            )
        else:
            check(kinds == ("tests", "artifacts"), error)
            t = tests[start]
            check(end in t.get("receipt", {}).get("inputs", t["evidence"]), error)

    # A test's evidence can include its own results. Only receipt inputs
    # are known to be required before execution.
    for output, producer in producers.items():
        dependencies.add(output, producer)
    try:
        dependencies.prepare()
    except CycleError as exc:
        raise ValueError(
            "Replay dependency cycle: " + " -> ".join(exc.args[1])
        ) from None


def evidence_ids(study, keys):
    """Deduplicate cited evidence and follow outputs back to their generators."""
    records = {r["id"]: r for group in ("claims", "tests") for r in study[group]}
    edges = {k: row["evidence"].copy() for k, row in records.items()}
    for t in study["tests"]:
        if "receipt" in t:
            edges.setdefault(t["receipt"]["output"], []).append(t["id"])
    for link in study["links"]:
        if link["relation"] not in REPLAY:
            continue
        edges.setdefault(link["from"], []).append(link["to"])

    seen, pending = set(), list(keys)
    while pending:
        row = pending.pop()
        if row not in seen:
            seen.add(row)
            pending.extend(edges.get(row, ()))
    return seen


def neighborhood(study, key):
    records = [row for group in GROUPS for row in study[group]]
    picked = next((r for r in records if r["id"] == key), None)
    check(picked, f"Unknown ID {key}")
    refs = set(picked.get("evidence", []))
    return dict(
        record=picked,
        neighbors=[
            r for r in records if r["id"] in refs or key in r.get("evidence", [])
        ],
        links=[link for link in study["links"] if key in (link["from"], link["to"])],
    )


STATES = {
    "planned",
    "running",
    "failed",
    "ran",
    "inconclusive",
    "supported",
    "contradicted",
    "observed",
    "interrupted",
}


def paper_fields(doc):
    fields(doc, "title abstract", "authors sections limitations questions")
    for key in ("authors", "limitations", "questions"):
        check(doc[key] and all(map(text, doc[key])), f"Missing paper {key}")
    check(doc["sections"], "The paper needs sections")
    for section in doc["sections"]:
        fields(section, "title body")


def validate(p, root, *, release=False):
    fields(
        p,
        "id version question rights",
        "sources tests claims artifacts history links omissions",
        "paper parent",
    )
    check(p["version"] == "1.0", "Unsupported pack version")
    check(re.fullmatch(r"[\w.-]{1,100}", p["id"]), "Invalid research ID")
    check(all(map(text, p["omissions"])), "Expected a list of omission notes")
    if "parent" in p:
        fields(p["parent"], "id question sha256")
        check(re.fullmatch("[a-f0-9]{64}", p["parent"]["sha256"]), "Invalid parent pin")
    for h in p["history"]:
        fields(h, "event detail time")
    by_id = {}
    for group in GROUPS:
        for record in p[group]:
            check(isinstance(record, dict), f"Bad {group} record")
            name = record.get("id")
            check(
                isinstance(name, str)
                and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,62}", name),
                "Each record needs an alphanumeric ID, e.g. S1",
            )
            check(name not in by_id, f"Duplicate ID {name}")
            by_id[name] = group
    for s in p["sources"]:
        fields(s, "id title locator note", optional="url sha256")
        if "url" in s:
            check(text(s["url"]), "Expected a web URL or omit the key")
            url = urlsplit(s["url"])
            check(
                url.scheme in ("https", "http")
                and url.hostname
                and url.username is None
                and url.password is None
                and not re.search(r"[\s\\]", s["url"]),
                "Unsafe source URL",
            )
            _ = url.port
        if "sha256" in s:
            check(re.fullmatch("[a-f0-9]{64}", s["sha256"]), "Invalid source pin")
            saved = root / "private/sources" / s["id"]
            if saved.exists() or saved.is_symlink():
                check(
                    not saved.is_symlink() and digest(saved) == s["sha256"],
                    f"Private copy changed: {s['id']}",
                )
    files = set()
    for a in p["artifacts"]:
        fields(a, "id path description sha256")
        path = artifact_path(root, a["path"])
        check(a["path"].casefold() not in files, f"Duplicate artifact {path}")
        files.add(a["path"].casefold())
        check(a["sha256"] == digest(path), f"Changed artifact {a['id']}: {path}")
    for t in p["tests"]:
        fields(t, "id hypothesis method command status", "evidence", "result receipt")
        check(t["status"] in STATES, f"Unknown test state: {t['status']}")
        check(
            t["evidence"]
            and all(by_id.get(x) in ("sources", "artifacts") for x in t["evidence"]),
            f"Tests need source or artifact IDs: {t['id']}. For a prior test, cite its output artifact or original inputs. Use links to describe the relationship.",
        )
        if "result" in t:
            check(text(t["result"]), "A result must be nonempty text")
        if "receipt" in t:
            rec = t["receipt"]
            fields(rec, "python output", "inputs", "exit")
            check(
                type(rec.get("exit")) is int
                and by_id.get(rec["output"]) == "artifacts"
                and rec["output"] in t["evidence"]
                and rec["inputs"] + [rec["output"]] == t["evidence"],
                "Test receipt does not match the evidence",
            )
            if rec["exit"] != 0:
                check(
                    t["status"] == "failed", "A failed command can't establish a result"
                )
            else:
                check(
                    t["status"]
                    in {"ran", "observed", "inconclusive", "contradicted", "supported"},
                    "A successful receipt needs a completed run",
                )
        if release:
            check(
                t["status"] not in ("planned", "running", "ran")
                and text(t.get("result")),
                f"Unresolved test: {t['id']}",
            )
    uncertain = {t["id"] for t in p["tests"] if t["status"] == "inconclusive"}
    for c in p["claims"]:
        fields(c, "id text status limits", "evidence")
        check(
            c["evidence"]
            and all(
                by_id.get(x) in ("sources", "tests", "artifacts") for x in c["evidence"]
            ),
            f"Missing or invalid evidence for {c['id']}",
        )
        check(
            c["status"]
            in {
                "supported",
                "contradicted",
                "reported",
                "provisional",
                "inconclusive",
                "observed",
                "disputed",
            },
            f"Unknown claim state: {c['status']}",
        )
        if c["status"] in {"supported", "contradicted"}:
            check(
                not set(c["evidence"]).issubset(uncertain),
                "Only inconclusive evidence for a decisive claim",
            )
            check(
                not any(
                    t["id"] in c["evidence"]
                    and t["status"]
                    in {"failed", "interrupted", "running", "planned", "ran"}
                    for t in p["tests"]
                ),
                "A failed or unfinished test cannot decide a claim",
            )
    for link in p["links"]:
        fields(link, "from relation to note")
        check(
            link["from"] in by_id
            and link["to"] in by_id
            and link["from"] != link["to"],
            "Invalid relationship endpoints",
        )
    _check_replay(p, by_id)
    if "paper" in p:
        doc = p["paper"]
        paper_fields(doc)
        for refs in re.findall(
            r"\[([A-Za-z][\w-]*(?:,\s*[A-Za-z][\w-]*)*)\]", dump(doc)
        ):
            check(
                all(ref.strip() in by_id for ref in refs.split(",")),
                f"Unresolved citation [{refs}]",
            )
    if release:
        check(
            p.get("paper") and p["sources"] and p["claims"] and p["tests"],
            "Need a paper, sources, claims and tests before release",
        )
        check(p["history"], "Missing investigation history")
    return p
