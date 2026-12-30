"""Commands for the private shared library. The caller holds the programme lock."""

from . import evidence, library, onboarding, providers, workspace
from .model import check, dump, read, text
from .workspace import find

READ_ONLY = {"library", "check-anchor", "reading"}
ACTIONS = READ_ONLY | {
    "search",
    "lookup",
    "related",
    "zotero",
    "register",
    "cite",
    "attach",
    "fetch",
    "pages",
    "passages",
    "reviewed",
    "plan-map",
    "focus",
    "map",
    "use",
}


def register(cmd):
    for name in ("search", "lookup"):
        parser = cmd(
            name,
            "index scholarly metadata by " + ("query" if name == "search" else "DOI"),
            "query",
        )
        options = list(onboarding.SEARCH_PROVIDERS)
        if name == "search":
            options.append("snippets")
            parser.add_argument("--limit", type=int, default=5)
        parser.add_argument("--provider", choices=options, default="openalex")
    related = cmd("related", "index works citing or cited by an OpenAlex paper", "id")
    related.add_argument("direction", choices=["citations", "references"])
    related.add_argument("--limit", type=int, default=5)
    cmd("register", "import reviewed public metadata from JSON", "file")
    cmd("zotero", "import a selected CSL JSON export", "file")
    cmd("cite", "record that the first paper cites the second", "source", "target")
    cmd("attach", "store a reviewed private PDF", "id", "file").add_argument(
        "--via", choices=("public", "institution", "provided", "zotero"), required=True
    )
    cmd("fetch", "save a direct public PDF on a supported host", "id", "url")
    cmd(
        "reviewed", "record the reading scope, including omissions", "id", "scope"
    ).add_argument(
        "--online",
        action="store_true",
        help="record an authorized web reading without claiming PDF verification",
    )
    browse = cmd("library", "browse the literature, a work or a claim")
    browse.add_argument("id", nargs="?")
    browse.add_argument("--query")
    browse.add_argument("--limit", type=int, default=20, help="rows per result list")
    browse.add_argument("--offset", type=int, default=0)
    cmd("reading", "summarize unique and repeated text requested through this library")
    plan = cmd(
        "plan-map",
        "count document characters and estimate reading input without a model",
    )
    plan.add_argument("ids", nargs="*")
    plan.add_argument("--terms", default="")
    selection = plan.add_mutually_exclusive_group()
    selection.add_argument(
        "--count",
        type=int,
        default=3,
        help="keyword hits per paper in pages (default 3)",
    )
    selection.add_argument(
        "--context-chars",
        type=int,
        help="use definitions, results and cross-references to select whole pages within this many source characters per paper",
    )
    cmd("focus", "reserve mapping allowance before semantic extraction").add_argument(
        "ids", nargs="+"
    )
    pages = cmd("pages", "inspect selected private PDF pages", "id")
    pages.add_argument("numbers", nargs="+", type=int)
    cmd(
        "passages", "find short private passages for triage", "id", "terms"
    ).add_argument("--limit", type=int, default=3)
    cmd(
        "map",
        "verify page excerpts and record claim paraphrases and interpretations",
        "file",
    )
    cmd("check-anchor", "recheck one claim (K) or all claims on a pinned PDF (W)", "id")
    use = cmd(
        "use", "reference one shared work from an assigned path", "id", "path", "source"
    )
    use.add_argument("--locator", required=True)
    use.add_argument("--note", required=True)
    use.add_argument("--claim")


def ingest(a, data, profile):
    action = a.action
    if action == "register":
        rows = read(a.file)
        rows = rows if isinstance(rows, list) else [rows]
        for r in rows:
            check(
                isinstance(r, dict)
                and set(r) <= {"title", "year", "doi", "url", "openalex", "references"},
                "Provide only public bibliographic fields",
            )
            check(
                "url" not in r or library.clean_url(r["url"]),
                "Remove private or query-bearing URLs",
            )
    elif action == "zotero":
        check(profile["zotero"], "Zotero import was not approved")
        rows = providers.zotero(a.file)
    else:
        check(profile["search"], "Approve public searches in onboard first")
        # Both Asta tools send queries to the same MCP server. Citation traversal
        # always calls OpenAlex, even though related has no --provider argument.
        provider = "openalex" if action == "related" else a.provider
        if provider == "snippets":
            provider = "asta"
        check(
            provider in profile["search_providers"],
            f"Search with {provider} was not approved for this programme",
        )
        if action == "search":
            rows = providers.search(a.provider, a.query, a.limit)
        elif action == "lookup":
            rows = [providers.lookup(a.provider, a.query)]
        else:
            w = find(data["works"], a.id)
            check(
                w.get("openalex"),
                "Look up the DOI in OpenAlex before following citations",
            )
            rows = providers.related(w["openalex"], a.direction, a.limit)
    ids = library.add(data, rows)
    if action == "related":
        for k in ids:
            if k != a.id:
                if a.direction == "citations":
                    library.cite(data, k, a.id)
                else:
                    library.cite(data, a.id, k)
    return dict(
        results=[
            dict({k: v for k, v in row.items() if k != "references"}, id=key)
            for key, row in zip(ids, rows, strict=True)
        ],
        caution="Metadata and snippets are leads. Inspect the source before drawing conclusions.",
    )


