"""Read-only discovery. Only fixed service endpoints receive network requests."""

from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from . import __version__
from .library import OPENALEX, clean_url, normal_doi
from .model import check, text

_OPENALEX = "https://api.openalex.org/works"
_CROSSREF = "https://api.crossref.org/works"
_ASTA = "https://asta-tools.allen.ai/mcp/v1"
_VERSION = "2025-06-18"
_MAX_BYTES = 8 * 1024 * 1024
_LIMIT = 50


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _object(value):
    check(isinstance(value, dict), "Expected an object from the provider")
    return value


def _rows(value):
    check(isinstance(value, list), "Expected a list of results from the provider")
    return value


def _json(data):
    try:
        return json.loads(data)
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON response or import") from None


def _event(stream, expected, deadline):
    """Stop at our JSON-RPC response even if the server keeps sending heartbeats."""
    remaining = _MAX_BYTES
    lines = []
    while monotonic() < deadline:
        line = stream.readline(remaining + 1)
        if not line:
            break
        remaining -= len(line)
        check(remaining >= 0, "Asta stream too large")
        if line.startswith(b"data:"):
            lines.append(line[5:].strip())
        elif not line.strip() and lines:
            msg = _object(_json(b"\n".join(lines)))
            if msg.get("id") == expected:
                return msg
            lines = []
    raise ValueError("Asta stream ended or timed out without the requested result")


def _request(url, *, headers=None, message=None):
    """Keep HTTP failures, response bodies, keys and search terms out of logs."""
    hdr = {"User-Agent": f"PetTheory/{__version__}", "Accept": "application/json"}
    hdr.update(headers or {})
    body = json.dumps(message).encode() if message else None
    try:
        request = Request(url, data=body, headers=hdr)
        deadline = monotonic() + 60
        with build_opener(ProxyHandler({}), _NoRedirect).open(
            request, timeout=40
        ) as response:
            session = response.headers.get("Mcp-Session-Id")
            if message and "id" not in message:
                return None, session
            if message and response.headers.get_content_type() == "text/event-stream":
                return _event(response, message["id"], deadline), session
            raw = response.read(_MAX_BYTES + 1)
    except HTTPError as exc:
        exc.close()
        reason = {
            401: "check access",
            403: "check access",
            404: "not found",
            429: "rate limit reached, try later",
        }.get(exc.code, "request failed")
        raise ValueError(
            f"{urlsplit(url).hostname} HTTP {exc.code} ({reason})"
        ) from None
    except (OSError, HTTPException, UnicodeError):
        raise ValueError(
            f"{urlsplit(url).hostname} connection failed or timed out"
        ) from None
    check(len(raw) <= _MAX_BYTES, "Provider response too large")
    return _object(_json(raw)), session


def _key(name):
    key = os.getenv(name, "")
    check(re.fullmatch(r"[!-~]{0,1024}", key), f"Invalid {name} format")
    return key


def _doi(value):
    if not text(value):
        return None
    try:
        value = normal_doi(value)
    except ValueError:
        return None
    if (
        text(value)
        and len(value) <= 512
        and not set(value.split("/")).intersection({".", ".."})
    ):
        return value


def _work_id(value):
    if isinstance(value, str):
        wid = value.upper().removeprefix("HTTPS://OPENALEX.ORG/")
        if OPENALEX.fullmatch(wid):
            return wid


def _link(value):
    try:
        return clean_url(value)
    except ValueError:
        return False


def _record(
    title,
    doi,
    year,
    url=None,
    *,
    openalex=None,
    pdf=None,
    references=None,
    snippet=None,
):
    check(text(title), "Missing paper title. Check the source metadata.")
    row = {"title": " ".join(title.split())}
    if doi:
        row["doi"] = doi
        row["url"] = "https://doi.org/" + quote(doi, safe="/:();")
    elif openalex:
        row["url"] = "https://openalex.org/" + openalex
    elif _link(url):
        row["url"] = url
    if openalex:
        row["openalex"] = openalex
    if re.fullmatch(r"[1-9][0-9]{3}", str(year)):
        row["year"] = int(year)
    if _link(pdf) and pdf != row.get("url") and not _doi(pdf):
        row["pdf"] = pdf
    if references:
        row["references"] = list(dict.fromkeys(r for r in references if r))
    if text(snippet):
        row["snippet"] = snippet
    return row


