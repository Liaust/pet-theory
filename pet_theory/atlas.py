"""One offline library reader. The linked text edition also supplies the graph."""

import base64
import hashlib
from collections import defaultdict
from html import escape
from urllib.parse import quote

from .reader import _SITE, _data


def _fonts():
    for name, weight in (("anton", "400"), ("inter", "400 900")):
        font = _SITE / "fonts" / f"{name}.woff2"
        license_file = font.with_name(f"{name}-OFL.txt")
        if font.is_file() and license_file.is_file():
            yield f"""/* {license_file.read_text(encoding="utf-8")} */
@font-face {{font-family:{name};font-weight:{weight};
src:url(data:font/woff2;base64,{_data(font)}) format("woff2")}}"""


def _anchor(record, kind):
    return kind + "-" + quote(record["id"], safe="")


def _ref(record, kind):
    title = record["text"] if kind == "claim" else record["title"]
    return f'<a href="#{_anchor(record, kind)}"><b>{escape(record["id"])}</b> {escape(title)}</a>'


def _facts(rows):
    facts = "".join(
        f"<dt>{term}</dt><dd>{escape(str(value))}</dd>" for term, value in rows if value
    )
    return f"<dl>{facts}</dl>" if facts else ""


def _evidence(claim, works):
    source = works[claim["work"]]
    return f'<p class="source">{_ref(source, "paper")}</p>' + _facts(
        [("Evidence", claim["locator"]), ("Scope", claim["scope"])]
    )


def _paper(paper, claims, edges, works):
    stage = paper.get("status", "indexed")
    year = str(paper.get("year") or "")
    badge = escape(" · ".join(filter(None, (paper["id"], year))))
    facts = _facts(
        [
            ("Paths", ", ".join(paper.get("paths", []))),
            ("DOI", paper.get("doi")),
            ("URL", paper.get("url")),
            ("Public PDF", paper.get("pdf_url")),
            ("SHA-256", paper.get("sha256")),
        ]
    )
    mapped = "".join(f"<li>{_ref(c, 'claim')}</li>" for c in claims)
    refs = []
    for edge in edges:
        outgoing = edge["from"] == paper["id"]
        other = works[edge["to"] if outgoing else edge["from"]]
        direction = "Cites" if outgoing else "Cited by"
        refs.append(
            f'<li data-flow="{"out" if outgoing else "in"}">'
            f"<strong>{direction}</strong> {_ref(other, 'paper')}</li>"
        )
    return f"""<article id="{_anchor(paper, "paper")}" data-kind="paper" tabindex="-1">
    <div class="label"><span>{badge}</span><b>{escape(stage)}</b></div>
    <h2>{escape(paper["title"])}</h2>
    {facts}
    <h3>Claims in this paper · {len(claims)}</h3>
    {f"<ul>{mapped}</ul>" if claims else "<p>No claims mapped yet.</p>"}
    <h3>Citations · {len(edges)}</h3>
    {f"<ul>{''.join(refs)}</ul>" if refs else "<p>No citations recorded in this library.</p>"}
    </article>"""


def _claim(claim, edges, claims, works):
    comparisons = []
    for edge in edges:
        outgoing = edge["from"] == claim["id"]
        other = claims[edge["to"] if outgoing else edge["from"]]
        relation = escape(edge["relation"])
        statement = f"{escape(edge['from'])} <b>{relation}</b> {escape(edge['to'])}"
        comparisons.append(f"""<li data-flow="{"out" if outgoing else "in"}" data-relation="{relation}">
        <div class="label">{statement}</div>
        <p class="note">{escape(edge["note"])}</p>
        {_ref(other, "claim")}{_evidence(other, works)}</li>""")
    return f"""<article id="{_anchor(claim, "claim")}" data-kind="claim" tabindex="-1">
    <div class="label"><span>{escape(claim["id"])} · {escape(claim["work"])}</span><b>Paraphrase</b></div>
    <h2>{escape(claim["text"])}</h2>
    {_evidence(claim, works)}
    <h3>Connections · {len(edges)}<small></small></h3>
    {f'<ul class="pairs">{"".join(comparisons)}</ul>' if comparisons else "<p>No comparisons recorded yet.</p>"}
    </article>"""


def _incident(edges):
    result = defaultdict(list)
    for edge in edges:
        result[edge["from"]].append(edge)
        result[edge["to"]].append(edge)
    return result


