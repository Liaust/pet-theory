"""Offline path map for a working programme or a shareable snapshot."""

import base64
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime
from html import escape

from .reader import _SITE, _data, _external

_STATES = {
    "queued": ("Open", "Queued"),
    "assigned": ("Open", "Assigned"),
    "review": ("Open", "In review"),
    "continue": ("Open", "Continue"),
    "blocked": ("Held", "Blocked"),
    "paused": ("Held", "Paused"),
    "refuted": ("Closed", "Refuted"),
    "exhausted": ("Closed", "Exhausted in scope"),
    "known": ("Closed", "Already known"),
    "candidate": ("Candidates", "Candidate"),
}


def _styles():
    fonts = []
    for name, weight in (("anton", "400"), ("inter", "400 900")):
        font = _SITE / "fonts" / f"{name}.woff2"
        license_file = font.with_name(f"{name}-OFL.txt")
        if font.is_file() and license_file.is_file():
            fonts.append(f"""/* {license_file.read_text(encoding="utf-8")} */
@font-face {{font-family:{name};font-weight:{weight};
src:url(data:font/woff2;base64,{_data(font)}) format("woff2")}}""")
    return "".join(fonts) + _CSS


def _time(stamp):
    try:
        date = datetime.fromisoformat(stamp)
    except ValueError:
        return escape(stamp)
    label = date.strftime("%d %b %Y · %H:%M %Z").strip()
    return f'<time datetime="{escape(stamp)}">{escape(label)}</time>'


def _timeline(history):
    rows = "".join(
        f"<li>{_time(entry['time'])}<b>{escape(entry['event'])}</b>"
        f"<p>{escape(entry['detail'])}</p></li>"
        for entry in reversed(history)
    )
    return f'<ol class="timeline">{rows}</ol>' if rows else "<p>No decisions yet.</p>"


def _label(path):
    group, state = _STATES[path["status"]]
    return f'<span class="state {group}">{state}</span>'


def _folder(key):
    # A study ID is a single directory component. Never navigate via a supplied URL.
    return f"paths/{key}/" if re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", key) else ""


def _challenge(r):
    note = r.get("challenge")
    if not note:
        return ""
    return f"""<details><summary>Challenge · {escape(note["outcome"])} · {escape(note["reviewer"])}</summary>
    <p><b>Objection</b> {escape(note["objection"])}</p>
    <p><b>Check</b> {escape(note["method"])}</p>
    <p><b>Prior work</b> {escape(note["prior_work"])}</p>
    <p><b>Examined</b> {escape(", ".join(note["evidence"]))}</p></details>"""


