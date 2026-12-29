"""A programme's shared bibliography and evidence graph, separate from path hypotheses."""

import hashlib
import re
from urllib.parse import quote, unquote, urlsplit

from .model import check, digest, dump, fields, read, text
from .workspace import atomic, find

RELATIONS = (
    "supports",
    "qualifies",
    "contradicts",
    "extends",
    "needs-review",
    "equivalent",
)
DOI = re.compile(r"10\.\d{4,9}/[^\s?#\\]+")
DOI_URL = re.compile(r"https?://(?:dx\.)?doi\.org(?::443)?/(?=10\.)", re.I)
OPENALEX = re.compile(r"W[1-9][0-9]*")
PIN = re.compile("[0-9a-f]{64}")
WORK = re.compile(r"W[1-9][0-9]*")
KEY = re.compile(r"K[1-9][0-9]*")


def fingerprint(span):
    return hashlib.sha256(" ".join(span.split()).encode()).hexdigest()


def clean_url(value):
    """Only public landing pages, never a proxy login or signed retrieval URL."""
    if not text(value) or re.search(r"[\s\\\x00-\x1f?#]", value):
        return False
    parsed = urlsplit(value)
    return (
        parsed.scheme == "https"
        and parsed.hostname
        and not parsed.username
        and not parsed.password
        and "@" not in parsed.netloc
        and parsed.port in (None, 443)
    )


def normal_doi(value):
    check(text(value), "Expected a DOI string")
    value = re.sub(r"^doi:\s*", "", value.strip(), flags=re.I)
    if prefix := DOI_URL.match(value):
        value = value[prefix.end() :]
    value = unquote(value).lower()
    check(
        text(value)
        and DOI.fullmatch(value)
        and not set(value.split("/")).intersection({".", ".."}),
        "Expected a DOI, without credentials or query string",
    )
    return value


def openalex_id(value):
    if isinstance(value, str):
        link = re.fullmatch(r"https://openalex\.org(?::443)?/([^/]+)/?", value, re.I)
        wid = (link[1] if link else value).upper()
        if OPENALEX.fullmatch(wid):
            return wid


def linked_id(w):
    """Check resolver links without rewriting previously released records."""
    url = w["url"]
    if DOI_URL.match(url):
        key, value = "doi", normal_doi(url)
    elif wid := openalex_id(url):
        key, value = "openalex", wid
    else:
        return {}
    check(
        w.get(key, value) == value,
        f"{w.get('id', 'Work')} {key} conflicts with the landing page",
    )
    return {key: value}


def new():
    return dict(version="literature-1", works=[], citations=[], claims=[], links=[])


def validate(data, *, public=False):
    fields(data, "version", "works citations claims links")
    check(data["version"] == "literature-1", "Unknown library version")
    known = {}
    unique = set()
    for w in data["works"]:
        fields(
            w,
            "id title",
            "",
            "year url doi openalex sha256 pdf_url"
            + ("" if public else " references reviewed online_review"),
        )
        k = w["id"]
        check(WORK.fullmatch(k) and k not in known, "Invalid or duplicate work ID")
        known[k] = w
        if "url" in w:
            check(
                clean_url(w["url"]), "Use a public HTTPS landing page without a query"
            )
            # Keep unrelated records accessible in older working libraries.
            if public:
                linked_id(w)
        if "doi" in w:
            check(normal_doi(w["doi"]) == w["doi"], "Expected a normalized DOI")
        if "openalex" in w:
            check(
                text(w["openalex"]) and OPENALEX.fullmatch(w["openalex"]),
                "Expected an OpenAlex work identifier",
            )
        if "year" in w:
            check(type(w["year"]) is int and 1 <= w["year"] <= 9999, "Invalid year")
        if "sha256" in w:
            check(
                text(w["sha256"]) and PIN.fullmatch(w["sha256"]),
                "Invalid document fingerprint",
            )
        if "pdf_url" in w:
            from .evidence import check_public_url

            check("sha256" in w, "A PDF link needs a pinned revision")
            check_public_url(w["pdf_url"])
        if "reviewed" in w:
            check("sha256" in w and text(w["reviewed"]), "Missing reading scope")
        if "online_review" in w:
            check(
                "url" in w and text(w["online_review"]), "Missing online reading scope"
            )
        if "references" in w:
            check(
                isinstance(w["references"], list)
                and all(
                    text(v) and (OPENALEX.fullmatch(v) or DOI.fullmatch(v))
                    for v in w["references"]
                ),
                "Bad citation list",
            )
        for field in ("doi", "openalex", "sha256"):
            if field in w:
                key = (field, w[field])
                check(key not in unique, "Duplicate work identity or identical PDF")
                unique.add(key)
    claims = {}
    for c in data["claims"]:
        fields(
            c,
            "id work text scope locator span_sha256 source_sha256",
            optional="page offset length",
        )
        check(
            KEY.fullmatch(c["id"]) and c["id"] not in claims,
            "Invalid or duplicate claim ID",
        )
        check(
            PIN.fullmatch(c["span_sha256"])
            and PIN.fullmatch(c["source_sha256"])
            and known.get(c["work"], {}).get("sha256") == c["source_sha256"],
            "Claim has no matching document revision",
        )
        check(
            type(c.get("page")) is int and c["page"] >= 1,
            "Expected a one-based PDF page",
        )
        if "offset" in c or "length" in c:
            check(
                type(c.get("offset")) is int
                and c["offset"] >= 0
                and type(c.get("length")) is int
                and 16 <= c["length"] <= 600,
                "Invalid evidence range",
            )
        claims[c["id"]] = c
    for key, index in (("links", claims), ("citations", known)):
        seen = set()
        for edge in data[key]:
            fields(edge, "from to relation note" if key == "links" else "from to")
            a, b = edge["from"], edge["to"]
            check(a != b and a in index and b in index, "Self link or missing endpoint")
            if key == "links":
                check(edge["relation"] in RELATIONS, "Unknown relation")
            pin = (a, b, edge.get("relation"))
            check(pin not in seen, "Duplicate relationship")
            seen.add(pin)
    return data


