"""One coordinator writes the notebook. Workers return files in separate directories."""

from datetime import datetime, timezone
from html import escape
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from .model import artifact_path, check, digest, dump, validate


def acquire_lock(handle, *, wait=False):
    """Allow a brief status inspection to finish before a write. Never replay a command."""
    import fcntl

    deadline = time.monotonic() + 0.25
    while True:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if not wait or time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


def atomic(path, content):
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, encoding="utf-8", delete=False
    ) as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def find(records, key):
    for r in records:
        if r["id"] == key:
            return r
    raise ValueError(f"No record {key}")


def progress(p):
    def line(label, detail):
        return f"<li><b>{escape(label)}</b> {escape(detail)}</li>"

    tests = "".join(
        line(t["id"] + " / " + t["status"], t["hypothesis"]) for t in p["tests"]
    )
    claims = "".join(
        line(c["id"] + " / " + c["status"], c["text"]) for c in p["claims"]
    )
    history = "".join(
        line(h["time"] + " / " + h["event"], h["detail"]) for h in p["history"][::-1]
    )
    return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Pet Theory · Field notes</title><style>
body{{margin:6vw auto;padding:0 6vw;max-width:760px;background:#f5f0de;color:#171611;font:18px/1.5 system-ui;overflow-wrap:anywhere}}
header,b{{font:bold 14px monospace;text-transform:uppercase;display:block}}header{{padding:14px;background:#ff501b}}
h1{{font:900 clamp(2em,5vw,4em)/1 system-ui;letter-spacing:-.05em}}
h2{{border-top:3px solid;margin-bottom:0}}ul{{list-style:none;padding:0}}li{{margin:14px 0}}
aside{{border-left:6px solid #ff501b;padding:12px}}a{{color:#2447df}}</style>
<header>Pet Theory / Field notes / {len(p["sources"])} sources · {len(p["tests"])} tests</header>
<h1>{escape(p["question"])}</h1><aside><b>Next action</b>{escape(next_step(p))}</aside>
<h2>Experiments</h2><ul>{tests or "<li>No experiments yet.</li>"}</ul>
<h2>Findings</h2><ul>{claims or "<li>No claims yet.</li>"}</ul>
<h2>Research history</h2><ul>{history}</ul><a href="research.json">Read the record</a> · Refresh after a checkpoint.
"""


def next_step(p):
    for t in p["tests"]:
        if t["status"] == "running":
            return f"Uncertain state for {t['id']}. Inspect private/runs before proceeding. Never auto-retry."
    for t in p["tests"]:
        if t["status"] == "ran":
            return f"Review {t['id']} output and controls. Record an interpretation with conclude."
    for h in reversed(p["history"]):
        if h["event"] == "Next":
            return h["detail"]
        if h["event"] == "conclude" or h["event"].endswith(" failed"):
            return "Inspect the last outcome and limitations. Use a new test ID for further work."
        if h["event"].startswith("Started "):
            break
    return "Check available sources and select a discriminating test."


def start(root, question, parent=None):
    if root.exists():
        check(root.is_dir() and not any(root.iterdir()), "Choose an empty workspace")
    root.mkdir(parents=True, exist_ok=True)
    (root / "private").mkdir(mode=0o700)
    for folder in (
        "files",
        "private/runs",
        "private/sources",
        "private/versions",
    ):
        (root / folder).mkdir()
    p = parent or dict(
        version="1.0",
        sources=[],
        tests=[],
        claims=[],
        artifacts=[],
        links=[],
        history=[],
        omissions=[],
        rights="No reuse license specified.",
    )
    p.update(id=uuid.uuid4().hex, question=question)
    return p


def save(root, p, event, detail):
    p["history"].append(
        dict(
            event=event,
            detail=detail,
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
    )
    validate(p, root)
    current = root / "research.json"
    if current.exists():
        prior = root / "private/versions" / (digest(current) + ".json")
        if not prior.exists():
            atomic(prior, current.read_text(encoding="utf-8"))
    atomic(current, dump(p))
    atomic(root / "status.html", progress(p))


def artifact(root, name, rel, description):
    path = artifact_path(root, "files/" + rel)
    figures = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"}
    if path.suffix.lower() in figures:
        check(
            path.stat().st_size > 0,
            f"Empty figure or PDF: {rel}. Regenerate and inspect it before pinning.",
        )
    return dict(
        id=name, path="files/" + rel, description=description, sha256=digest(path)
    )


def run(root, p, test_id, argv, timeout, lock_fd):
    """Only explicit arguments supplied at the console run. Never eval a manifest string."""
    test = find(p["tests"], test_id)
    check(
        argv and argv == shlex.split(test["command"]),
        "Supply the recorded argv after the test ID",
    )
    check(
        test["status"] == "planned",
        "Attempt already started. Inspect its evidence or use a new ID.",
    )
    check(
        not any(t["status"] == "running" for t in p["tests"]),
        "Resolve the previous attempt first",
    )
    check(0 < timeout <= 86400, "Choose a positive timeout of at most 86400 seconds")
    run_dir = root / "private/runs" / test_id
    out_id = "R" + secrets.token_hex(6)
    name = f"result-{out_id}.txt"
    test["status"] = "running"
    save(root, p, "Started " + test_id, test["command"])
    run_dir.mkdir()
    # Protect the research record from accidental edits by the calculation.
    # Staging only named inputs exposes dependencies missing from a future pack.
    staged = run_dir / "files"
    staged.mkdir()
    for item in p["artifacts"]:
        if item["id"] in test["evidence"]:
            dest = run_dir / item["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(artifact_path(root, item["path"]), dest)
            check(digest(dest) == item["sha256"], "Input changed during staging")
    with (run_dir / "stdout").open("xb") as out, (run_dir / "stderr").open("xb") as err:
        try:
            rc = subprocess.run(
                argv,
                pass_fds=(lock_fd,),
                cwd=staged,
                stdout=out,
                stderr=err,
                stdin=subprocess.DEVNULL,
                timeout=timeout,
                check=False,
            ).returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            err.write(str(exc).encode())
            rc = 124 if isinstance(exc, subprocess.TimeoutExpired) else 127
    atomic(run_dir / "exit", str(rc))
    with (root / "files" / name).open("xb") as f:
        f.write((run_dir / "stdout").read_bytes())
    p["artifacts"].append(artifact(root, out_id, name, f"Standard output of {test_id}"))
    test["receipt"] = dict(
        exit=rc,
        python=sys.version.split()[0],
        output=out_id,
        inputs=test["evidence"].copy(),
    )
    test["evidence"].append(out_id)
    test["status"] = "failed" if rc else "ran"
    test["result"] = (
        f"Exit {rc}. Interpret the output separately from execution status."
    )
    save(root, p, test_id + " " + test["status"], test["result"])
    print(
        f"{test_id}: exit {rc}, files/{name}, diagnostics private/runs/{test_id}/stderr"
    )
    return int(bool(rc))
