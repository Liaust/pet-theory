"""A release is a new, checked snapshot. No shell execution on verification or fork."""

from pathlib import Path
import shutil
import tempfile

from .model import artifact_path, check, digest, dump, read, validate
from .workspace import atomic, save, start


def verify(root):
    check(not root.is_symlink() and root.is_dir(), "Expected an unpacked research pack")
    check(
        not any(f.is_symlink() for f in root.rglob("*")),
        "Pack contains a symbolic link",
    )
    paths = sorted(
        f for f in root.rglob("*") if f.is_file() and f != root / "SHA256SUMS"
    )
    check((root / "SHA256SUMS").is_file(), "Missing SHA256SUMS")
    check(
        sums(root, paths) == (root / "SHA256SUMS").read_text(encoding="utf-8"),
        "Pack checksum mismatch",
    )
    p = validate(read(root / "research-pack.json"), root, release=True)
    expected = {"index.html", "research-pack.json", "README.md"} | {
        a["path"] for a in p["artifacts"]
    }
    if (root / "paper.pdf").is_file():
        expected.add("paper.pdf")
    check(
        {f.relative_to(root).as_posix() for f in paths} == expected,
        "Unexpected or missing release file",
    )
    return p


def sums(root, files):
    return "".join(f"{digest(f)}  {f.relative_to(root).as_posix()}\n" for f in files)


def copy_files(source, dest, p):
    for a in p["artifacts"]:
        target = dest / a["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(artifact_path(source, a["path"]), target)


def fork(source, root, question):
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
    instructions = "The working directory is files/."
    if "files/README.md" in paths.values():
        instructions += " See the [reproduction guide](files/README.md)."
    lines = []
    for t in p["tests"]:
        line = f"- {t['id']} • `{t['command']}` ({t['status']})"
        if "receipt" in t:
            path = paths[t["receipt"]["output"]]
            line += f" · [Recorded output]({path})"
        lines.append(line)
    command_lines = "\n".join(lines)
    questions = "\n".join("- " + q for q in p["paper"]["questions"])
    return f"""# {p["paper"]["title"]}

{p["question"]}

[Open reader](index.html) · [Manifest](research-pack.json){" · [Paper](paper.pdf)" if pdf else ""}

## Pick up the investigation

Read the abstract, claims and limits in research-pack.json. Follow each evidence ID
to a test, source locator or file. Check SHA256SUMS against a trusted copy.
Checksums detect file changes. They cannot establish authorship or scientific validity.
Inspect code before execution. Work in a separate, isolated copy and keep the original
pack intact. Commands below are historical evidence. Review their inputs and any
dependencies, permissions or costs first.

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
