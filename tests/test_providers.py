"""Offline provider contracts and integration with the shared bibliography."""

from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from pet_theory import library, providers


class Reply(BytesIO):
    def __init__(self, value, *, session=None):
        raw = value if isinstance(value, bytes) else json.dumps(value).encode()
        super().__init__(raw)
        self.headers = Message()
        self.headers["Content-Type"] = (
            "text/event-stream" if raw.startswith(b":") else "application/json"
        )
        if session:
            self.headers["Mcp-Session-Id"] = session


def work(number, *refs, **fields):
    return dict(
        id=f"https://openalex.org/W{number}",
        title=f"Paper {number}",
        referenced_works=[f"https://openalex.org/W{ref}" for ref in refs],
        **fields,
    )


def query(request):
    return parse_qs(urlsplit(request.full_url).query)


def mcp(tool, *blocks, failed=False):
    listing = {"tools": [{"name": tool}]}
    result = {
        "isError": failed,
        "content": [{"type": "text", "text": json.dumps(value)} for value in blocks],
    }
    payload = json.dumps(dict(jsonrpc="2.0", id=3, result=result)).encode()
    return [
        Reply(
            dict(jsonrpc="2.0", id=1, result={"protocolVersion": "2025-06-18"}),
            session="temporary",
        ),
        Reply(b""),
        Reply(dict(jsonrpc="2.0", id=2, result=listing)),
        Reply(
            b': ping\r\n\r\ndata: {"jsonrpc":"2.0","method":"notifications/progress"}\r\n\r\n'
            b"event: message\r\ndata: " + payload + b"\r\n\r\n"
        ),
    ]


