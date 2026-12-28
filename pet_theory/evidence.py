"""Read local PDFs once. Keep evidence text private and release only its location and digest."""

from hashlib import sha256
import os
import re
import shutil
import subprocess
import tempfile
from urllib import request
from urllib.parse import urlsplit

from . import library
from .model import check, digest, dump, fields, read
from .workspace import atomic, find

MAX_PDF = 64 * 1024 * 1024
MAX_TEXT = 32 * 1024 * 1024


class Direct(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_public_url(url):
    check(library.text(url), "Expected a public PDF link")
    parsed = urlsplit(url)
    check(
        library.clean_url(url)
        and parsed.hostname
        in (
            "arxiv.org",
            "www.arxiv.org",
            "export.arxiv.org",
            "www.aanda.org",
            "journals.plos.org",
            "www.jmlr.org",
            "jmlr.org",
            "aclanthology.org",
            "proceedings.mlr.press",
            "papers.nips.cc",
            "openaccess.thecvf.com",
        )
        and (parsed.path.startswith("/pdf/") or parsed.path.endswith(".pdf")),
        "Use a reviewed direct public PDF on a supported host. Otherwise use your browser and attach the file.",
    )


def public_pdf(url):
    check_public_url(url)
    try:
        # No proxy credentials, authorization headers, cookies, or implicit redirects.
        opener = request.build_opener(request.ProxyHandler({}), Direct())
        with opener.open(url, timeout=25) as response:
            check(response.status == 200, "No complete public document")
            return response.read(MAX_PDF + 1)
    except OSError:
        raise ValueError(
            "No direct PDF. Inspect the publisher landing page in your browser."
        ) from None


def acquire(root, data, cfg, work, via, *, path=None, url=None):
    check(cfg.get("downloads"), "Enable private PDF copies through onboard first")
    if via in ("institution", "zotero"):
        check(cfg.get(via), f"{via} access has not been enabled")
    w = find(data["works"], work)
    known = library.local(root, w, verify=True)
    if known and url:
        return known
    folder = library.copies(root)
    folder.mkdir(exist_ok=True, mode=0o700)
    if not known and not path:
        check(
            sum(1 for _ in folder.glob("*.pdf")) < cfg["max_pdfs"],
            "Private PDF allowance reached",
        )
    if path:
        check(
            path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_PDF,
            "Select a regular PDF up to 64 MiB",
        )
        with path.open("rb") as f:
            blob = f.read(MAX_PDF + 1)
    else:
        check(
            cfg["search"] and via == "public",
            "Public retrieval requires search and download permission",
        )
        blob = public_pdf(url)
    check(
        len(blob) <= MAX_PDF and blob.startswith(b"%PDF-") and b"%%EOF" in blob[-4096:],
        "Expected a complete PDF up to 64 MiB. Check for a login page.",
    )
    h = sha256(blob).hexdigest()
    check(
        w.get("sha256", h) == h,
        "Revision changed. Register it separately before comparing results.",
    )
    check(
        not any(
            other["id"] != work and other.get("sha256") == h for other in data["works"]
        ),
        "Already registered under another work. Reuse its ID.",
    )
    target = folder / (h + ".pdf")
    check(not target.is_symlink(), "Unsafe PDF path")
    if target.exists():
        check(digest(target) == h, "Existing file changed")
    else:
        check(
            sum(1 for _ in folder.glob("*.pdf")) < cfg["max_pdfs"],
            "Private PDF allowance reached",
        )
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name, target)
    w["sha256"] = h
    if url:
        w["pdf_url"] = url
    return target


