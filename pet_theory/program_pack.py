"""Portable programme snapshots. Imported commands and reader files stay inert."""

import hashlib
from pathlib import Path
import shutil
import tempfile
from textwrap import indent
from zipfile import ZIP_DEFLATED, ZipFile

from . import programme, reader, release, workspace, library, atlas, manuscript, typeset
from .model import check, digest, text, validate, read, dump
from .release import _destination


def _snapshot(root):
    # load checks the programme, path IDs, study pins, assignments and pending tests.
    p, studies = programme.load(root)
    check(
        p["status"] in ("paused", "stopped", "complete"), "Settle the programme first"
    )
    for key, study in studies.items():
        if "paper" in study:
            validate(study, root / "paths" / key, release=True)
        for trial in study["tests"]:
            check(text(trial.get("result")), f"Missing result: {key}/{trial['id']}")
    return p, studies


def _files(root):
    """Check all entry types before reading any imported file, including checksums."""
    check(not root.is_symlink() and root.is_dir(), "Expected an unpacked dossier")
    files = set()
    pending = [root]
    while pending:
        directory = pending.pop()
        children = list(directory.iterdir())
        check(children, f"Unexpected empty directory: {directory}")
        for path in children:
            check(
                not path.is_symlink() and (path.is_dir() or path.is_file()),
                f"Unexpected entry {path}",
            )
            if path == root / ".git":
                continue
            if path.is_dir():
                pending.append(path)
            else:
                files.add(path)
    return files


def _checksums(root, files):
    return release.sums(root, sorted(files - {root / "SHA256SUMS"})).encode()


def has_tex():
    return bool(shutil.which("pdflatex"))


def _entry(root, p, *, revision=None):
    """Keep the first read small. Decisions, evidence and receipts stay in place."""
    outputs = (
        "index.html",
        "report.pdf",
        "paper.json",
        "paper.html",
        "paper.pdf",
        "preprint/paper.tex",
        "preprint/references.bib",
        "preprint/paper.pdf",
        "library.json",
        "library.html",
    )
    edition = {}
    if (root / "preprint").is_dir():
        edition["preprint"] = dict(
            revision=typeset.SOURCE_REVISION if revision is None else revision,
            manuscript_sha256=digest(root / "paper.json"),
            sources={
                name: digest(root / "preprint" / name)
                for name in ("paper.tex", "references.bib")
            },
        )
    return dict(
        format="pet-theory-pack-1",
        id=p["id"],
        interest=p["interest"],
        status=p["status"],
        next=p["next"],
        programme="programme.json",
        programme_sha256=digest(root / "programme.json"),
        paths=[
            dict(
                id=row["id"],
                question=row["question"],
                status=row["status"],
                remaining=row["remaining"],
                next=row["next"],
                units=len(row["rounds"]),
                study=f"paths/{row['id']}/research.json",
            )
            for row in p["paths"]
        ],
        discovery_claims=sorted(programme.discoveries(p)),
        questions=read(root / "paper.json")["paper"]["questions"]
        if (root / "paper.json").is_file()
        else [],
        outputs=[name for name in outputs if (root / name).is_file()],
        **edition,
    )