def load(root):
    path = root / "private/library.json"
    check(
        not path.is_symlink() and not (root / "private").is_symlink(),
        "Unsafe private library path",
    )
    return validate(read(path)) if path.exists() else new()


def shareable_fields(data):
    # Omit private reading notes, lookup history, excerpts and unresolved external IDs.
    return dict(
        data,
        works=[
            {
                k: v
                for k, v in w.items()
                if k not in ("reviewed", "references", "online_review")
            }
            for w in data["works"]
        ],
    )


def public_view(data):
    return validate(shareable_fields(validate(data)), public=True)


def incoming(row):
    check(isinstance(row, dict) and text(row.get("title")), "A work needs a title")
    w = {"title": " ".join(row["title"].split())}
    if "doi" in row:
        w["doi"] = normal_doi(row["doi"])
    if "openalex" in row:
        w["openalex"] = openalex_id(row["openalex"])
        check(w["openalex"], "Expected an OpenAlex ID")
    if "year" in row:
        w["year"] = row["year"]
    if clean_url(row.get("url")):
        w["url"] = row["url"]
        w.update(linked_id(w))
    elif "doi" in w:
        w["url"] = "https://doi.org/" + quote(w["doi"], safe="/:();")
    elif "openalex" in w:
        w["url"] = "https://openalex.org/" + w["openalex"]
    if "references" in row:
        check(isinstance(row["references"], list), "References must be a list")
        w["references"] = sorted(
            {openalex_id(v) or normal_doi(v) for v in row["references"]}
        )
    return w


def add(data, records):
    """A stable identifier beats a title match. Never conflate different revisions."""
    result = []
    works = data["works"]
    # Older records may only have a resolver URL. Derive a matching key
    # without changing unrelated works or trusting conflicting identifiers.
    inferred = {}
    for old in works:
        if "url" in old:
            try:
                inferred[old["id"]] = linked_id(old)
            except ValueError:
                continue

    def matches_id(old, new):
        extra = inferred.get(old["id"], {})
        return any(
            k in new and new[k] == old.get(k, extra.get(k)) for k in ("doi", "openalex")
        )

    seq = max((int(w["id"][1:]) for w in works), default=0)
    for record in records:
        w = incoming(record)
        matches = [
            old
            for old in works
            if matches_id(old, w)
            or ("url" in w and w["url"] == old.get("url"))
            or (
                w["title"] == old["title"]
                and w.get("year") == old.get("year")
                and not any(k in w or k in old for k in ("doi", "openalex", "url"))
            )
        ]
        check(
            len(matches) <= 1,
            "Conflicting bibliographic identifiers. Review versions first.",
        )
        if matches:
            target = matches[0]
            if "url" in target:
                linked_id(target)
            if not matches_id(target, w):
                check(
                    w["title"].casefold() == target["title"].casefold()
                    and (
                        "year" not in w
                        or "year" not in target
                        or w["year"] == target["year"]
                    ),
                    "Ambiguous landing page. Use distinct publication links or stable IDs.",
                )
            for k in ("doi", "openalex"):
                if k in w:
                    check(
                        w[k] == target.get(k, w[k]),
                        "Identifier conflict. Review the publication version.",
                    )
            if "references" in w:
                target["references"] = sorted(
                    set(target.get("references", [])) | set(w["references"])
                )
            for k, v in w.items():
                target.setdefault(k, v)
            if "url" in target:
                linked_id(target)
        else:
            seq += 1
            target = dict(w, id=f"W{seq}")
            works.append(target)
        result.append(target["id"])
    by_id = {w[k]: w["id"] for w in works for k in ("doi", "openalex") if k in w}
    for w in works:
        for ref in w.get("references", []):
            if ref in by_id and w["id"] != by_id[ref]:
                cite(data, w["id"], by_id[ref])
    validate(data)
    return result