def _openalex(path="", **params):
    params["select"] = "id,doi,title,publication_year,referenced_works,best_oa_location"
    key = _key("OPENALEX_API_KEY")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    data, _ = _request(_OPENALEX + path + "?" + urlencode(params), headers=headers)
    check(
        not _object(data.get("meta", {})).get("timed_out"),
        "Incomplete OpenAlex results",
    )
    works = [data] if path else _rows(data.get("results"))[: params["per_page"]]
    result = []
    for work in works:
        wid = _work_id(_object(work).get("id"))
        check(wid, "Invalid OpenAlex work ID")
        location = _object(work.get("best_oa_location") or {})
        result.append(
            _record(
                work.get("title"),
                _doi(work.get("doi")),
                work.get("publication_year"),
                openalex=wid,
                pdf=location.get("pdf_url"),
                references=[
                    _work_id(ref) for ref in _rows(work.get("referenced_works"))
                ],
            )
        )
    return result


def _year(date):
    if isinstance(date, dict):
        parts = date.get("date-parts")
        if (
            isinstance(parts, list)
            and parts
            and isinstance(parts[0], list)
            and parts[0]
        ):
            return parts[0][0]


def _crossref(path="", **params):
    data, _ = _request(_CROSSREF + path + ("?" + urlencode(params) if params else ""))
    check(data.get("status") == "ok", "Crossref request failed")
    message = _object(data.get("message"))
    items = [message] if path else _rows(message.get("items"))[: params["rows"]]
    result = []
    for work in items:
        titles = _rows(_object(work).get("title", []))
        refs = _rows(work.get("reference", []))
        result.append(
            _record(
                titles[0] if titles else None,
                _doi(work.get("DOI")),
                _year(work.get("published")) or _year(work.get("issued")),
                work.get("URL"),
                references=[_doi(_object(r).get("DOI")) for r in refs],
            )
        )
    return result


def _limit(value):
    check(
        type(value) is int and 1 <= value <= _LIMIT,
        f"Use a limit between 1 and {_LIMIT}",
    )


def related(openalex_id, direction, limit):
    """Retrieve a bounded set of papers that cite the seed or that the seed cites."""
    _limit(limit)
    seed = _work_id(openalex_id)
    check(seed, "Expected an OpenAlex ID such as W4383223683")
    if direction == "citations":
        rows = _openalex(filter=f"referenced_works:{seed}", per_page=limit)
        check(
            all(seed in row.get("references", []) for row in rows),
            "OpenAlex returned an unconfirmed citation",
        )
        return rows
    check(direction == "references", "Choose citations or references")
    work = _openalex("/" + seed)[0]
    check(work["openalex"] == seed, "OpenAlex returned a different paper")
    ids = work.get("references", [])[:limit]
    if not ids:
        return []
    rows = _openalex(filter="ids.openalex:" + "|".join(ids), per_page=len(ids))
    by_id = {row["openalex"]: row for row in rows}
    check(set(by_id) == set(ids), "Incomplete OpenAlex reference lookup")
    return [by_id[ident] for ident in ids]


def zotero(path):
    """Read a local Zotero CSL JSON selection without importing attachments or notes."""
    source = Path(path)
    check(
        source.is_file() and not source.is_symlink(),
        "Choose a CSL JSON file exported by Zotero",
    )
    with source.open("rb") as f:
        raw = f.read(_MAX_BYTES + 1)
    check(len(raw) <= _MAX_BYTES, "Export a smaller Zotero selection (up to 8 MiB)")
    items = _json(raw)
    check(isinstance(items, list), "Expected a Zotero CSL JSON array")
    result = []
    for item in items:
        title = _object(item).get("title")
        url = item.get("URL")
        result.append(
            _record(
                title,
                _doi(item.get("DOI")) or _doi(url),
                _year(item.get("issued")),
                url,
            )
        )
    return result