def pages(root, w):
    pdf = library.local(root, w, verify=True)
    check(pdf, "Attach the exact PDF first. A DOI or a link alone is not full text.")
    cache = pdf.with_suffix(".txt")
    check(not cache.is_symlink(), "Invalid extraction cache")
    # Keep a local checksum so a stale or damaged cache is never used as evidence.
    seal = cache.with_suffix(".checksum")
    check(not seal.is_symlink(), "Invalid cache record")
    if cache.is_file() and seal.is_file() and digest(cache) == seal.read_text().strip():
        content = cache.read_text(encoding="utf-8")
    else:
        exe = shutil.which("pdftotext")
        check(exe, "Install Poppler pdftotext to extract and verify PDF passages")
        try:
            with tempfile.TemporaryFile(dir=pdf.parent) as tmp:
                r = subprocess.run(
                    [exe, "-layout", "-enc", "UTF-8", str(pdf), "-"],
                    stdout=tmp,
                    stderr=subprocess.DEVNULL,
                    timeout=45,
                    check=False,
                )
                check(
                    r.returncode == 0 and tmp.tell() <= MAX_TEXT,
                    "PDF inaccessible or text exceeds 32 MiB",
                )
                tmp.seek(0)
                content = tmp.read().decode("utf-8")
        except subprocess.TimeoutExpired:
            raise ValueError("PDF extraction timed out") from None
        check(content.strip(), "No readable text. This document may need OCR.")
        atomic(cache, content)
        atomic(seal, digest(cache))
    return [" ".join(page.split()) for page in content.rstrip("\f").split("\f")]


def page_at(pages, number):
    check(
        type(number) is int and 1 <= number <= len(pages), "Page outside the document"
    )
    return pages[number - 1]


def rank_pages(rows, terms, count):
    """Cheap deterministic triage. Prefer hits for several distinct search terms."""
    keys = set(re.findall(r"[\w-]+", terms.casefold()))
    scored = []
    for number, body in enumerate(rows, 1):
        words = body.casefold()
        counts = [words.count(key) for key in keys]
        if keys and not any(counts):
            continue
        if body:
            scored.append(
                (sum(c > 0 for c in counts), sum(min(c, 5) for c in counts), -number)
            )
    return sorted(-v[-1] for v in sorted(scored, reverse=True)[:count])


def passages(rows, terms, limit):
    """Prefer diverse hits. Never use overlapping windows as independent evidence."""
    check(1 <= limit <= 20, "Choose between 1 and 20 passages")
    keys = sorted(set(re.findall(r"[\w-]+", terms.casefold())))
    check(keys and len(keys) <= 24, "Choose 1–24 search terms")
    hits = []
    for number, body in enumerate(rows, 1):
        windows = {}
        for key in keys:
            for hit in re.finditer(re.escape(key), body, flags=re.I):
                group = hit.start() // 480
                center, found = windows.setdefault(group, (hit.start(), set()))
                found.add(key)
        for center, found in windows.values():
            hits.append((-len(found), number, center))
    result = []
    for _, number, center in sorted(hits):
        start = max(0, center - 320)
        if any(x["page"] == number and abs(x["offset"] - start) < 800 for x in result):
            continue
        result.append(
            dict(
                page=number, offset=start, passage=rows[number - 1][start : start + 800]
            )
        )
        if len(result) == limit:
            break
    return result


def reading(root):
    path = root / "private/reading.json"
    check(not path.is_symlink(), "Invalid reading record")
    return read(path) if path.exists() else {}


def account(root, w, excerpts):
    """Track returned ranges, never the text or the query. Caller holds the lock."""
    usage = reading(root)
    record = usage.setdefault(w["id"], dict(sha256=w["sha256"], returned=0, pages={}))
    check(
        record["sha256"] == w["sha256"],
        "Reading record belongs to a different revision",
    )
    for page, start, size in excerpts:
        if not size:
            continue
        record["returned"] += size
        key = str(page)
        ranges = record["pages"].get(key, [])
        merged = []
        for a, b in sorted([*ranges, [start, start + size]]):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        record["pages"][key] = merged
    atomic(root / "private/reading.json", dump(usage))


def reading_summary(root):
    results = []
    for key, record in reading(root).items():
        unique = sum(
            end - start for ranges in record["pages"].values() for start, end in ranges
        )
        results.append(
            dict(
                work=key,
                pages_touched=len(record["pages"]),
                returned_chars=record["returned"],
                unique_chars=unique,
                repeated_chars=record["returned"] - unique,
            )
        )
    return dict(
        papers=results,
        **{
            k: sum(r[k] for r in results)
            for k in ("returned_chars", "unique_chars", "repeated_chars")
        },
        scope="Only text requested through pages and passages. Repetition can be useful for review. These counts do not measure host tokens, attention or cost.",
    )