def cite(data, source, target):
    edge = {"from": source, "to": target}
    if edge not in data["citations"]:
        data["citations"].append(edge)


def copies(root):
    folder = root / "private/library-pdfs"
    check(not folder.is_symlink(), "Unsafe library folder")
    return folder


def local(root, w, *, verify=False):
    if "sha256" not in w:
        return None
    path = copies(root) / (w["sha256"] + ".pdf")
    check(not path.is_symlink(), "Unsafe PDF path")
    if not path.is_file():
        return None
    if verify:
        check(
            digest(path) == w["sha256"],
            "Private PDF changed. Reacquire the pinned revision.",
        )
    return path


def view(root, p, studies, data):
    mapped = {c["work"] for c in data["claims"]}
    rows = []
    for w in data["works"]:
        available = root is not None and local(root, w) is not None
        status = (
            "mapped"
            if w["id"] in mapped
            else "read"
            if w.get("reviewed")
            else "read online"
            if w.get("online_review")
            else "saved"
            if available
            else "indexed"
        )
        paths = [
            key
            for key, study in studies.items()
            if any(
                (w.get("sha256") and w["sha256"] == s.get("sha256"))
                or (
                    w.get("url")
                    and w["url"] == s.get("url")
                    and not (
                        w.get("sha256")
                        and s.get("sha256")
                        and w["sha256"] != s["sha256"]
                    )
                )
                for s in study["sources"]
            )
        ]
        if paths and status == "indexed":
            status = "cited"
        brief = {k: v for k, v in w.items() if k != "references"}
        rows.append(dict(brief, status=status, paths=paths, available=available))
    return dict(data, interest=p["interest"], works=rows)


def claim_groups(data):
    """Weakly connected components of the claim graph. Never add implicit links."""
    neighbors = {c["id"]: set() for c in data["claims"]}
    for edge in data["links"]:
        a, b = edge["from"], edge["to"]
        neighbors[a].add(b)
        neighbors[b].add(a)
    roots = []
    seen = set()
    isolated = []
    for key, adjacent in neighbors.items():
        if not adjacent:
            isolated.append(key)
        if key in seen:
            continue
        roots.append(key)
        pending = [key]
        while pending:
            node = pending.pop()
            if node not in seen:
                seen.add(node)
                pending.extend(neighbors[node] - seen)
    return dict(
        count=len(roots),
        examples=roots[:10],
        isolated_count=len(isolated),
        isolated_examples=isolated[:10],
    )


def overview(root, data):
    from . import evidence, onboarding

    cfg = onboarding.load(root)
    pinned = {w.get("sha256") for w in data["works"]}
    orphaned = sorted(
        x.name for x in copies(root).glob("*.pdf") if x.stem not in pinned
    )
    return dict(
        works=len(data["works"]),
        citations=len(data["citations"]),
        local_pdfs=sum(local(root, w) is not None for w in data["works"]),
        mapped=len({c["work"] for c in data["claims"]}),
        claims=len(data["claims"]),
        allowance=evidence.allowance(root, cfg) if cfg else None,
        links=len(data["links"]),
        reader="library.html",
        **(
            {
                "unregistered_pdfs": orphaned,
                "recovery": "Inspect private/library-pdfs and reattach a matching file to its work.",
            }
            if orphaned
            else {}
        ),
    )


def render(root, p, studies, data):
    from . import atlas

    atomic(root / "library.html", atlas.render(view(root, p, studies, data)))


def explore(data, key=None, query=None):
    if key:
        kind, edges = (
            ("works", "citations") if key.startswith("W") else ("claims", "links")
        )
        record = find(data[kind], key)
        links = [x for x in data[edges] if key in (x["from"], x["to"])]
        ids = {e[k] for e in links for k in ("from", "to")} - {key}
        related = [x for x in data[kind] if x["id"] in ids]
        anchors = (
            [x for x in data["claims"] if x["work"] == key]
            if kind == "works"
            else [find(data["works"], record["work"])]
        )
        return dict(record=record, neighbors=related, links=links, evidence=anchors)
    if query:
        q = query.casefold()
        return {
            k: [item for item in data[k] if q in dump(item).casefold()]
            for k in ("works", "claims", "links")
        }
    return data