class Providers(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, OPENALEX_API_KEY="", ASTA_API_KEY=""))
        self.http = self.enterContext(
            patch.object(providers, "build_opener")
        ).return_value.open

    def request(self, n=0):
        return self.http.call_args_list[n].args[0]

    def test_openalex_search_bounds_and_key(self):
        os.environ["OPENALEX_API_KEY"] = "fake-openalex"
        one = work(
            1,
            2,
            2,
            3,
            doi="https://doi.org/10.9999/ABC",
            publication_year=2020,
            best_oa_location={"pdf_url": "https://example.org/article.pdf"},
        )
        self.http.return_value = Reply({"results": [one, work(2)]})
        rows = providers.search("openalex", "a & b", 1)
        self.assertEqual(
            rows,
            [
                dict(
                    title="Paper 1",
                    doi="10.9999/abc",
                    url="https://doi.org/10.9999/abc",
                    openalex="W1",
                    year=2020,
                    pdf="https://example.org/article.pdf",
                    references=["W2", "W3"],
                )
            ],
        )
        self.assertEqual(self.http.call_count, 1)
        request = self.request()
        self.assertEqual(request.get_header("Authorization"), "Bearer fake-openalex")
        self.assertNotIn("fake-openalex", request.full_url)
        self.assertEqual(query(request)["per_page"], ["1"])
        self.assertEqual(query(request)["search"], ["a & b"])

    def test_citation_direction_and_bounded_reference_join(self):
        self.http.side_effect = [
            Reply(work(1, 2, 3, 4)),
            Reply({"results": [work(3), work(2)]}),
            Reply({"results": [work(5, 1)]}),
        ]
        refs = providers.related("W1", "references", 2)
        self.assertEqual([r["openalex"] for r in refs], ["W2", "W3"])
        self.assertEqual(query(self.request(1))["filter"], ["ids.openalex:W2|W3"])
        citing = providers.related("W1", "citations", 1)
        self.assertEqual(query(self.request(2))["filter"], ["referenced_works:W1"])
        self.assertEqual(citing[0]["references"], ["W1"])

    def test_refuse_unverified_citations(self):
        self.http.side_effect = [
            Reply({"results": [work(2, 7)]}),
            Reply(work(1, 2)),
            Reply({"results": [work(3)]}),
        ]
        for direction in ("citations", "references"):
            with self.assertRaises(ValueError):
                providers.related("W1", direction, 1)

    def test_openalex_and_crossref_doi_merge_by_identity(self):
        item = {
            "title": ["Paper 1"],
            "DOI": "10.9999/ABC",
            "published": {"date-parts": [[2021, 3]]},
            "reference": [{"DOI": "10.9999/DEF"}, {"unstructured": "other"}],
        }
        self.http.side_effect = [
            Reply(work(1, 2, doi="https://doi.org/10.9999/abc")),
            Reply({"status": "ok", "message": item}),
            Reply({"status": "ok", "message": {"items": [item]}}),
        ]
        db = library.new()
        for service in ("openalex", "crossref"):
            paper = providers.lookup(service, "https://doi.org/10.9999/ABC")
            self.assertEqual(library.add(db, [paper]), ["W1"])
        self.assertEqual(db["works"][0]["year"], 2021)
        self.assertCountEqual(db["works"][0]["references"], ["W2", "10.9999/def"])
        self.assertEqual(providers.search("crossref", "Paper", 3), [paper])
        self.assertEqual(
            query(self.request(2)), {"query.bibliographic": ["Paper"], "rows": ["3"]}
        )

    def test_asta_discovery_session_and_fields(self):
        os.environ["ASTA_API_KEY"] = "fake-asta"
        paper = {
            "title": "Paper",
            "externalIds": {"DOI": "10.9999/ABC"},
            "openAccessPdf": {"url": "https://doi.org/10.9999/ABC"},
        }
        self.http.side_effect = mcp("get_paper", paper)
        row = providers.lookup("asta", "doi:10.9999/abc")
        self.assertEqual(
            row,
            dict(title="Paper", doi="10.9999/abc", url="https://doi.org/10.9999/abc"),
        )
        method = []
        for i in range(4):
            request = self.request(i)
            self.assertEqual(request.full_url, "https://asta-tools.allen.ai/mcp/v1")
            self.assertEqual(request.get_header("X-api-key"), "fake-asta")
            if i:
                self.assertEqual(request.get_header("Mcp-session-id"), "temporary")
            data = json.loads(request.data)
            method.append(data["method"])
        self.assertEqual(
            method,
            ["initialize", "notifications/initialized", "tools/list", "tools/call"],
        )
        self.assertEqual(data["params"]["arguments"]["paper_id"], "DOI:10.9999/abc")

    def test_asta_relevance_and_ephemeral_snippet(self):
        paper = {"title": "Paper", "year": 2024}
        self.http.side_effect = mcp(
            "search_papers_by_relevance", paper, {"title": "Another"}
        )
        self.assertEqual(providers.search("asta", "stars", 1), [paper])
        self.assertEqual(
            json.loads(self.request(3).data)["params"]["arguments"]["keyword"], "stars"
        )
        self.http.side_effect = mcp(
            "snippet_search",
            {"data": [dict(paper=paper, snippet={"text": "Private span"})]},
        )
        rows = providers.search("snippets", "stars", 1)
        self.assertEqual(rows[0]["snippet"], "Private span")
        db = library.new()
        library.add(db, rows)
        self.assertNotIn("Private span", json.dumps(db))

    def test_asta_unavailable_and_error_results_are_not_empty_searches(self):
        for replies in (
            mcp("other"),
            mcp("snippet_search", "private detail", failed=True),
            mcp("snippet_search")[:3] + [Reply(b": ping\n\n")],
        ):
            self.http.side_effect = replies
            with self.assertRaises(ValueError) as err:
                providers.search("snippets", "stars", 1)
            self.assertNotIn("private detail", str(err.exception))
        self.http.side_effect = mcp("snippet_search", {"data": []})
        self.assertEqual(providers.search("snippets", "stars", 1), [])

    def test_zotero_selected_csl_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "selected.json"
            path.write_text(
                json.dumps(
                    [
                        {
                            "title": "Paper",
                            "URL": "https://user:secret@example.org/",
                            "note": "private",
                            "DOI": "10.9999/TEST",
                            "issued": {"date-parts": [["2021"]]},
                        },
                        {
                            "title": "Unlinked",
                            "URL": "https://example.org/file?token=secret",
                        },
                        {"title": "Notes", "URL": "file:///home/private"},
                    ]
                ),
                encoding="utf-8-sig",
            )
            self.assertEqual(
                providers.zotero(path),
                [
                    dict(
                        title="Paper",
                        doi="10.9999/test",
                        year=2021,
                        url="https://doi.org/10.9999/test",
                    ),
                    dict(title="Unlinked"),
                    dict(title="Notes"),
                ],
            )
            for bad in ("{}", '[{"id": 5}]', "broken"):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    providers.zotero(path)
            self.http.assert_not_called()

    def test_incomplete_or_mismatched_results(self):
        self.http.side_effect = [
            Reply({"results": [], "meta": {"timed_out": True}}),
            Reply(work(1, doi="10.9999/b")),
            Reply(
                dict(
                    status="ok",
                    message=dict(
                        title=["Disputed"],
                        DOI="10.9999/a",
                        URL="https://doi.org/10.9999/b",
                    ),
                )
            ),
        ]
        with self.assertRaises(ValueError):
            providers.search("openalex", "query", 2)
        with self.assertRaises(ValueError):
            providers.lookup("openalex", "10.9999/a")
        with self.assertRaisesRegex(ValueError, "DOI"):
            providers.lookup("crossref", "10.9999/a")

    def test_bad_arguments_before_network(self):
        for n in (False, 0, 51, 1.5):
            with self.assertRaises(ValueError):
                providers.search("openalex", "query", n)
        for value in (
            "10.9999/../key",
            "10.9999/%00hidden",
            "https://example.org/a",
            "10.1234/ok?token=secret",
        ):
            with self.assertRaises(ValueError):
                providers.lookup("crossref", value)
        with self.assertRaises(ValueError):
            providers.related("W1|W2", "citations", 5)
        self.http.assert_not_called()

    def test_errors_do_not_echo_keys_or_queries(self):
        os.environ["OPENALEX_API_KEY"] = "private-key"
        self.http.side_effect = [
            HTTPError("https://example.org/key", 429, "private-key", {}, None),
            TimeoutError("private-key"),
            Reply(b"<private-key>"),
        ]
        for _ in range(3):
            with self.assertRaises(ValueError) as err:
                providers.search("openalex", "my-query", 1)
            self.assertNotIn("private-key", str(err.exception))
            self.assertNotIn("my-query", str(err.exception))
