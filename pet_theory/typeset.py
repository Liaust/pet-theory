"""Generate a self-contained preprint from a resolved programme manuscript."""

import os
from pathlib import Path
import re
import shutil
import string
import subprocess
from tempfile import TemporaryDirectory
import unicodedata
from urllib.parse import quote

from .model import check

# Increment when the same manuscript would emit different source bytes.
SOURCE_REVISION = 1


# Only generated tokens enter TeX. In particular, never put raw braces, carets
# (TeX's ^^ notation) or even a user-chosen control word into the output.
_ESCAPE = {
    **{c: "\\" + c for c in "#$%&_"},
    "\\": r"\textbackslash{}",
    "{": r"\textbraceleft{}",
    "}": r"\textbraceright{}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    "|": r"\textbar{}",
    "…": r"\ldots{}",
    "§": r"\S{}",
    "–": "--",
    "—": "---",
    "·": r"\textperiodcentered{}",
    "°": r"\textdegree{}",
}
_GLYPH = dict(
    zip(
        "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩ",
        "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi "
        "rho sigma tau upsilon phi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma "
        "Upsilon Phi Psi Omega".split(),
        strict=True,
    )
)
_GLYPH.update(
    dict(
        zip(
            "≤≥≠≈≡∼≃±∓×÷⋅∞∂∇∑∏∫∈∉∋⊆⊇⊂⊃∪∩∅∀∃¬∧∨⇒⇔→←↦↔⌊⌋⌈⌉⊥⊤∝∴∠⊕⊗⋯µ′∆♾√∖∬∮↗⟨⟩ϕϵϑς≅≪≫",
            "leq geq neq approx equiv sim simeq pm mp times div cdot infty partial nabla "
            "sum prod int in notin ni subseteq supseteq subset supset cup cap emptyset "
            "forall exists neg land lor Rightarrow Leftrightarrow to leftarrow mapsto "
            "leftrightarrow lfloor rfloor lceil rceil bot top propto therefore angle oplus "
            "otimes cdots mu prime Delta infty surd setminus iint oint nearrow "
            "langle rangle varphi varepsilon vartheta varsigma cong ll gg".split(),
            strict=True,
        )
    )
)
_MATH = {k: "\\" + v + " " for k, v in _GLYPH.items()}
_MATH.update({k: r"\mathbb{" + v + "}" for k, v in zip("ℕℤℚℝℂ", "NZQRC")})
_MATH.update(dict(zip("οΑΒΕΖΗΙΚΜΝΟΡΤΧ", "oABEZHIKMNOPTX", strict=True)))
_MATH["−"] = "-"
_ESCAPE.update({k: r"\ensuremath{" + v.rstrip() + "}" for k, v in _MATH.items()})
_SCRIPTS = {"^": "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ", "_": "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₙᵢ"}
_DIGITS = str.maketrans("".join(_SCRIPTS.values()), "0123456789+-=()ni" * 2)
_SYMBOLS = set(_GLYPH.values()) | set(
    "le ge ne dots ldots vdots ddots quad qquad "
    "sup inf max min log ln exp lim limsup liminf sin cos tan det dim gcd mod bmod "
    "gets implies iff nexists varnothing circ ast star bigcup bigcap mid wedge vee "
    "parallel nsubseteq triangle dotsb colon vert Vert".split()
)
_ONE = set(
    "sqrt mathbb mathcal mathrm mathsf mathbf mathit hat bar vec overline underline operatorname".split()
)
_TWO = {"frac", "tfrac", "dfrac", "binom"}


def _scripts(raw, math):
    for mark, chars in _SCRIPTS.items():
        name = (
            mark
            if math
            else (r"\textsuperscript" if mark == "^" else r"\textsubscript")
        )
        raw = re.sub(
            "[" + chars + "]+",
            lambda m: name + "{" + m[0].translate(_DIGITS) + "}",
            raw,
        )
    return raw


def _text(raw):
    def word(token):
        # Preserve long identifiers exactly, allowing breaks without hyphens.
        chunks = [token] if len(token) < 36 else re.findall(r".{1,16}", token)
        return r"\allowbreak{}".join(
            _scripts("".join(_ESCAPE.get(c, c) for c in chunk), False)
            for chunk in chunks
        )

    return re.sub(
        r"\S+",
        lambda m: word(m[0]),
        re.sub(r"\s+", " ", unicodedata.normalize("NFC", raw)),
    )