def _study(path, study, anchor, public):
    folder = _folder(path["id"])
    sections = (
        ("claims", "Claims", "text"),
        ("tests", "Tests", "hypothesis"),
        ("sources", "Sources", "title"),
        ("artifacts", "Files", "description"),
    )
    targets = {
        record["id"]: f"e-{anchor}-{i}-{j}"
        for i, (group, _, _) in enumerate(sections)
        for j, record in enumerate(study.get(group, []))
    }

    def references(keys):
        return " ".join(
            f'<a href="#{targets[key]}">[{escape(key)}]</a>'
            if key in targets
            else f"[{escape(key)}] (unavailable)"
            for key in keys
        )

    def record_row(item, field):
        key = item["id"]
        state = escape(item.get("status", ""))
        body = f"<h4><code>[{escape(key)}] {state}</code> {escape(item.get(field, ''))}</h4>"
        for name in ("limits", "method", "result", "locator", "note"):
            if value := item.get(name):
                body += f"<p><b>{name.title()}</b> {escape(value)}</p>"
        if url := item.get("url"):
            body += _external(url)
        if command := item.get("command"):
            body += f"<p>Recorded method <code>{escape(command)}</code></p>"
        if evidence := item.get("evidence"):
            body += f'<p class="refs">{references(evidence)}</p>'
        filename = item.get("path", "")
        if folder and re.fullmatch(
            r"files(?:/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*)+", filename
        ):
            body += f'''<a href="{folder}{filename}" download>{filename} ↓</a>
                <span class="print">{filename}</span>'''
        return f'<li id="{targets[key]}" tabindex="-1">{body}</li>'

    content = ""
    if path.get("rounds"):
        content += _challenge(path["rounds"][-1])
    if keys := path.get("evidence"):
        content += (
            f'<p class="refs">Cited for this decision &nbsp;{references(keys)}</p>'
        )
    for group, title, field in sections:
        if items := study.get(group):
            rows = "".join(record_row(item, field) for item in items)
            content += f"""<details><summary>{title} &nbsp; {len(items)}</summary>
                <ol class="records">{rows}</ol></details>"""
    if study.get("links"):
        relations = "".join(
            f"<li>{references([edge['from']])} {escape(edge['relation'])} {references([edge['to']])} · {escape(edge['note'])}</li>"
            for edge in study["links"]
        )
        content += (
            f"<details><summary>Connections</summary><ul>{relations}</ul></details>"
        )
    for r in path.get("rounds", [])[:-1]:
        content += f"""<details><summary>Earlier unit {int(r["unit"])} · {escape(r["state"])}</summary>
        <p>{escape(r["coverage"])}</p><p><b>Novelty check</b> {escape(r["novelty"])}</p>
        <p><b>Open at submission</b> {escape(r["remaining"])}</p>
        <p><b>Review</b> {escape(r["review"])}</p>
        {_challenge(r)}
        <p class="refs">{references(r["evidence"])}</p></details>"""
    if paper := study.get("paper"):
        for key, title in (
            ("limitations", "Paper limits"),
            ("questions", "Open questions"),
        ):
            if lines := paper.get(key):
                items = "".join(f"<li>{escape(text)}</li>" for text in lines)
                content += (
                    f"<details><summary>{title}</summary><ul>{items}</ul></details>"
                )
    if not content:
        content = "<p>No evidence recorded yet.</p>"
    links = []
    if folder and study:
        if public and study.get("paper"):
            links.append(f'<a href="{folder}index.html">Read the paper ↗</a>')
        if not public:
            links.append(f'<a href="{folder}status.html">Field notes ↗</a>')
        links.append(f'<a href="{folder}research.json">Research record (JSON) ↗</a>')
    return f'<h3>Evidence</h3>{content}<div class="links">{"".join(links)}</div>'


def _detail(path, study, public, targets, children, digests, units):
    def link(key):
        if key in targets:
            return f'<a href="#{targets[key]}">{escape(key)}</a>'
        return escape(key)

    key = path["id"]
    trail = []
    rounds = path.get("rounds", [])
    if rounds and (prior := rounds[-1].get("learned_from")) in units:
        trail.append(f"Uses the review of {link(units[prior])} · unit {int(prior)}")
    if path.get("origin"):
        trail.append("From " + link(path["origin"]))
        if path.get("origin_digest") and path["origin_digest"] != digests.get(
            path["origin"]
        ):
            trail.append("The parent study has changed. Check this link again.")
    if children[key]:
        trail.append(
            "Led to " + ", ".join(link(child["id"]) for child in children[key])
        )
    pivots = f'<p class="pivots">{" &nbsp; / &nbsp; ".join(trail)}</p>' if trail else ""
    worker = f" · {escape(path['worker'])}" if path.get("worker") else ""
    rows = ""
    design = rounds[-1].get("design") if rounds else path.get("design")
    if design:
        rows += "".join(
            f"<dt>{term}</dt><dd>{escape(design[field])}</dd>"
            for field, term in (
                ("rival", "Competing explanation"),
                ("test", "Planned check"),
                ("stop_if", "What would change the plan"),
            )
        )
    for field, term in (
        ("coverage", "What we checked"),
        ("remaining", "Open at submission"),
        ("novelty", "Novelty check"),
        (
            "review",
            "Previous review" if path["status"] in ("review", "assigned") else "Review",
        ),
        (
            "next",
            "Next step"
            if path["status"] in ("queued", "continue", "assigned", "review")
            else "At the last review",
        ),
    ):
        if field == "next" and path.get("next") == path["question"]:
            continue
        if answer := path.get(field):
            rows += f"<dt>{term}</dt><dd>{escape(answer)}</dd>"
    note = {
        "assigned": "An assignment reserves one work unit. Check with the worker before assuming a test has started or stopped.",
        "candidate": "A lead to check. Novelty has not been established.",
        "exhausted": "We stopped within the scope below. Other approaches may still work.",
    }.get(path["status"])
    return f"""<article id="{targets[key]}" tabindex="-1">
    <div class="path-heading"><div class="meta"><span>{escape(key)} · Priority {int(path["priority"])}{worker}</span>
    {_label(path)}<a class="back" href="#map">↑ Path map</a></div>
    <h2>{escape(path["question"])}</h2></div>
    <p class="why">{escape(path.get("why", ""))}</p>{pivots}
    {f'<p class="note">{note}</p>' if note else ""}
    <dl>{rows}</dl>
    {_study(path, study, targets[key], public)}
    <div class="log"><h3>Path decisions</h3>{_timeline(path.get("history", []))}</div>
    <a class="return" href="#map">↑ Back to the path map</a>
    </article>"""