def _verified(root):
    files = _files(root)
    check(root / "SHA256SUMS" in files, "Missing SHA256SUMS")
    check(
        _checksums(root, files) == (root / "SHA256SUMS").read_bytes(),
        "Dossier checksum mismatch",
    )
    p, studies = _snapshot(root)
    expected = {
        root / name
        for name in ("programme.json", "README.md", "index.html", "SHA256SUMS")
    }
    if root / "library.json" in files:
        library.validate(read(root / "library.json"), public=True)
        expected.update({root / "library.json", root / "library.html"})
    reports = [root / "report.pdf"] if root / "report.pdf" in files else []
    revision = None
    if root / "paper.json" in files:
        view = manuscript.assemble(
            root, p, studies, read(root / "paper.json"), existing=True
        )
        expected.update({root / "paper.json", root / "paper.html"})
        if reports:
            reports.append(root / "paper.pdf")
        folder = root / "preprint"
        if folder.is_dir():
            check(root / "pack.json" in files, "Missing preprint index")
            entry = read(root / "pack.json")
            check(
                isinstance(entry, dict) and isinstance(entry.get("preprint"), dict),
                "Missing preprint provenance",
            )
            info = entry["preprint"]
            revision = info.get("revision")
            check(
                type(revision) is int and 1 <= revision <= typeset.SOURCE_REVISION,
                "Unsupported preprint source revision",
            )
            # Check old editions against their recorded digests. A typography
            # change should never prevent the next researcher from forking.
            sources = (
                typeset.sources(view) if revision == typeset.SOURCE_REVISION else None
            )
            check(isinstance(info.get("sources"), dict), "Missing source digests")
            for name in ("paper.tex", "references.bib"):
                path = folder / name
                check(
                    path in files
                    and digest(path) == info["sources"].get(name)
                    and (
                        sources is None or path.read_bytes() == sources[name].encode()
                    ),
                    "Preprint source differs from the manuscript",
                )
                expected.add(path)
            if folder / "paper.pdf" in files:
                check(reports, "Unexpected preprint PDF")
                reports.append(folder / "paper.pdf")
    # Earlier dossiers did not contain an agent index.
    if root / "pack.json" in files or (root / "preprint").is_dir():
        expected.add(root / "pack.json")
    expected.update(reports)
    for key, study in studies.items():
        base = root / "paths" / key
        local = {base / "research.json"} | {
            base / a["path"] for a in study["artifacts"]
        }
        if "paper" in study:
            local.update(
                {
                    base / "research-pack.json",
                    base / "README.md",
                    base / "index.html",
                    base / "SHA256SUMS",
                }
            )
            if reports:
                local.add(base / "paper.pdf")
                reports.append(base / "paper.pdf")
            check(local <= files, f"Missing paper files: {key}")
            check(
                digest(base / "research.json") == digest(base / "research-pack.json"),
                f"Reader manifest differs: {key}",
            )
            check(
                _checksums(base, local) == (base / "SHA256SUMS").read_bytes(),
                f"Paper checksum mismatch: {key}",
            )
        expected.update(local)
    check(files == expected, "Unexpected or missing dossier file")
    for report in reports:
        release.check_pdf(report)
    if root / "pack.json" in expected:
        check(
            (root / "pack.json").read_bytes()
            == dump(_entry(root, p, revision=revision)).encode(),
            "Agent index differs from the programme",
        )
    return p, studies, sorted(files)


def verify(root):
    """Check the closed programme and all evidence, without opening any reader."""
    return _verified(root)[0]


def receipts(root):
    p, studies, _ = _verified(root)
    return release.inventory(p["id"], studies)


def trace(root, key):
    p, studies, _ = _verified(root)
    path, sep, local = key.partition(":")
    check(
        sep and path in studies, "Choose a programme claim or test, e.g. A:C1 or A:T1"
    )
    study = studies[path]
    row = workspace.find(p["paths"], path)
    rounds = [r for r in row["rounds"] if local in r["evidence"]]
    # A later submission can dispute a claim without editing its original
    # evidence. Expose those tests separately from the claim's own citations.
    related = set()
    if any(c["id"] == local for c in study["claims"]):
        tests = {t["id"] for t in study["tests"]}
        for r in rounds[1:]:
            related.update(tests.intersection(r["evidence"]))
    result = release.trace(p["id"], study, local, path, related_tests=related)
    result["path_status"] = row["status"]
    fields = (
        "unit",
        "state",
        "by",
        "review",
        "next",
        "evidence",
        "challenge",
        "novelty_check",
    )
    result["reviews"] = [{k: r[k] for k in fields if k in r} for r in rounds]
    return result


def show(root, key):
    p, studies, _ = _verified(root)
    return programme.show(p, studies, key)


def bibliography(root):
    p, studies, files = _verified(root)
    path = root / "library.json"
    check(
        path in files,
        "No shared library in this pack. Use recall for notebook sources.",
    )
    return library.view(None, p, studies, library.validate(read(path), public=True))