def plan(root, data, ids, terms, count):
    check(1 <= count <= 100, "Choose between 1 and 100 pages per paper")
    works = (
        [find(data["works"], k) for k in dict.fromkeys(ids)]
        if ids
        else [w for w in data["works"] if library.local(root, w)]
    )
    check(works, "No local PDFs to estimate")
    summary = []
    usage = reading(root)
    for w in works:
        rows = pages(root, w)
        chosen = rank_pages(rows, terms, count)
        prior = usage.get(w["id"], {}).get("pages", {})
        mapped = [c for c in data["claims"] if c["work"] == w["id"]]
        summary.append(
            dict(
                work=w["id"],
                pages=len(rows),
                full_chars=sum(map(len, rows)),
                selected=chosen,
                selected_chars=sum(len(page_at(rows, n)) for n in chosen),
                selected_already_returned_chars=sum(
                    end - start for n in chosen for start, end in prior.get(str(n), [])
                ),
                existing_claims=len(mapped),
                mapped_pages_outside_selection=sorted(
                    {c["page"] for c in mapped} - set(chosen)
                ),
            )
        )
    full = sum(x["full_chars"] for x in summary)
    selected = sum(x["selected_chars"] for x in summary)
    return dict(
        papers=summary,
        full_chars=full,
        selected_chars=selected,
        rough_english_input_tokens=dict(
            full_text=(full + 3) // 4, selected_text=(selected + 3) // 4
        ),
        caveat="One read at about four characters per token. Excludes tools, model output, repeated input, cross-checks and retries. No model was run. Search misses matter.",
    )


def reserved(root):
    path = root / "private/focus.json"
    check(not path.is_symlink(), "Invalid focus record")
    return read(path) if path.exists() else []


def allowance(root, cfg):
    current = reserved(root)
    return dict(
        mapping=cfg["mapping"],
        reserved=current,
        remaining_papers=max(0, cfg["max_papers"] - len(current)),
        remaining_pdfs=max(
            0, cfg["max_pdfs"] - sum(1 for _ in library.copies(root).glob("*.pdf"))
        ),
    )


def focus(root, data, cfg, ids):
    check(
        cfg["mapping"] != "essential", "Deep reading requires explicit mapping opt-in"
    )
    current = reserved(root)
    result = list(dict.fromkeys([*current, *ids]))
    check(len(result) <= cfg["max_papers"], "Mapping allowance reached")
    for k in ids:
        check(
            library.local(root, find(data["works"], k), verify=True),
            "Obtain the PDF before reserving it",
        )
    atomic(root / "private/focus.json", dump(result))
    return dict(reserved=result, remaining=cfg["max_papers"] - len(result))


def protect_excerpts(root, records, extra=()):
    """Catch verbatim reuse of known private passages in portable record fields."""

    def strings(obj):
        if isinstance(obj, dict):
            for value in obj.values():
                yield from strings(value)
        elif isinstance(obj, list):
            for value in obj:
                yield from strings(value)
        elif isinstance(obj, str):
            yield " ".join(obj.split()).casefold()

    folder = root / "private"
    check(not folder.is_symlink(), "Invalid private folder")
    quotes = set(extra)
    data = library.load(root)
    works = {w["id"]: w for w in data["works"]}
    cache = {}
    for c in sorted(data["claims"], key=lambda row: row["work"]):
        path = folder / ("passage-" + c["id"] + ".txt")
        check(not path.is_symlink(), "Invalid passage path")
        if path.is_file():
            value = path.read_text(encoding="utf-8")
            check(
                library.fingerprint(value) == c["span_sha256"],
                "Private excerpt changed",
            )
            quotes.add(value)
        elif "offset" in c and library.local(root, works[c["work"]]):
            check_anchor(root, data, c["id"], cache)
            page = page_at(cache[c["work"]], c["page"])
            quotes.add(page[c["offset"] : c["offset"] + c["length"]])
    if quotes:
        haystack = "\0".join(strings(records))
        for value in quotes:
            quote = " ".join(value.split()).casefold()
            check(
                quote and quote not in haystack,
                "Private excerpt in a portable field. Paraphrase the evidence.",
            )