def render(data: dict, *, release: bool = False) -> str:
    """Render a validated library without embedding source files or extra fields."""
    works = {w["id"]: w for w in data["works"]}
    claims = {c["id"]: c for c in data["claims"]}
    by_work = defaultdict(list)
    for claim in claims.values():
        by_work[claim["work"]].append(claim)
    citations = _incident(data["citations"])
    links = _incident(data["links"])
    papers = "".join(
        _paper(w, by_work[key], citations[key], works) for key, w in works.items()
    )
    comparisons = "".join(
        _claim(c, links[key], claims, works) for key, c in claims.items()
    )
    dog = _SITE / "reviewer-2.svg"
    mascot = (
        f'<img alt="Reviewer 2, the skeptical dog" src="data:image/svg+xml;base64,{_data(dog)}">'
        if dog.is_file()
        else ""
    )
    home = "index.html" if release else "status.html"
    topic = escape(data["interest"])
    digest = base64.b64encode(hashlib.sha256(_SCRIPT.encode()).digest()).decode()
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:;
font-src data:; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Library · {topic} — Pet Theory</title><style>{"".join(_fonts())}{_CSS}</style></head>
<body id="top">
<header><span>Pet Theory</span><a href="{home}">← Research programme</a></header>
<main>
<div class="cover"><h1>Library</h1><p>{topic}</p>{mascot}</div>
<div class="tools" hidden>
<div role="group" aria-label="View">
<button data-show="paper">Papers <b>{len(works)}</b></button>
<button data-show="claim">Claims <b>{len(claims)}</b></button>
</div>
<input type="search" aria-label="Search this view">
<select aria-label="Filter this view"></select>
</div>
<div class="spread">
<section id="explore" hidden>
<div class="heading"><h2 id="map"></h2><span id="counter"></span></div>
<p id="guide"></p>
<div id="figure">
<p id="selection" aria-live="polite"></p>
<div id="graph" role="group" aria-labelledby="map"></div>
<div id="pages" hidden><button aria-label="Previous connections">←</button>
<span></span><button aria-label="Next connections">→</button></div>
</div>
<div class="heading"><h3 id="results" aria-live="polite"></h3><button id="reset">Clear filters</button></div>
<nav aria-labelledby="results"></nav>
</section>
<div id="entries"><a class="back" href="#explore" hidden>↑ Back to the map</a>
<div class="intro"><h2>Papers · {len(works)}</h2>
<p>A citation alone doesn’t imply agreement.</p></div>
{papers or "<p>No papers yet. Add a paper to start the library.</p>"}
<div class="intro"><h2>Claims · {len(claims)}</h2>
<p>Claims are paraphrases. Connections are interpretations by the agent.</p></div>
{comparisons or "<p>No claims yet. Map a passage from a paper to compare claims.</p>"}
</div></div></main>
<footer><span>Pet Theory · Library</span><a href="#top">Back to top ↑</a></footer>
<script>{_SCRIPT}</script>
</body></html>"""


_SCRIPT = """
const $ = selector => document.querySelector(selector);
const records = [...document.querySelectorAll('article')].map(article => {
    const key = article.querySelector('.label span').textContent;
    const title = article.querySelector('h2').textContent;
    const edges = [...article.querySelectorAll('li[data-flow]')].map(li => ({
        li, id: li.querySelector('a').hash.slice(1), flow: li.dataset.flow,
        relation: li.dataset.relation,
    }));
    const row = document.createElement('a');
    row.href = '#' + article.id;
    row.append(article.querySelector('.label').cloneNode(true), title);
    // Index each paper by its own metadata and each claim by its own evidence.
    const fields = article.querySelectorAll(':scope > .label, h2, :scope > dl, :scope > .source, .note');
    return {article, id:article.id, kind:article.dataset.kind, key, title, edges, row,
            stage:article.querySelector('.label b').textContent,
            search:[...fields].map(field => field.textContent).join(' ').toLowerCase()};
});
const all = new Map(records.map(r => [r.id, r]));
const tabs = [...document.querySelectorAll('[data-show]')];
const search = $('input'), filter = $('select'), graph = $('#graph'), pages = $('#pages');
let kind, items, matches, current, page;