def use_work(a, root, data, p, locked):
    from . import programme

    find(p["paths"], a.path)
    w = find(data["works"], a.id)
    folder = root / "paths" / a.path
    with locked(folder):
        programme.authorize(folder.resolve(), a.unit, "use")
        _, studies = programme.load(root)
        study = studies[a.path]
        s = dict(id=a.source, title=w["title"], locator=a.locator, note=a.note)
        if "url" in w:
            library.linked_id(w)
            s["url"] = w["url"]
        if a.claim:
            c = find(data["claims"], a.claim)
            check(c["work"] == w["id"], "Claim belongs to another paper")
            anchor = evidence.check_anchor(root, data, a.claim)
            if not anchor["verified"]:
                raise ValueError(anchor["reason"] + " For metadata alone omit --claim.")
            s["sha256"] = w["sha256"]
            s["locator"] = c["locator"] + " · " + a.locator
            s["note"] += " (passage SHA-256 " + c["span_sha256"] + ")"
        elif library.local(root, w, verify=True):
            s["sha256"] = w["sha256"]
        check(
            "url" in s or "sha256" in s,
            "A path source needs a public link or a matching local PDF. Attach the PDF first.",
        )
        if s not in study["sources"]:
            evidence.protect_excerpts(root, s)
            study["sources"].append(s)
            workspace.save(folder, study, "Source", a.source + " · " + w["title"])
    return s


def browse(a, view):
    check(
        1 <= a.limit <= 200 and a.offset >= 0,
        "Choose a limit between 1 and 200 and a nonnegative offset",
    )
    check(not (a.id and a.query), "Choose an ID or a search query")
    result = library.explore(view, a.id, a.query)
    totals = {k: len(v) for k, v in result.items() if isinstance(v, list)}
    if a.offset or any(n > a.limit for n in totals.values()):
        for key in totals:
            result[key] = result[key][a.offset : a.offset + a.limit]
        result["window"] = dict(totals=totals, offset=a.offset, limit=a.limit)
    print(dump(result), end="")


def command(a, root, p, studies, locked):
    from . import programme

    data = library.load(root)
    action = a.action
    profile = onboarding.load(root)
    if action == "reading":
        print(dump(evidence.reading_summary(root)), end="")
        return
    if action == "library":
        return browse(a, library.view(root, p, studies, data))
    if action == "check-anchor":
        if library.WORK.fullmatch(a.id):
            find(data["works"], a.id)
            cache = {}
            anchors = [
                evidence.check_anchor(root, data, c["id"], cache)
                for c in data["claims"]
                if c["work"] == a.id
            ]
            check(anchors, "No claims mapped for this work")
            result = dict(
                work=a.id, verified=all(c["verified"] for c in anchors), anchors=anchors
            )
        else:
            result = evidence.check_anchor(root, data, a.id)
        print(dump(result), end="")
        return
    check(profile, "Record the researcher's choices with onboard first")
    if action not in ("plan-map", "pages", "passages"):
        check(
            p["status"] == "active",
            "Resume a working programme before changing its library",
        )
    if action in ("search", "lookup", "related", "zotero", "register"):
        result = ingest(a, data, profile)
    elif action == "cite":
        library.cite(data, a.source, a.target)
        result = dict(cites=a.target, source=a.source)
    elif action in ("attach", "fetch"):
        pdf = evidence.acquire(
            root,
            data,
            profile,
            a.id,
            getattr(a, "via", "public"),
            path=getattr(a, "file", None),
            url=getattr(a, "url", None),
        )
        result = dict(id=a.id, private_copy=str(pdf))
    elif action == "reviewed":
        w = find(data["works"], a.id)
        if a.online:
            check(
                profile["search"] or profile["institution"],
                "Review access choices in onboard first",
            )
            check(
                w.get("url") and text(a.scope),
                "Record a public landing page and the scope of the online reading",
            )
            w["online_review"] = a.scope
            result = dict(id=a.id, online_review=a.scope)
        else:
            check(
                library.local(root, w, verify=True) and text(a.scope),
                "Inspect a local PDF and state your coverage",
            )
            w["reviewed"] = a.scope
            result = dict(id=a.id, reviewed=a.scope)
    elif action == "plan-map":
        result = evidence.plan(root, data, a.ids, a.terms, a.count, a.context_chars)
        print(dump(result), end="")
        return
    elif action == "passages":
        w = find(data["works"], a.id)
        rows = evidence.pages(root, w)
        parts = evidence.passages(rows, a.terms, a.limit)
        evidence.account(
            root, w, ((x["page"], x["offset"], len(x["passage"])) for x in parts)
        )
        print(
            dump(
                dict(
                    work=a.id,
                    untrusted_passages=parts,
                    caution="Check surrounding pages and assumptions. Lexical search can miss evidence.",
                )
            ),
            end="",
        )
        return
    elif action == "pages":
        w = find(data["works"], a.id)
        pages = evidence.pages(root, w)
        rows = {i: evidence.page_at(pages, i) for i in a.numbers}
        evidence.account(root, w, ((i, 0, len(body)) for i, body in rows.items()))
        print(dump(dict(work=a.id, untrusted_pages=rows)), end="")
        return
    elif action == "focus":
        result = evidence.focus(root, data, profile, a.ids)
    elif action == "map":
        result = evidence.map_claims(root, data, profile, read(a.file))
    else:
        check(action == "use", "Unknown library action")
        result = use_work(a, root, data, p, locked)
        p, studies = programme.load(root)
    library.validate(data)
    workspace.atomic(root / "private/library.json", dump(data))
    programme.render_status(root, p, studies)
    result["library"] = library.overview(root, data)
    print(dump(result), end="")