def _asta_call(name, arguments):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if key := _key("ASTA_API_KEY"):
        headers["x-api-key"] = key

    def rpc(method, ident=None, **params):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if ident is not None:
            msg["id"] = ident
        data, session = _request(_ASTA, message=msg, headers=headers)
        if ident is None:
            return
        if session:
            check(re.fullmatch(r"[!-~]{1,2048}", session), "Invalid Asta session")
            headers["Mcp-Session-Id"] = session
        check(
            data.get("jsonrpc") == "2.0"
            and data.get("id") == ident
            and "error" not in data,
            f"Asta failed during {method}",
        )
        return _object(data.get("result"))

    init = rpc(
        "initialize",
        1,
        protocolVersion=_VERSION,
        capabilities={},
        clientInfo=dict(name="pet-theory", version=__version__),
    )
    check(init.get("protocolVersion") == _VERSION, "Unsupported Asta MCP version")
    headers["MCP-Protocol-Version"] = _VERSION
    rpc("notifications/initialized")
    tools = _rows(rpc("tools/list", 2).get("tools"))
    check(
        any(_object(tool).get("name") == name for tool in tools),
        f"Asta does not offer {name}",
    )
    result = rpc("tools/call", 3, name=name, arguments=arguments)
    check(not result.get("isError"), f"Asta {name} failed. Check access and quota.")
    rows = []
    for block in _rows(result.get("content")):
        check(
            _object(block).get("type") == "text" and text(block.get("text")),
            "Unexpected Asta response",
        )
        payload = _json(block["text"])
        if isinstance(payload, dict) and "data" in payload:
            payload = _rows(payload["data"])
        rows.extend(payload if isinstance(payload, list) else [payload])
    return rows


def _asta(name, **args):
    if name != "snippet_search":
        args["fields"] = "title,year,url,externalIds,openAccessPdf"
    rows = _asta_call(name, args)
    if name == "get_paper":
        check(len(rows) == 1, "Asta did not resolve exactly one work")
    records = []
    for row in rows[: args.get("limit", 1)]:
        paper = _object(row)
        snippet = None
        if name == "snippet_search":
            paper = _object(row.get("paper"))
            snippet = _object(row.get("snippet")).get("text")
            check(text(snippet), "Asta returned no snippet text")
        doi = _object(paper.get("externalIds") or {}).get("DOI")
        pdf = _object(paper.get("openAccessPdf") or {}).get("url")
        records.append(
            _record(
                paper.get("title"),
                _doi(doi),
                paper.get("year"),
                paper.get("url"),
                pdf=pdf,
                snippet=snippet,
            )
        )
    return records


def search(provider, query, limit):
    _limit(limit)
    check(text(query) and len(query) <= 1000, "Enter a search of 1–1000 characters")
    if provider == "openalex":
        return _openalex(search=query, per_page=limit)
    if provider == "crossref":
        return _crossref(**{"query.bibliographic": query, "rows": limit})
    if provider == "asta":
        return _asta("search_papers_by_relevance", keyword=query, limit=limit)
    if provider == "snippets":
        return _asta("snippet_search", query=query, limit=limit)
    raise ValueError("Choose openalex, crossref, asta or snippets")


def lookup(provider, doi):
    value = _doi(doi)
    check(value, "Expected a DOI, such as 10.3847/2515-5172/ace360")
    if provider == "openalex":
        record = _openalex("/https://doi.org/" + quote(value))[0]
    elif provider == "crossref":
        record = _crossref("/" + quote(value))[0]
    elif provider == "asta":
        record = _asta("get_paper", paper_id="DOI:" + value)[0]
    else:
        raise ValueError("Choose openalex, crossref or asta for DOI lookup")
    check(record.get("doi") == value, "The provider did not confirm the requested DOI")
    return record