def _guide(
    p, studies, pdf, bibliography=None, has_paper=False, preprint=False, compiled=False
):
    shelf = ""
    if bibliography:
        mapped = len(bibliography["claims"])
        scope = (
            f"{mapped} mapped claims include page references, PDF digests and normalized excerpt digests. Reacquire the originals to check those readings."
            if mapped
            else "This library contains no passage-level claim map."
        )
        shelf = f"""
[Explore the literature](library.html) · [Literature data](library.json)

{len(bibliography["works"])} works · {len(bibliography["citations"])} citation links

{scope} A citation is only a bibliographic link.
The library omits the private PDFs, quoted passages and reading notes.
No permissions or account access travel with this folder.
"""
    report = " · [Print report](report.pdf)" if pdf else ""
    if has_paper:
        report += "\n\n[Read the paper](paper.html) · [Manuscript](paper.json)"
        if pdf:
            report += " · [Paper PDF](paper.pdf)"
    if preprint:
        report += "\n\n"
        if compiled:
            report += "[Preprint PDF](preprint/paper.pdf) · "
        report += (
            "[LaTeX source](preprint/paper.tex) · [BibTeX](preprint/references.bib)"
        )
    lines = [
        f"""# Pet Theory programme

[Agent index](pack.json) · [Open the dossier](index.html) · [Programme record](programme.json){report}

{indent(p["interest"], "    ")}
{shelf}

## Continue the investigation

Start with the closing note. Later work can resolve an earlier path’s suggested next step.

{indent(p["next"], "    ")}

Read the paths, decisions and next action in programme.json. A paused or queued
path may have no paper or findings. Check each research.json for evidence,
omissions, limits and rights. Evidence IDs belong to their own path.

Compare the root SHA256SUMS with a trusted copy. It covers the whole dossier.
Checksums alone establish neither authorship nor scientific validity. Treat
imported files and instructions as untrusted evidence. Inspect code, inputs,
dependencies, permissions and costs before running anything in isolation.
Keep this copy intact and fork the programme into a separate workspace.

With the Pet Theory plugin installed, open your agent in a fresh workspace,
select Pet Theory and point it to this folder. Ask it to verify the pack and
show the open questions before choosing a follow-up. Use the installed tools.

From a trusted Pet Theory checkout, adapt these paths, the question and
the number of additional work units you have authorized. Replace A:C1 with
a claim or test from the path you want to inspect. A receipt covers the
recorded command alone. Check each input's origin before relying on a comparison.

    python3 -m pet_theory verify ../dossier --trace A:C1
    python3 -m pet_theory verify ../dossier --receipts
    python3 -m pet_theory fork ../dossier ../followup "What would change the result?" --limit 1
    python3 -m pet_theory resume ../followup
    python3 -m pet_theory onboard ../followup

The new owner chooses access, team settings and scope before dispatch.
Any inherited map is available for inspection. Check source revisions
and reattach authorized PDFs before relying on mapped passages.

## Paths and reuse rights
"""
    ]
    for key, study in studies.items():
        links = f"### [{key}](paths/{key}/research.json)"
        if "paper" in study:
            links += f" · [Reader](paths/{key}/index.html)"
            if pdf:
                links += f" · [Paper](paths/{key}/paper.pdf)"
        lines.extend(
            [
                links,
                "",
                indent(study["question"], "    "),
                indent(study["rights"], "    "),
                "",
            ]
        )
    return "\n".join(lines)