def _math(raw):
    """Parse atoms and scripts. Commands with arguments require explicit groups."""
    tokens = re.findall(r"\\[a-zA-Z]+|\\.|[^\s]", _scripts(raw, True))
    tokens.reverse()

    def atom(depth, group=False):
        check(tokens and depth < 16, "Missing or deeply nested math expression")
        token = tokens.pop()
        if token == "{":
            inner = expression(depth + 1)
            check(tokens and tokens.pop() == "}", "Unbalanced math braces")
            return "{" + inner + "}"
        check(not group, "Use braces around each math command argument")
        if token in _MATH:
            return _MATH[token]
        if token in (r"\{", r"\}", r"\,", r"\!", r"\;", r"\:", r"\%", r"\ "):
            return token
        if token.startswith("\\"):
            name = token[1:]
            if name in _SYMBOLS:
                return token + " "
            if name in _TWO:
                return token + atom(depth, True) + atom(depth, True)
            if name in _ONE:
                return token + atom(depth, True)
        check(
            re.fullmatch(r"[a-zA-Z0-9+.,:/=<>|;!()*?\[\]-]", token),
            f"Unsupported math token {token!r}",
        )
        return token

    def expression(depth):
        parts = []
        while tokens and tokens[-1] != "}":
            parts.append(atom(depth))
            seen = set()
            while tokens and tokens[-1] in ("_", "^", "'"):
                mark = tokens.pop()
                script = "_" if mark == "_" else "^"
                check(script not in seen, "Repeated math script")
                seen.add(script)
                value = r"\prime" if mark == "'" else atom(depth)
                parts.append(script + "{" + value + "}")
        check(parts, "Empty math expression")
        return "".join(parts)

    result = expression(0)
    check(not tokens, "Unbalanced math braces")
    return result


def _prose(raw, plain=_text, *, display=False):
    """Handle literal text outside paired inline or standalone display math."""
    result = []
    opened = None
    start = 0
    for m in re.finditer(r"\\([()\[\]])", raw):
        if opened is None:
            check(m[1] in "([", "Unexpected closing math delimiter")
            result.append(plain(raw[start : m.start()]))
            opened = m[1]
        else:
            body = _math(raw[start : m.start()])
            if opened == "[":
                check(
                    m[1] == "]"
                    and display
                    and len(result) == 1
                    and not result[0]
                    and m.end() == len(raw),
                    r"Put \[...\] on its own paragraph in a section",
                )
                result.append("\\[\n" + body + "\n\\]")
            else:
                check(m[1] == ")", "Mismatched math delimiters")
                result.append(r"\(" + body + r"\)")
            opened = None
        start = m.end()
    check(opened is None, "Unclosed math delimiter")
    return "".join(result) + plain(raw[start:])


def _paragraphs(raw):
    return re.split(r"\n\s*\n", raw.strip())


def validate_math(paper: dict) -> None:
    """Check authored mathematics without requiring a TeX installation."""
    for text in (
        paper["title"],
        *_paragraphs(paper["abstract"]),
        *paper["limitations"],
        *paper["questions"],
    ):
        _prose(text)
    for section in paper["sections"]:
        _prose(section["title"])
        for paragraph in _paragraphs(section["body"]):
            _prose(paragraph, display=True)


_PREAMBLE = r"""% Run pdflatex twice. The bibliography is embedded for portability.
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{amsmath,amssymb,color}
\usepackage[margin=30mm,top=27mm,bottom=29mm]{geometry}
\IfFileExists{microtype.sty}{\usepackage{microtype}}{}
\definecolor{ink}{rgb}{0.09,0.28,0.43}
\usepackage[colorlinks=true,linkcolor=ink,citecolor=ink,urlcolor=ink]{hyperref}
\urlstyle{same}
\Urlmuskip=0mu plus 1mu
\setlength{\emergencystretch}{2em}
\setlength{\parindent}{1.4em}
\linespread{1.06}
\clubpenalty=10000
\widowpenalty=10000
\raggedbottom"""
_CITATION = re.compile(
    r"\[([ \t]*[\w-]+:[\w-]+(?:[ \t]*,[ \t]*[\w-]+:[\w-]+)*[ \t]*)\]"
)
_STATEMENT = re.compile(
    r"((?:Theorem|Lemma|Proposition|Corollary|Definition|Conjecture) \d+(?:\.\d+)*\.)\s+(.+)",
    re.S,
)