def map_claims(root, data, cfg, batch):
    """Check verbatim evidence locally. Leave semantic interpretation to reviewers."""
    check(
        cfg["mapping"] != "essential", "Deep reading requires explicit mapping opt-in"
    )
    fields(batch, "", "claims links")
    check(batch["claims"] or batch["links"], "Supply claims or relations")
    approved = reserved(root)
    check(
        len(approved) <= cfg["max_papers"],
        "Reconcile mapping allowance with earlier reservations",
    )
    cache = {}
    for c in batch["claims"]:
        fields(c, "id work text scope quote", optional="page locator")
        check("locator" not in c or library.text(c["locator"]), "Invalid locator")
        w = find(data["works"], c["work"])
        check(w["id"] in approved, "Reserve the paper with focus before mapping it")
        if w["id"] not in cache:
            cache[w["id"]] = pages(root, w)
        body = page_at(cache[w["id"]], c.get("page"))
        quote = " ".join(c["quote"].split())
        check(
            16 <= len(quote) <= 600 and quote in body,
            "Evidence must match 16–600 characters on the specified PDF page",
        )
        check(
            all(
                quote.casefold() not in " ".join(c.get(k, "").split()).casefold()
                for k in ("text", "scope", "locator")
            ),
            "Keep the private excerpt out of the claim paraphrase",
        )
        item = {k: c[k] for k in ("id", "work", "text", "scope", "page")}
        page_label = f"PDF p. {c['page']}"
        detail = re.sub(
            rf"^{re.escape(page_label)}(?!\d)[\s·,:-]*",
            "",
            c.get("locator", "").strip(),
            flags=re.I,
        )
        item.update(
            locator=page_label + (" · " + detail if detail else ""),
            span_sha256=library.fingerprint(quote),
            offset=body.index(quote),
            length=len(quote),
            source_sha256=w["sha256"],
        )
        # A previous receipt without a range may be upgraded only on an exact replay.
        for old in data["claims"]:
            if old == {k: v for k, v in item.items() if k not in ("offset", "length")}:
                old.update(item)
        if item not in data["claims"]:
            data["claims"].append(item)
    for edge in batch["links"]:
        if edge not in data["links"]:
            fields(edge, "from to relation note")
            for key in ("from", "to"):
                c = find(data["claims"], edge[key])
                check(
                    c["work"] in approved,
                    "Reserve both papers before comparing their claims",
                )
                if not any(row["id"] == c["id"] for row in batch["claims"]):
                    check(
                        check_anchor(root, data, c["id"], cache)["verified"],
                        "Recheck the passage before comparing claims",
                    )
            data["links"].append(edge)
    library.validate(data)
    protect_excerpts(
        root, library.public_view(data), (c["quote"] for c in batch["claims"])
    )
    # A receipt is private. The public dataset contains only the span digest and page.
    for c in batch["claims"]:
        path = root / "private" / ("passage-" + c["id"] + ".txt")
        atomic(path, " ".join(c["quote"].split()))
    return dict(claims=len(data["claims"]), links=len(data["links"]))


def check_anchor(root, data, key, cache=None):
    c = find(data["claims"], key)
    w = find(data["works"], c["work"])
    span = root / "private" / ("passage-" + key + ".txt")
    check(not span.is_symlink(), "Invalid evidence path")
    if library.local(root, w) and ("offset" in c or span.is_file()):
        if cache is None:
            cache = {}
        if w["id"] not in cache:
            cache.clear()
            cache[w["id"]] = pages(root, w)
        page = page_at(cache[w["id"]], c["page"])
        if "offset" in c:
            check(
                c["offset"] + c["length"] <= len(page),
                "Evidence range exceeds the cited page",
            )
            value = page[c["offset"] : c["offset"] + c["length"]]
            check(
                not span.is_file() or span.read_text() == value,
                "Private excerpt changed",
            )
        else:
            value = span.read_text()
        check(
            16 <= len(value) <= 600
            and value == " ".join(value.split())
            and library.fingerprint(value) == c["span_sha256"]
            and value in page,
            "Source passage verification failed",
        )
        return dict(claim=key, verified=True, locator=c["locator"])
    return dict(
        claim=key,
        verified=False,
        locator=c["locator"],
        reason="Private excerpt unavailable. Reattach the pinned document and inspect the cited page.",
    )
