"""A release is a new, checked snapshot. No shell execution on verification or fork."""

import hashlib
from pathlib import Path
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from .model import (
    REPLAY,
    artifact_path,
    check,
    digest,
    dump,
    evidence_ids,
    read,
    validate,
)
from .workspace import atomic, save, start


def verify(root):
    check(not root.is_symlink() and root.is_dir(), "Expected an unpacked research pack")
    paths = []
    for top in root.iterdir():
        if top.name == ".git":
            continue
        for f in (top, *top.rglob("*")):
            check(
                not f.is_symlink() and (f.is_file() or f.is_dir()),
                f"Unexpected entry {f}",
            )
            if f.is_file() and f != root / "SHA256SUMS":
                paths.append(f)
    paths.sort()
    check((root / "SHA256SUMS").is_file(), "Missing SHA256SUMS")
    check(
        sums(root, paths) == (root / "SHA256SUMS").read_text(encoding="utf-8"),
        "Pack checksum mismatch",
    )
    p = validate(read(root / "research-pack.json"), root, release=True)
    expected = {"index.html", "research-pack.json", "README.md"} | {
        a["path"] for a in p["artifacts"]
    }
    if (root / "research.json").is_file():
        check(
            digest(root / "research.json") == digest(root / "research-pack.json"),
            "Conflicting study manifests",
        )
        expected.add("research.json")
    if (root / "paper.pdf").is_file():
        expected.add("paper.pdf")
    check(
        {f.relative_to(root).as_posix() for f in paths} == expected,
        "Unexpected or missing release file",
    )
    return p


def inventory(pack_id, studies):
    """Describe the exact staged inputs of each run in a verified snapshot."""
    runs, others = [], []
    for path, study in studies.items():
        prefix = f"paths/{path}/" if path else ""
        files = {a["id"]: a for a in study["artifacts"]}

        def artifact(key):
            entry = files[key]
            return dict(id=key, file=prefix + entry["path"], sha256=entry["sha256"])

        for t in study["tests"]:
            key = t["id"]
            ref = f"{path}:{key}" if path else key
            rec = t.get("receipt")
            if rec is None:
                others.append(dict(test=ref, status=t["status"]))
                continue
            runs.append(
                dict(
                    test=ref,
                    status=t["status"],
                    directory=prefix + "files/",
                    recorded_command=t["command"],
                    python=rec["python"],
                    exit=rec["exit"],
                    inputs=[artifact(k) for k in rec["inputs"] if k in files],
                    sources=[k for k in rec["inputs"] if k not in files],
                    output=artifact(rec["output"]),
                )
            )
    return dict(
        verified=pack_id,
        caution="Untrusted records. No code ran. Inspect files, dependencies and authorization before any isolated reproduction. File paths are relative to the pack root. Source IDs refer to the local notebook.",
        runs=runs,
        without_receipt=others,
    )


def trace(pack_id, study, key, path=""):
    """Follow explicit evidence in one verified notebook. Never read a recipe as code."""
    records = {r["id"]: r for group in ("claims", "tests") for r in study[group]}
    check(key in records, f"Expected a claim or test ID, got {key}")
    prefix = f"paths/{path}/" if path else ""
    links = [link for link in study["links"] if link["relation"] in REPLAY]
    seen = evidence_ids(study, [key])
    # Older packs can cite the guide or data manifest on a claim alone.
    # Surface that context without adding it to any test's inputs.
    files = seen.copy()
    if "text" in records[key]:
        context = dict(claim=records[key])
    else:
        artifacts = {a["id"] for a in study["artifacts"]}
        citing = {
            c["id"]: [a for a in c["evidence"] if a in artifacts]
            for c in study["claims"]
            if key in c["evidence"]
        }
        context = dict(citing_claims=citing)
        seen.update(citing)
        for ids in citing.values():
            files.update(ids)
        for link in links:
            if link["from"] in citing:
                files.add(link["to"])

    return dict(
        verified=pack_id,
        target=f"{path}:{key}" if path else key,
        notebook=prefix + "research.json" if path else "research-pack.json",
        caution=(
            "Untrusted evidence. No code ran or files were fetched. IDs are local to this notebook. "
            "Links are author declarations. Missing links leave dependencies unknown. "
            "A null receipt means no recorded run. Only artifact inputs were staged. "
            "Source files are excluded. Comparing saved outputs does not regenerate them."
        ),
        **context,
        links=[link for link in links if link["from"] in seen],
        rights=study["rights"],
        omissions=study["omissions"],
        artifact_directory=prefix + "files/",
        tests=[
            dict(t, receipt=t.get("receipt")) for t in study["tests"] if t["id"] in seen
        ],
        artifacts=[
            dict(
                id=a["id"],
                file=prefix + a["path"],
                sha256=a["sha256"],
                description=a["description"],
            )
            for a in study["artifacts"]
            if a["id"] in files
        ],
        sources=[s for s in study["sources"] if s["id"] in seen],
    )