def _paragraph(raw, plain):
    if match := _STATEMENT.fullmatch(raw):
        statement = _prose(match[2], plain)
        return (
            r"\medskip\noindent\textbf{"
            + match[1]
            + r"}\enspace\emph{"
            + statement
            + r"}\par\medskip"
        )
    return _prose(raw, plain, display=True)


def _source_key(item):
    url = item.get("url", "")
    return item["title"], url, item.get("sha256") or url or item["locator"]


def _references(sources, order):
    """Combine duplicate editions, retaining distinct page and section locators."""
    grouped = {}
    for item in sources:
        key = _source_key(item)
        locators = grouped.setdefault(key, [])
        order.setdefault(key, f"ref{len(order) + 1}")
        if item["locator"] not in locators:
            locators.append(item["locator"])

    bib = []
    entries = [r"\begin{thebibliography}{" + str(len(grouped)) + r"}\raggedright"]
    for key, label in order.items():
        title, url, _ = key
        locators = grouped[key]
        title = _text(title)
        locator = " ".join(
            _text(x) if x.endswith((".", "!", "?")) else _text(x) + "."
            for x in locators
        )
        entry = r"\bibitem{" + label + r"} \emph{" + title + r"}\par " + locator
        fields = [
            "key = {" + label + "}",
            "title = {{" + title + "}}",
            "note = {" + locator + "}",
        ]
        if url:
            # Keep TeX delimiters and ^^ notation out of verbatim URL syntax.
            safe = quote(url, safe=":/?#[]@!$&'()*+,;=%")
            link = r"\url{" + safe + "}"
            if re.search(r"[\w-]{36}", safe):
                breaks = "".join(
                    r"\do" + "\\" + c for c in string.ascii_letters + string.digits
                )
                link = r"{\def\UrlBreaks{" + breaks + "}" + link + "}"
            elif len(safe) <= 56:
                # Keep short URLs intact without putting them in a macro argument.
                link = r"{\def\UrlBreaks{}\def\UrlBigBreaks{}" + link + "}"
            entry += "\n" + link
            fields.append("url = {" + safe + "}")
        entries.append(entry)
        bib.append("@misc{" + label + ",\n  " + ",\n  ".join(fields) + "\n}\n")
    entries.append(r"\end{thebibliography}")
    return "\n\n".join(entries), "\n".join(bib)


def _code(raw):
    return r"\texttt{" + _text(raw) + "}"


def _note(kind, item):
    if kind == "artifacts":
        path = item["id"].partition(":")[0]
        return (
            _code(f"paths/{path}/" + item["path"])
            + r"\enspace "
            + _text(item["description"])
        )
    status = r"\emph{" + _text(item["status"]) + r"}. "
    if kind == "claims":
        return (
            status + _text(item["text"]) + r" \emph{Limits.} " + _text(item["limits"])
        )
    return (
        status
        + r"\emph{Hypothesis.} "
        + _text(item["hypothesis"])
        + r" \emph{Result.} "
        + _text(item.get("result", item["status"]))
    )