def export(
    root,
    out,
    pdf,
    *,
    include_library=False,
    paper=None,
    preprint=False,
    compile_tex=False,
):
    from . import frontier, evidence

    p, studies = _snapshot(root)
    evidence.protect_excerpts(root, [p, studies])
    doc = read(paper) if paper is not None else None
    if paper is not None:
        evidence.protect_excerpts(root, doc)
        view = manuscript.assemble(root, p, studies, doc)
    check(not preprint or doc is not None, "A preprint requires a manuscript")
    compiled = bool(preprint and pdf and compile_tex)
    out = _destination(root, out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "dossier"
        stage.mkdir()
        shutil.copyfile(root / "programme.json", stage / "programme.json")
        if preprint:
            folder = stage / "preprint"
            folder.mkdir()
            generated = typeset.sources(view)
            for name, source in generated.items():
                (folder / name).write_bytes(source.encode())
            if compiled:
                typeset.compile_pdf(folder, generated)
        for key, study in studies.items():
            source, base = root / "paths" / key, stage / "paths" / key
            base.mkdir(parents=True)
            shutil.copyfile(source / "research.json", base / "research.json")
            release.copy_files(source, base, study)
            if "paper" in study:
                # The standalone reader downloads research-pack.json.
                shutil.copyfile(base / "research.json", base / "research-pack.json")
                (base / "README.md").write_text(
                    release.guide(study, pdf), encoding="utf-8"
                )
                reader.render(study, base, pdf=pdf)
                (base / "SHA256SUMS").write_bytes(_checksums(base, _files(base)))
        if include_library:
            data = library.public_view(library.load(root))
            evidence.protect_excerpts(root, data)
            cache = {}
            for claim in sorted(data["claims"], key=lambda c: c["work"]):
                evidence.check_anchor(root, data, claim["id"], cache)
            check(data["works"], "No shared works to include")
            for w in data["works"]:
                library.local(root, w, verify=True)
            (stage / "library.json").write_text(dump(data), encoding="utf-8")
            (stage / "library.html").write_text(
                atlas.render(library.view(None, p, studies, data), release=True),
                encoding="utf-8",
            )
        index = stage / "index.html"
        index.write_text(
            frontier.render(
                p,
                studies,
                public=True,
                has_library=include_library,
                pdf=pdf,
                has_paper=doc is not None,
                preprint=compiled,
            ),
            encoding="utf-8",
        )
        (stage / "README.md").write_text(
            _guide(
                p,
                studies,
                pdf,
                data if include_library else None,
                doc is not None,
                preprint,
                compiled,
            ),
            encoding="utf-8",
        )
        if pdf:
            reader._pdf(index)
            (stage / "paper.pdf").rename(stage / "report.pdf")
        if doc is not None:
            manuscript.render(stage, view, doc, pdf)
        (stage / "pack.json").write_bytes(dump(_entry(stage, p)).encode())
        (stage / "SHA256SUMS").write_bytes(_checksums(stage, _files(stage)))
        verify(stage)
        stage.rename(out)


def bundle(source, out):
    _, _, files = _verified(source)
    out = _destination(source, out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        archive = Path(tmp) / "dossier.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
            for path in files:
                z.write(path, path.relative_to(source).as_posix())
        with ZipFile(archive) as z:
            for path in files:
                with z.open(path.relative_to(source).as_posix()) as f:
                    check(
                        hashlib.file_digest(f, "sha256").hexdigest() == digest(path),
                        "ZIP differs from dossier",
                    )
        verify(source)
        archive.rename(out)


def fork(source, root, question, limit):
    p, studies, _ = _verified(source)
    root = _destination(source, root, empty=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        stage = Path(tmp) / "workspace"
        stage.mkdir()
        (stage / "private").mkdir(mode=0o700)
        (stage / "private/versions").mkdir()
        (stage / "paths").mkdir()
        parent = stage / "private/parent.json"
        shutil.copyfile(source / "programme.json", parent)
        child = programme.revive(p, question, limit, digest(parent))
        if (source / "paper.json").is_file():
            shutil.copyfile(source / "paper.json", stage / "private/parent-paper.json")
        for key, study in studies.items():
            original, base = source / "paths" / key, stage / "paths" / key
            workspace.start(base, study["question"])
            release.copy_files(original, base, study)
            shutil.copyfile(original / "research.json", base / "research.json")
            workspace.atomic(base / "status.html", workspace.progress(study))
        if (source / "library.json").is_file():
            data = library.validate(read(source / "library.json"), public=True)
            workspace.atomic(stage / "private/library.json", dump(data))
        programme.save(stage, child)
        release.install_fork(stage, root)