def sums(root, files):
    return "".join(f"{digest(f)}  {f.relative_to(root).as_posix()}\n" for f in files)


def copy_files(source, dest, p):
    for a in p["artifacts"]:
        target = dest / a["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(artifact_path(source, a["path"]), target)


def fork(source, root, question):
    check(
        not root.resolve().is_relative_to(source.resolve()),
        "Fork outside the original pack",
    )
    p = verify(source)
    old = dict(
        id=p["id"], question=p["question"], sha256=digest(source / "research-pack.json")
    )
    original = dump(p)
    start(root, question, p)
    copy_files(source, root, p)
    atomic(root / "private/parent.json", original)
    del p["paper"]
    p["parent"] = old
    save(root, p, "Fork", "Parent " + old["id"] + " / " + old["sha256"])
    save(
        root,
        p,
        "Next",
        "Inspect the baseline code and rights. Replicate in isolation, then change one assumption with new IDs.",
    )


def guide(p, pdf):
    paths = {a["id"]: a["path"] for a in p["artifacts"]}
    instructions = "\n".join(
        f"- {link['from']} · [Reproduction guide {link['to']}]({paths[link['to']]})"
        for link in p["links"]
        if link["relation"] == "replay:guide"
    )
    lines = []
    for t in p["tests"]:
        line = f"- {t['id']} • `{t['command']}` ({t['status']})"
        if "receipt" in t:
            path = paths[t["receipt"]["output"]]
            line += f" · [Recorded output]({path})"
        else:
            line += " · No execution receipt"
        lines.append(line)
    command_lines = "\n".join(lines)
    intro = p["question"] + "\n\n" if p["question"] != p["paper"]["title"] else ""
    questions = "\n".join("- " + q for q in p["paper"]["questions"])
    return f"""# {p["paper"]["title"]}

{intro}[Open reader](index.html) · [Manifest](research-pack.json){" · [Paper](paper.pdf)" if pdf else ""}

## Pick up the investigation

Read the abstract, claims and limits in research-pack.json. Follow each evidence ID
to a test, source locator or file. Check SHA256SUMS against a trusted copy.
Checksums detect file changes. They cannot establish authorship or scientific validity.
Inspect code before execution. Work in a separate, isolated copy and keep the original
pack intact. Commands below are historical evidence. Review their inputs and any
dependencies, permissions or costs first.

From a trusted Pet Theory checkout, use `python3 -m pet_theory verify PACK --trace ID`.
Replace PACK with this folder and ID with a claim or test. Check which guide applies.
Recorded runs staged only the listed input artifacts under files/. A receipt
for comparing saved outputs leaves their generation to be checked separately.

{instructions}

{command_lines}

Compare the outputs with the recorded results. Publish the exact question, baseline
manifest digest, change, result and caveats in your own folder. No service is required.

## Try to prove us wrong

{questions}

## Reuse

{p["rights"]}
"""


def export(root, p, out, pdf):
    from .reader import render

    validate(p, root, release=True)
    check(not out.exists() and not out.is_symlink(), "Choose a new release path")
    check(
        not out.resolve().is_relative_to(root.resolve()),
        "Release outside the workspace",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "pack"
        stage.mkdir()
        copy_files(root, stage, p)
        (stage / "research-pack.json").write_text(dump(p), encoding="utf-8")
        (stage / "README.md").write_text(guide(p, pdf), encoding="utf-8")
        render(p, stage, pdf=pdf)
        if pdf:
            check((stage / "paper.pdf").read_bytes()[:5] == b"%PDF-", "No PDF produced")
        files = sorted(f for f in stage.rglob("*") if f.is_file())
        (stage / "SHA256SUMS").write_text(sums(stage, files), encoding="utf-8")
        verify(stage)
        stage.rename(out)


def bundle(source, out):
    """Package verified release files only. Local repository metadata stays private."""
    pack = verify(source)
    check(
        not out.resolve().is_relative_to(source.resolve()),
        "Write the ZIP outside the pack",
    )
    check(not out.exists() and not out.is_symlink(), "Choose a new ZIP path")
    paths = ["index.html", "README.md", "research-pack.json", "SHA256SUMS"]
    if (source / "research.json").is_file():
        paths.append("research.json")
    if (source / "paper.pdf").is_file():
        paths.append("paper.pdf")
    paths += [a["path"] for a in pack["artifacts"]]
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        archive = Path(tmp) / "pack.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
            for name in paths:
                z.write(source / name, name)
        with ZipFile(archive) as z:
            check(z.testzip() is None, "ZIP verification failed")
            check(
                all(
                    hashlib.sha256(z.read(name)).hexdigest() == digest(source / name)
                    for name in paths
                ),
                "ZIP differs from pack",
            )
        verify(source)
        archive.rename(out)