def _tree(paths, targets, children):
    # Keep pivot families together, even when a child has higher priority.
    # Limit visual indentation. Each row also names its parent in filtered views.
    seen = set()

    def branch(path, depth=0):
        key = path["id"]
        if key in seen:
            return ""
        seen.add(key)
        group, _ = _STATES[path["status"]]
        origin = escape(path.get("origin", ""))
        trail = f" ↳ from {origin}" if origin else ""
        row = f"""<a href="#{targets[key]}" data-group="{group}" data-priority="{int(path["priority"])}">
            <span class="meta"><span>{escape(key)}{trail}</span>{_label(path)}</span>
            <strong>{escape(path["question"])}</strong></a>"""
        if depth < 5:
            pivots = "".join(branch(child, depth + 1) for child in children[key])
            if pivots:
                row += f"<ol>{pivots}</ol>"
        return f"<li>{row}</li>"

    trees = "".join(branch(path) for path in paths if path.get("origin") not in targets)
    trees += "".join(branch(path) for path in paths)
    return f'<ol class="tree">{trees}</ol>'


def render(
    program: dict,
    studies: dict,
    *,
    public: bool = False,
    has_library: bool = False,
    pdf: bool = False,
    has_paper: bool = False,
    preprint: bool = False,
) -> str:
    """Return a self-contained HTML tracker. Study files stay beside the page."""
    paths = sorted(program["paths"], key=lambda path: path["priority"])
    targets = {p["id"]: f"path-{i}" for i, p in enumerate(program["paths"])}
    digests = {p["id"]: p.get("digest") for p in paths}
    units = {r["unit"]: p["id"] for p in paths for r in p.get("rounds", [])}
    children = defaultdict(list)
    counts = Counter(
        {"All": len(paths), "Open": 0, "Held": 0, "Closed": 0, "Candidates": 0}
    )
    for path in paths:
        children[path.get("origin", "")].append(path)
        counts[_STATES[path["status"]][0]] += 1
    filters = "".join(
        f'<button type="button" data-filter="{name}" aria-pressed="false">{name} <b>{count}</b></button>'
        for name, count in counts.items()
        if count
    )
    # Open a handoff on the latest work. Keep the path map in research priority order.
    reading_order = sorted(
        paths,
        key=lambda p: -p["rounds"][-1]["unit"] if public and p.get("rounds") else 0,
    )
    articles = "".join(
        _detail(p, studies.get(p["id"], {}), public, targets, children, digests, units)
        for p in reading_order
    )
    body = (
        f"""<div class="explorer">
        <nav id="map" aria-label="Research paths">
            <h2>Path map</h2>
            <div class="filters" role="group" aria-label="Filter paths" hidden>{filters}</div>
            {_tree(paths, targets, children)}
        </nav>
        <div class="studies">{articles}</div>
    </div>"""
        if paths
        else """<section class="empty"><h2>No paths yet</h2>
    <p>Start with a question and a way to test it. Each path and its follow-ups will appear here.</p></section>"""
    )
    dog = _SITE / "reviewer-2.svg"
    mascot = (
        f'<img alt="Reviewer 2, the skeptical dog" src="data:image/svg+xml;base64,{_data(dog)}">'
        if dog.is_file()
        else ""
    )
    interest = escape(program["interest"])
    status = escape(program["status"])
    next_step = escape(program.get("next", ""))
    heading = {"active": "Up next", "paused": "Pause note"}.get(status, "Closing note")
    history = program.get("history", [])
    stamp = _time(history[-1]["time"]) if history else ""
    watch = not public and status == "active"
    script = _SCRIPT + (_WATCH if watch else "")
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:;
font-src data:; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{interest} — Pet Theory</title>
<style>{_styles()}</style></head>
<body id="top">
<header><span class="brand">Pet Theory</span><span class="motto">Science belongs to everyone. Including you.</span>
<a href="#decisions">Decisions ↓</a></header>
<main>
<div class="cover">
<div class="topic"><div class="meta">Research programme <b>{status}</b></div>
<h1>{interest}</h1>
<p class="budget"><b>{int(program["used"])} of {int(program["limit"])}</b> work units used · One per assignment</p>
{'<p class="shelf"><a href="preprint/paper.pdf">Preprint (PDF) ↗</a></p>' if public and preprint else ""}
{'<p class="shelf"><a href="paper.html">Read the paper ↗</a></p>' if public and has_paper else ""}
{'<p class="shelf"><a href="paper.pdf">Paper (PDF) ↗</a></p>' if public and has_paper and pdf else ""}
{'<p class="shelf"><a href="library.html">Explore papers and claims ↗</a></p>' if has_library else ""}
{'<p class="shelf"><a href="report.pdf">Open report (PDF) ↗</a></p>' if public and pdf else ""}
<p class="print">See the offline reader for the full decision history.</p></div>
{mascot}</div>
<div class="strip">
{f"<p><b>{heading}</b> {next_step}</p>" if next_step else ""}
<div class="edition"><span>{"Shared snapshot" if public else "Working copy"}</span>{stamp}
<span class="print"> · {escape(program["id"])}</span>
{'<label hidden><input type="checkbox" checked> Refresh when idle (30s)</label>' if watch else ""}</div></div>
{body}
<section id="decisions"><h2>Programme decisions</h2>{_timeline(history)}</section>
</main>
<footer><span>Pet Theory · {escape(program["id"])}</span><a href="programme.json">Programme record (JSON) ↗</a><a href="#top">Back to top ↑</a></footer>
<script>{script}</script>
</body></html>"""


_SCRIPT = """
const map = document.querySelector('#map');
if (map) {
    const rows = [...map.querySelectorAll('.tree a')];
    const articles = [...document.querySelectorAll('article')];
    const buttons = [...map.querySelectorAll('button')];
    const select = article => {
        for (const item of articles) item.hidden = item !== article;
        for (const row of rows) {
            if (row.hash === '#' + article.id) row.setAttribute('aria-current', 'true');
            else row.removeAttribute('aria-current');
        }
    };
    function filter(button) {
        const group = button.dataset.filter;
        map.classList.toggle('filtered', group !== 'All');
        for (const b of buttons) b.setAttribute('aria-pressed', b === button);
        for (const row of rows) row.hidden = group !== 'All' && row.dataset.group !== group;
        const first = rows.filter(r => !r.hidden)
            .sort((a, b) => Number(a.dataset.priority) - Number(b.dataset.priority))[0];
        return document.getElementById(first.hash.slice(1));
    }
    function follow() {
        const target = document.getElementById(location.hash.slice(1));
        const article = target?.closest('article');
        if (!article) return;
        if (rows.find(row => row.hash === '#' + article.id).hidden) filter(buttons[0]);
        select(article);
        const details = target.closest('details');
        if (details) details.open = true;
        target.focus({preventScroll:true});
        target.scrollIntoView({block:'start'});
    }
    for (const button of buttons) {
        button.onclick = () => {
            const article = filter(button);
            select(article);
            history.replaceState(null, '', '#' + article.id);
        };
    }
    map.querySelector('.filters').hidden = false;
    filter(buttons[0]);
    select(articles[0]);
    addEventListener('hashchange', follow);
    follow();
}
"""

_WATCH = """
const watch = document.querySelector('.edition input');
if (location.protocol === 'file:') {
    watch.parentElement.hidden = false;
    // Leave an active reader's place, selections and open evidence undisturbed.
    setInterval(() => {
        if (watch.checked && !document.hidden && document.activeElement === document.body &&
            !location.hash && !window.scrollY && !map?.scrollTop && !getSelection().toString() &&
            !document.querySelector('details[open]')) {
            location.reload();
        }
    }, 30000);
}
"""

_CSS = """
:root {
    --ink:#14130f; --paper:#f5f0de; --orange:#ff501b; --blue:#2447df;
    --rule:1px solid #b7b19c; --mono:"Courier New",monospace;
}
* {box-sizing:border-box}
body {
    background:var(--paper); color:var(--ink); margin:auto; width:min(92%,1310px);
    font:16px/1.53 inter,Arial,sans-serif; overflow-wrap:anywhere;
}
h1,h2,h3,h4,p,ol,dl,dd {margin:0}
ol {padding:0; list-style:none}
[hidden],.print {display:none!important}
a {color:var(--blue); font-weight:650; text-underline-offset:.2em}
a:hover {color:var(--ink)}
:focus-visible {outline:3px solid var(--blue); outline-offset:3px}
article:focus {outline:0}
::selection {background:#ffc39c; color:black}
h2,.brand {font:400 2.45rem/1.12 anton,Impact,sans-serif; text-transform:uppercase}
.meta,.edition,time,footer,code {
    font:700 .8rem/1.4 var(--mono); letter-spacing:.025em;
}
header,footer,.meta,.cover,.strip,.edition,.links {
    display:flex; align-items:center; gap:1rem;
}
header,footer {padding:1.15rem 0; font-size:.88rem; flex-wrap:wrap}
header a,footer a {margin-left:auto; color:inherit; flex-shrink:0}
header a:hover,footer a:hover {color:var(--blue)}
.brand {font-size:2rem; letter-spacing:-.02em}
.motto {font-weight:550; border-left:1px solid; padding-left:1rem}
.cover {
    background:var(--orange); padding:1.7rem 3.2%; justify-content:space-between;
    position:relative; isolation:isolate;
}
.topic {flex:1; min-width:0}
.cover img {width:20%; max-width:225px; margin:-.5rem 1%}
.topic .meta {justify-content:start; text-transform:uppercase; letter-spacing:.06em; gap:.7rem; flex-wrap:wrap}
.topic .meta b {background:var(--ink); color:var(--paper); padding:.2rem .48rem}
h1 {
    font-size:clamp(2rem,4.35vw,4rem); line-height:1.02; letter-spacing:-.055em;
    font-weight:850; text-wrap:balance; margin:.37em 0;
}
.budget {font-size:.92rem}
.shelf a {font-weight:750;color:var(--ink);text-underline-offset:4px}
@media print{.shelf{display:none}}
.strip {border-bottom:2px solid; justify-content:space-between; padding:1rem 0; gap:2rem}
.strip p {font-weight:530; max-width:74ch}
.strip p b {font-weight:800; margin-right:.45rem; color:var(--blue)}
.edition {
    margin-left:auto; flex:none; flex-wrap:wrap; gap:.15rem .65rem;
    justify-content:end; max-width:24rem; font-size:.75rem;
}
.edition label,.edition input {cursor:pointer}
.edition input {vertical-align:-2px; accent-color:var(--blue)}
.explorer {
    display:grid; grid-template-columns:minmax(0,39%) minmax(0,1fr);
    gap:4%; align-items:start; padding:2rem 0 3rem;
}
nav {scroll-margin-top:1rem}
.filters,.links {display:flex; gap:.38rem; flex-wrap:wrap}
.filters {margin:1rem 0; text-wrap:nowrap}
button {
    cursor:pointer; padding:.46rem .58rem; background:transparent; color:var(--ink);
    font:650 .83rem/1.2 inter,Arial,sans-serif; border:1px solid #918c7b;
}
button b {font:700 .8rem var(--mono); margin-left:.15rem}
button[aria-pressed=true] {background:var(--ink); color:var(--paper); border-color:var(--ink)}
button:hover {background:var(--blue); border-color:var(--blue); color:white}
.tree {margin:1rem 0 0 .58rem}
.tree ol {margin-left:1.75rem; position:relative}
.tree ol::before {content:""; position:absolute; top:-.5rem; left:-1.75rem; width:1.75rem; border-top:2px solid #918c7b}
.tree li {position:relative}
.tree li::before,.tree li::after {
    content:""; position:absolute; pointer-events:none; left:0; top:0;
    height:100%; border-left:2px solid #918c7b;
}
.tree li:last-child::before {height:1.68rem}
.tree li::after {width:1.45rem; height:1.65rem; border-left:0; border-bottom:2px solid #918c7b}
.tree ol>li:first-child::before {top:-.5rem; height:calc(100% + .5rem)}
.tree ol>li:first-child:last-child::before {height:2.18rem}
.tree>li:first-child::before {top:1.65rem; height:calc(100% - 1.65rem)}
.tree>li:only-child::before {display:none}
.tree a {
    display:block; padding:.85rem 1rem 1rem; margin-left:1.42rem; position:relative;
    text-decoration:none; color:inherit; border-top:var(--rule);
}
.tree a::before {
    content:""; z-index:1; position:absolute; left:-1.85rem; top:1.14rem;
    width:.72rem; height:.72rem; background:var(--paper); border:2px solid; border-radius:50%;
}
.tree a:has(+ol)::after {
    content:""; position:absolute; top:1.55rem; bottom:.5rem;
    left:-1.42rem; border-left:2px solid #918c7b;
}
.tree a:hover {background:#e8e2ce}
.tree a[aria-current] {background:var(--ink); color:var(--paper); border-color:var(--ink)}
.tree a[aria-current]::before {background:var(--orange); border-color:var(--ink)}
.tree a[aria-current] .state {color:var(--orange)}
.tree strong {display:block; font-size:1.04rem; letter-spacing:-.018em; line-height:1.3}
.tree .meta {font-size:.76rem; margin-bottom:.35rem}
.filtered .tree,.filtered ol,.filtered .tree a {margin-left:0}
.filtered .tree a:has(+ol)::after,.filtered .tree ol::before,.filtered .tree li::before,.filtered .tree li::after,.filtered .tree a::before {display:none}
.meta {justify-content:space-between; flex-wrap:wrap; gap:.25rem .55rem}
.state {text-transform:uppercase; color:var(--blue)}
.state.Closed {color:#625e52}
.state.Candidates,.state.Held {color:#a63608}
article {border-top:5px solid; scroll-margin-top:1.5rem; padding:.9rem 0 1.5rem}
article .meta {margin-bottom:1rem}
article h2 {
    font:780 clamp(1.7rem,2.7vw,2.55rem)/1.1 inter,Arial,sans-serif;
    letter-spacing:-.04em; text-transform:none; text-wrap:balance;
}
.back {display:none}
.why {font-size:1.06rem; margin:.85rem 0}
.pivots,.links,.refs,.return {font-size:.9rem; font-weight:580}
.note {border-left:5px solid var(--orange); margin:1rem 0; padding:.15rem .85rem; font-weight:640}
dl {display:grid; grid-template-columns:26% minmax(0,1fr); margin:1.2rem 0}
dt,dd {border-top:var(--rule); padding:.8rem 0}
dt {padding-right:1rem; font-weight:730; font-size:.89rem}
dd,.why,.timeline p,.records p {white-space:pre-line}
h3 {font-size:1.4rem; letter-spacing:-.03em; margin:1.5rem 0 .6rem}
summary {font-weight:700; cursor:pointer; padding:.7rem 0; border-top:var(--rule)}
summary:hover,code {color:var(--blue)}
.refs {margin-bottom:.8rem}
.refs a {font-family:var(--mono)}
.records li,.timeline li {padding:.9rem 0; border-top:var(--rule)}
.records li {scroll-margin-top:2rem}
.records li:target {background:#ffe5bd; box-shadow:-6px 0 var(--orange); padding-inline:1rem}
.records p,.timeline p {margin-top:.35rem}
.records code {display:block; margin-bottom:.3rem}
.links {gap:.6rem 1.4rem; margin-top:.8rem}
.timeline time {display:block; color:#625e52; margin-bottom:.25rem}
.empty,#decisions {padding:2rem 0}
.empty p,#decisions ol {margin-top:1rem}
#decisions,footer {border-top:2px solid}
#decisions li {display:grid; grid-template-columns:25% 1fr}
#decisions p {grid-column:2}
@media screen and (min-width:861px) {
    nav {position:sticky; top:1rem; max-height:calc(100vh - 2rem); overflow:auto; padding:4px}
}
@media screen and (max-width:860px) {
    .explorer {display:block; padding:1.5rem 0}
    .studies {margin-top:2rem}
    .back {display:inline}
    .strip {display:block}
    .edition {margin:.75rem 0 0; max-width:none; justify-content:start}
    #decisions li {display:block}
}
@media screen and (max-width:620px) {
    .motto {display:none}
    .cover {display:block; padding:1.25rem}
    .topic .meta {font-size:.73rem; min-height:2.9rem; max-width:68%}
    h1 {margin:.55em 0; font-size:clamp(1.85rem,8vw,3rem)}
    .cover img {position:absolute; top:.4rem; right:.7rem; margin:0; width:4.7rem}
    header {padding:.9rem 0}
    .tree ol {margin-left:.92rem}
    .tree ol::before {left:-.92rem; width:.92rem}
    .tree a {padding-inline:.7rem}
    .tree strong {font-size:1rem}
    button {padding:.65rem .56rem; flex:auto}
    dl {display:block}
    dt {padding:.8rem 0 0}
    dd {border:0; padding:.25rem 0 .85rem}
}
@page {
    size:A4; margin:17mm 18mm 18mm;
    @bottom-left {content:"PET THEORY     /     RESEARCH PROGRAMME"; font:8pt monospace; color:#505050}
    @bottom-right {content:counter(page) "   /   " counter(pages); font:8pt monospace}
}
@media print {
    body {width:auto; color:black; background:white; font-size:10pt}
    nav,.cover img,.edition label,.links,header a,footer,.return,.back,a[download],.log,#decisions {display:none}
    .print {display:inline!important}
    .explorer,.strip,.cover {display:block; padding:0 0 1em; background:none}
    .edition {max-width:none; display:block; margin-top:1em}
    .topic .meta b {background:none; color:inherit}
    .edition span {margin-right:1em}
    h1 {font-size:24pt}
    h2,article h2 {font-size:18pt}
    article[hidden] {display:block!important}
    details::details-content {content-visibility:visible}
    details,summary {display:block}
    h1,h2,h3,h4,summary,dt {break-after:avoid}
    .path-heading,.records li {break-inside:avoid}
    .path-heading {break-after:avoid}
    dl {display:block}
    dt {padding:.3rem 0}
    dd {border:0; padding:0 0 .3rem}
    a,code {color:black; text-decoration:none}
}
"""