def sources(view: dict) -> dict[str, str]:
    """Turn a validated manuscript into portable sources, with no external reads."""
    paper = view["paper"]
    labels = {item["id"]: _source_key(item) for item in view["sources"]}
    order = {}
    records = {
        row["id"]: (kind, row)
        for kind in ("claims", "tests", "artifacts")
        for row in view[kind]
    }
    notes = {}

    def link(key):
        n = str(notes.setdefault(key, len(notes) + 1))
        return r"\hyperlink{note" + n + "}{" + n + "}"

    def plain(raw):
        parts = _CITATION.split(raw)
        output = [_text(parts[0])]
        for group, rest in zip(parts[1::2], parts[2::2]):
            keys = [k.strip() for k in group.split(",")]
            refs = dict.fromkeys(
                order.setdefault(labels[k], f"ref{len(order) + 1}")
                for k in keys
                if k in labels
            )
            evidence = [link(k) for k in keys if k in records]
            if refs or evidence:
                if output[-1].endswith(" "):
                    output[-1] = output[-1][:-1] + ("~" if refs else "")
                if refs:
                    output.append(r"\cite{" + ",".join(refs) + "}")
                if evidence:
                    if rest and rest[0] in ".,;:!?":
                        output.append(rest[0])
                        rest = rest[1:]
                    else:
                        output.append(r"\,")
                    output.append(r"\textsuperscript{" + ",".join(evidence) + "}")
            else:
                output.append(_text("[" + group + "]"))
            output.append(_text(rest))
        return "".join(output)

    lines = [
        _PREAMBLE,
        r"\hypersetup{pdftitle={"
        + _text(paper["title"])
        + r"},pdfauthor={"
        + _text(", ".join(paper["authors"]))
        + "}}",
        r"\begin{document}",
        r"\begin{center}",
        r"{\small\scshape Preprint\par}",
        r"\medskip",
        r"{\LARGE\bfseries " + _prose(paper["title"]) + r"\par}",
        r"\medskip",
        r"{\normalsize "
        + r" \enspace\textperiodcentered{}\enspace ".join(map(_text, paper["authors"]))
        + r"\par}",
        r"\end{center}",
        r"\begin{abstract}\noindent",
        "\n\n".join(_prose(x, plain) for x in _paragraphs(paper["abstract"])),
        r"\end{abstract}",
    ]
    for section in paper["sections"]:
        lines.append(r"\section{" + _prose(section["title"]) + "}")
        lines.extend(_paragraph(x, plain) + "\n" for x in _paragraphs(section["body"]))
    for key, title in (("limitations", "Limitations"), ("questions", "Open questions")):
        if paper[key]:
            lines.extend([r"\section*{" + title + "}", r"\begin{itemize}"])
            lines.extend(r"\item{} " + _prose(text, plain) for text in paper[key])
            lines.append(r"\end{itemize}")

    bibliography, bib = _references(view["sources"], order)
    lines.extend([r"\small", bibliography])
    if view.get("formal"):
        lines.extend(
            [
                r"\section*{Formalization}",
                "The authors report the scope of each declaration. This export performs no Lean check.",
                r"\begin{itemize}",
            ]
        )
        for row in view["formal"]:
            lines.append(
                r"\item "
                + _code(row["declaration"])
                + " covers claim "
                + link(row["claim"])
                + " ("
                + _text(row["coverage"])
                + " coverage). "
                + "See file "
                + link(row["artifact"])
                + r". \emph{Limits.} "
                + _text(row["limits"])
            )
        lines.append(r"\end{itemize}")

    if notes:
        lines.extend(
            [
                r"\section*{Evidence notes}",
                "Superscripts identify records in the accompanying research pack.",
                r"\begin{enumerate}",
            ]
        )
        for key, n in notes.items():
            kind, item = records[key]
            label = {"claims": "Claim", "tests": "Test", "artifacts": "File"}[kind]
            lines.append(
                r"\item \hypertarget{note"
                + str(n)
                + r"}{\textbf{"
                + label
                + " "
                + _text(key)
                + r"}}\enspace "
                + _note(kind, item)
            )
        lines.append(r"\end{enumerate}")
    lines.append(r"\end{document}")
    return {"paper.tex": "\n".join(lines) + "\n", "references.bib": bib}


def compile_pdf(folder: Path, generated: dict[str, str]) -> None:
    """Compile fresh sources(view) output. Never load a pack's files or configuration."""
    compiler = shutil.which("pdflatex")
    if not compiler:
        raise RuntimeError(
            "LaTeX PDF export needs pdflatex. Install TeX Live or export sources only."
        )
    with TemporaryDirectory() as work:
        root = Path(work)
        (root / "paper.tex").write_text(generated["paper.tex"], encoding="utf-8")
        env = dict(
            PATH=os.environ.get("PATH", os.defpath),
            HOME=work,
            openin_any="p",
            openout_any="p",
        )
        command = [
            os.path.abspath(compiler),
            "-no-shell-escape",
            "-no-parse-first-line",
            "-halt-on-error",
            "-interaction=nonstopmode",
            "-file-line-error",
            "paper.tex",
        ]
        for _ in range(2):
            try:
                result = subprocess.run(
                    command,
                    cwd=work,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=60,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("pdflatex timed out") from exc
            if result.returncode:
                error = result.stdout.decode(errors="replace")[-800:]
                raise RuntimeError("pdflatex failed. " + error)
        pdf = root / "paper.pdf"
        content = pdf.read_bytes() if pdf.is_file() else b""
        if not content.startswith(b"%PDF-") or not content.rstrip().endswith(b"%%EOF"):
            raise RuntimeError("pdflatex did not produce a PDF")
        with (folder / "paper.pdf").open("xb") as dst:
            dst.write(content)