// Only draw direct neighbours. Every record remains reachable from the index.
const surrounding = [[16,18],[84,18],[16,82],[84,82],[50,14],[50,86],[16,50],[84,50]];
function layout(count) {
    if (count === 1) return [[24,50],[76,50]];
    if (count === 2) return [[50,23],[25,77],[75,77]];
    if (count === 3) return [[50,50],[16,18],[84,18],[50,84]];
    return [[50,50], ...surrounding];
}
function included(edge) {
    return kind === 'paper' || !filter.value || filter.value === edge.relation;
}
function draw() {
    graph.replaceChildren();
    pages.hidden = true;
    $('#counter').textContent = '';
    $('#figure').hidden = !current || !current.edges.length;
    if ($('#figure').hidden) return;
    $('#selection').textContent = current.key + ' · ' + current.title;
    const start = page * 8;
    const edges = current.edges.filter(included);
    const visible = edges.slice(start, start + 8);
    const positions = layout(visible.length);
    graph.dataset.size = visible.length;
    $('#counter').textContent = edges.length + ' direct ' +
        (kind === 'paper' ? 'citation' : 'connection') + (edges.length === 1 ? '' : 's');
    if (edges.length > 8) {
        pages.hidden = false;
        pages.firstElementChild.disabled = page === 0;
        pages.lastElementChild.disabled = start + 8 >= edges.length;
        pages.querySelector('span').textContent =
            (start + 1) + '–' + (start + visible.length) + ' of ' + edges.length;
    }
    function node(item, index, relation) {
        const a = document.createElement('a');
        a.href = '#' + item.id;
        a.title = item.title;
        a.className = 'node';
        a.style.left = positions[index][0] + '%';
        a.style.top = positions[index][1] + '%';
        const label = document.createElement('b'), title = document.createElement('span');
        label.textContent = item.key;
        title.textContent = item.title;
        a.append(label, title);
        if (!index) a.setAttribute('aria-current', 'true');
        if (relation) {
            const tag = document.createElement('em');
            tag.textContent = relation;
            tag.dataset.type = relation;
            a.append(tag);
        }
        graph.append(a);
        return a;
    }
    const root = node(current, 0);
    const rect = graph.getBoundingClientRect();
    const card = root.getBoundingClientRect();
    visible.forEach((edge, index) => {
        const item = all.get(edge.id);
        const child = node(item, index + 1, edge.relation);
        const out = edge.flow === 'out';
        const description = [out ? current.key : item.key, edge.relation || 'cites',
            out ? item.key : current.key, item.title].join(' ');
        child.setAttribute('aria-label', description);
        child.title = description;
        const [from, to] = out ? [positions[0],positions[index+1]] : [positions[index+1],positions[0]];
        const dx = (to[0]-from[0])*rect.width/100, dy = (to[1]-from[1])*rect.height/100;
        // The arrow runs from the centre of one card to the other card's border.
        const inset = Math.min(card.width/Math.abs(dx), card.height/Math.abs(dy))/2;
        const arrow = document.createElement('i');
        arrow.style.left = from[0] + '%';
        arrow.style.top = from[1] + '%';
        arrow.style.width = Math.hypot(dx,dy)*(1-inset)-2 + 'px';
        arrow.style.transform = 'rotate(' + Math.atan2(dy,dx) + 'rad)';
        graph.append(arrow);
    });
}
function select(item) {
    if (current) {
        current.article.hidden = true;
        current.row.removeAttribute('aria-current');
    }
    current = item;
    if (item) {
        item.article.hidden = false;
        if (kind === 'claim') {
            for (const edge of item.edges) edge.li.hidden = !included(edge);
            item.article.querySelector('small').textContent = filter.value ?
                'Showing ' + item.edges.filter(included).length + ' · ' + filter.value : '';
        }
        item.row.setAttribute('aria-current','true');
        const index = $('nav');
        index.scrollTop = item.row.offsetTop - index.clientHeight/2 + item.row.offsetHeight/2;
    }
    $('.back').hidden = !item;
    page = 0;
    draw();
}
function update(preferred) {
    const query = search.value.toLowerCase().trim();
    matches = items.filter(item => {
        if (!item.search.includes(query)) return false;
        if (!filter.value) return true;
        return kind === 'paper' ? item.stage === filter.value :
            item.edges.some(included);
    });
    const label = kind === 'paper' ? 'Paper' : 'Claim';
    $('#results').textContent = label + ' index · ' + matches.length + ' of ' + items.length;
    $('#reset').hidden = !query && !filter.value;
    $('nav').replaceChildren(...matches.map(item => item.row));
    if (!matches.length) $('nav').textContent = 'No matches. Try another word or clear the filters.';
    select(matches.includes(preferred) ? preferred :
        matches.reduce((best, item) => !best || best.edges.length < item.edges.length ? item : best, null));
}
function show(next, preferred) {
    kind = next;
    items = records.filter(r => r.kind === kind);
    const papers = kind === 'paper';
    for (const button of tabs) button.setAttribute('aria-pressed', button.dataset.show === kind);
    search.placeholder = papers ? 'Search papers' : 'Search claims';
    search.setAttribute('aria-label', search.placeholder);
    filter.setAttribute('aria-label', papers ? 'Filter by stage' : 'Filter by relation');
    search.value = '';
    const options = new Set(papers ? items.map(i => i.stage) :
        items.flatMap(i => i.edges.map(edge => edge.relation)));
    filter.replaceChildren(new Option(papers ? 'All stages' : 'All relations', ''));
    for (const value of options) filter.add(new Option(value, value));
    $('#map').textContent = papers ? 'Citation map' : 'Claim map';
    $('#guide').textContent = papers ?
        'Arrows point to cited papers. A citation alone doesn’t imply agreement.' :
        'Claims are paraphrases. Each arrow shows how the agent interprets the connection.';
    update(preferred);
}
function visit(item) {
    if (kind !== item.kind || !matches.includes(item)) show(item.kind, item);
    else select(item);
    item.article.focus({preventScroll:true});
    if (matchMedia('(max-width: 820px)').matches) $('#entries').scrollIntoView();
    else $('.tools').scrollIntoView({block:'nearest'});
}
function remember() {
    // The first paper and search selections also need a destination for Back.
    if (current && location.hash !== '#' + current.id) history.replaceState(null, '', '#' + current.id);
}
if (records.length) {
    for (const item of records) item.article.hidden = true;
    for (const button of tabs) {
        button.disabled = !records.some(item => item.kind === button.dataset.show);
        button.onclick = () => {
            remember();
            show(button.dataset.show);
            if (location.hash !== '#' + current.id) history.pushState(null, '', '#' + current.id);
        };
    }
    search.oninput = () => update(current);
    search.onchange = remember;
    filter.onchange = () => { update(current); remember(); };
    $('#reset').onclick = () => { show(kind); remember(); search.focus(); };
    pages.firstElementChild.onclick = () => { page--; draw(); };
    pages.lastElementChild.onclick = () => { page++; draw(); };
    document.addEventListener('click', event => {
        const link = event.target.closest('a');
        const item = link && all.get(link.hash.slice(1));
        if (!item || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        remember();
        if (location.hash !== link.hash) history.pushState(null, '', link.hash);
        visit(item);
    });
    addEventListener('hashchange', () => {
        const item = all.get(location.hash.slice(1));
        if (item) visit(item);
    });
    $('.tools').hidden = $('#explore').hidden = false;
    document.body.classList.add('live');
    const initial = all.get(location.hash.slice(1));
    show(initial?.kind || 'paper', initial);
    if (initial) visit(initial);
    new ResizeObserver(draw).observe(graph);
}
"""

_CSS = """
:root {
    --ink:#14130f; --paper:#f5f0de; --orange:#ff501b; --blue:#2447df;
    --rule:1px solid #b7b19c; --mono:"Courier New",monospace;
}
* {box-sizing:border-box}
body {
    width:min(92%,1310px); background:var(--paper); color:var(--ink); margin:auto;
    font:16px/1.5 inter,Arial,sans-serif; overflow-wrap:anywhere;
}
h1,h2,h3,p,dl,dd,ul {margin:0}
[hidden] {display:none!important}
a {color:var(--blue); font-weight:650; text-underline-offset:.2em}
a:hover {color:var(--ink)}
:focus-visible {outline:3px solid var(--blue); outline-offset:3px}
article:focus {outline:0}
::selection {background:#ffc39c; color:black}
header,footer,.cover,.tools,.heading,.label,#pages {display:flex; align-items:center; gap:1rem}
header,footer {justify-content:space-between; padding:1rem 0; font-size:.9rem; flex-wrap:wrap}
header a,footer a {color:inherit}
header a:hover,footer a:hover {color:var(--blue)}
header span,h1,#map,.intro h2 {font:400 2rem/1.1 anton,Impact,sans-serif; text-transform:uppercase}
.cover {
    background:var(--orange); gap:3%; padding:1.55rem 3%;
    position:relative; isolation:isolate;
}
h1 {font-size:clamp(3.2rem,7.2vw,6.6rem); letter-spacing:-.03em; flex:none; white-space:nowrap}
.cover p {
    font-size:clamp(1rem,1.8vw,1.55rem); line-height:1.17; font-weight:760;
    letter-spacing:-.03em; border-left:2px solid; padding:.45rem 0 .45rem 3%; text-wrap:balance;
}
.cover img {width:13%; max-width:145px; margin:-1rem 0 -1rem auto}
.label,footer,b,#counter,#pages,#reset {
    font:700 .8rem/1.4 var(--mono); letter-spacing:.015em;
}
.tools {border-bottom:2px solid; padding:1.15rem 0; gap:.7rem; flex-wrap:wrap}
.tools div {display:flex; margin-right:auto}
button,input,select {
    color:inherit; background:none; border:1px solid #918c7b; border-radius:0;
    font:620 .91rem/1.2 inter,Arial,sans-serif; padding:0 .8rem; height:2.7rem;
}
button,select {cursor:pointer}
.tools button {border-color:var(--ink)}
.tools button+button {border-left:0}
button[aria-pressed=true] {background:var(--ink); color:var(--paper)}
button b {margin-left:.5rem}
button[aria-pressed=true] b {color:#ff9157}
button:hover:enabled {color:white; background:var(--blue); border-color:var(--blue)}
button:disabled {opacity:.55; cursor:default}
input {min-width:0; width:min(32%,24rem); font-weight:480}
input::placeholder {color:#595646}
select {max-width:100%}
.spread {margin:1.45rem 0 2.5rem}
.live .spread {display:grid; grid-template-columns:minmax(0,55%) minmax(0,1fr); gap:3%}
.intro {margin:1.5rem 0}
.live .intro,.live #entries>p,.back {display:none}
.back {font-size:.9rem; margin-bottom:.55rem}
#explore,#entries {scroll-margin-top:1rem}
.heading,.label {justify-content:space-between; flex-wrap:wrap; gap:.3em}
#guide {margin:.5rem 0 1rem; font-size:.9rem; max-width:58ch}
#figure {
    border:var(--rule); margin-bottom:1.15rem;
    background:radial-gradient(#cbc4aa .85px,transparent 1px) center / 15px 15px;
}
#selection {display:none}
#graph {position:relative; isolation:isolate; height:clamp(22rem,30vw,27rem)}
.node {
    position:absolute; transform:translate(-50%,-50%); height:24%; width:27%;
    display:flex; flex-direction:column; justify-content:center;
    padding:.3rem .6rem; border:1.5px solid var(--ink); box-shadow:3px 3px var(--ink);
    background:#fffbee; text-decoration:none; color:inherit;
    font-size:clamp(.74rem,1vw,.89rem); line-height:1.2; letter-spacing:-.012em;
}
.node b,.node em {
    font:700 .76rem/1.3 var(--mono); color:var(--blue); white-space:nowrap;
    overflow:hidden; text-overflow:ellipsis;
}
.node span {
    display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;
    overflow:hidden; margin:.2rem 0;
}
#graph[data-size="1"] {height:13rem}
#graph[data-size="1"] .node {width:39%; height:72%; font-size:.94rem}
#graph[data-size="1"] .node span {-webkit-line-clamp:4}
#graph[data-size="2"] .node {width:41%; height:34%; font-size:.91rem}
#graph[data-size="2"] .node span {-webkit-line-clamp:3}
.node em[data-type="contradicts"],.node em[data-type="needs-review"] {color:#a63608}
.node[aria-current] {background:var(--orange)}
.node[aria-current] b {color:inherit}
.node:hover,.node:focus-visible {background:var(--blue); color:white}
.node:is(:hover,:focus-visible) :is(b,em[data-type]) {color:inherit}
#graph i {
    position:absolute; z-index:-1; transform-origin:0 50%; height:2px;
    background:var(--blue); margin-top:-1px;
}
#graph i::after {
    content:""; position:absolute; right:0; top:-4px;
    border:5px solid transparent; border-right:0; border-left:9px solid var(--blue);
}
#pages {justify-content:center; padding-bottom:.75rem}
.heading h3 {margin:.75rem 0}
#reset {border:0; height:2rem; text-decoration:underline}
nav {max-height:24rem; overflow:auto; position:relative}
nav a {display:block; padding:.8rem; border-top:var(--rule); text-decoration:none; color:inherit}
nav a[aria-current] {background:var(--ink); color:var(--paper)}
nav a:hover {background:var(--blue); color:white}
nav a:focus-visible {outline-offset:-4px}
nav a .label {margin-bottom:.35rem}
nav a[aria-current] b {color:#ff9157}
nav a:hover b {color:inherit}
article {border-top:5px solid; padding:.9rem 0 1.5rem; scroll-margin-top:1rem}
article:target {border-color:var(--orange)}
.label b,.label strong {color:var(--blue); text-transform:uppercase}
article h2 {
    font-size:clamp(1.45rem,2.1vw,2.06rem); line-height:1.14; letter-spacing:-.04em;
    margin:.6em 0; text-wrap:balance;
}
article h3,.heading h3 {font-size:1.12rem; letter-spacing:-.025em}
article h3 {margin:1.5rem 0 .55rem}
article small {display:block; color:var(--blue)}
dl {display:grid; grid-template-columns:6rem minmax(0,1fr); margin:1rem 0}
dt,dd {border-top:var(--rule); padding:.5rem 0; font-size:.91rem}
dt {font-weight:730}
dd,.note,article h2 {white-space:pre-line}
ul {list-style:none; padding:0}
li {padding:.8rem 0; border-top:var(--rule)}
li strong {font-size:.92rem; margin-right:.2rem}
a b {color:inherit; text-decoration:none; display:inline-block; margin-right:.25rem}
.pairs .label {justify-content:start; font-size:.92rem}
.pairs .label b {padding:.15rem .4rem; background:var(--ink); color:var(--paper)}
.note {margin:.85rem 0; padding-left:.75rem; border-left:4px solid var(--orange)}
.pairs li>a {font-size:1.1rem}
.source {margin-top:.65rem; font-size:.91rem}
.source a {color:inherit; font-weight:560}
.source a:hover {color:var(--blue)}
footer {border-top:2px solid}
@media screen and (max-width:820px) {
    .live .spread {display:block}
    #entries {margin-top:1.5rem}
    .back {display:inline-block}
    nav {max-height:12rem}
    .cover img {width:19%}
    input {flex:1}
}
@media screen and (max-width:590px) {
    body {width:93%}
    header {padding:.85rem 0; font-size:.82rem}
    header span {font-size:1.75rem}
    .cover {display:block; padding:1rem 1.1rem}
    .cover img {position:absolute; top:.35rem; right:.85rem; width:4.7rem; margin:0}
    .cover p {border:0; padding:.85rem 0 0}
    .tools div {width:100%}
    .tools button {flex:1}
    .tools {gap:.6rem; padding:.95rem 0}
    input,select {font-size:1rem; padding:0 .5rem}
    select {max-width:47%}
    .spread {margin:1.1rem 0}
    #map {font-size:1.7rem}
    #selection {display:block; font-weight:700; padding:.7rem; background:var(--paper); overflow-wrap:anywhere}
    #graph {height:21rem}
    .node {padding:.3rem; width:28%; font-size:.73rem; box-shadow:2px 2px var(--ink)}
    #graph:is([data-size="1"],[data-size="2"]) .node {font-size:.81rem}
    .node b,.node em {font-size:.71rem}
}
@page {
    size:A4; margin:17mm;
    @bottom-left {content:"PET THEORY     /     LIBRARY"; font:8pt monospace}
    @bottom-right {content:counter(page) "   /   " counter(pages); font:8pt monospace}
}
@media print {
    :root {font-size:10pt}
    body {background:white; color:black; width:auto}
    .tools,#explore,.cover img,header a,footer a,article small {display:none}
    .live .spread,.live .intro,.live #entries>p,article[hidden],li[hidden] {display:block!important}
    .cover {background:none; padding:0}
    header,footer {display:none}
    h1 {font-size:24pt}
    .intro,.live .spread {margin:1rem 0}
    article {padding:.6rem 0; border-top:2px solid black}
    article h2 {font-size:14pt; margin:.4rem 0}
    article h3 {margin:.8rem 0 .4rem}
    dl,.note,.source {margin:.4rem 0}
    li {padding:.45rem 0}
    dt,dd {padding:.28rem 0}
    h2,h3,.intro,.label,.source {break-after:avoid}
    dl,li {break-inside:avoid}
    .pairs .label b {color:black; background:none}
    a {color:black; text-decoration:none}
}
"""
