"""Local orchestration soak exercise. Synthetic workload, no independent science claim."""

import json
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

workers = 8
iterations = 9
prefix = [
    sys.executable,
    "-IB",
    str(Path(__file__).resolve().parents[1] / "skills/pet-theory/scripts/pet.py"),
]


def exercise(d):
    duration = time.monotonic()

    def call(*args, unit=0):
        command = prefix + ([] if not unit else ["--unit", str(unit)])
        r = subprocess.run(
            command + list(args), text=True, capture_output=True, timeout=60, cwd=d
        )
        if r.returncode:
            raise RuntimeError(args, r.stderr)
        return r.stdout

    root = Path(d)
    f = root / "lab"
    call(
        "discover",
        f,
        "Synthetic capacity exercise",
        "--limit",
        str(workers * iterations),
    )
    choices = json.loads(call("onboard", f))["template"]
    (root / "choices.json").write_text(
        json.dumps(dict(choices, code=True, autonomy="session"))
    )
    call("onboard", f, "choices.json")
    for k in range(workers):
        call(
            "path",
            f,
            f"P{k}",
            f"How does count depend on n in family {k}?",
            "--why",
            "Exercise control plane",
        )
    for n in range(1, iterations + 1):
        for k in range(workers):
            key = f"P{k}"
            unit = json.loads(call("take", f, key, "fixture"))["unit"]
            folder = f / "paths" / key
            if n == 1:
                (folder / "files" / "count.py").write_text(
                    "import sys; k,n=map(int,sys.argv[1:]); print(sum(i**k for i in range(1,n+1)))"
                )
                call(
                    "asset",
                    folder,
                    "A1",
                    "count.py",
                    "Small fixed calculator",
                    unit=unit,
                )
            t = f"T{n}"
            cmd = ["python3", "count.py", str(k), str(n)]
            data = dict(
                id=t,
                hypothesis="Check sum of powers",
                method=f"Enumerate to {n}",
                command=" ".join(cmd),
                status="planned",
                evidence=["A1"],
            )
            (root / "record.json").write_text(json.dumps(data))
            call("add", folder, "tests", "record.json", unit=unit)
            call("run", folder, t, *cmd, unit=unit)
            call("conclude", folder, t, "observed", "Finite sum", unit=unit)
            call(
                "submit",
                f,
                key,
                "--evidence",
                t,
                "--coverage",
                f"Enumerated 1 through {n}",
                "--remaining",
                "Higher n",
                "--novelty",
                "No novelty claim",
                "--next",
                "Advance n",
                unit=unit,
            )
            call(
                "decide",
                f,
                key,
                ("continue" if n < iterations else "exhausted"),
                "--review",
                "Finite domain only",
                "--by",
                "fixture",
                "--next",
                "Larger scope needs a new test",
                unit=unit,
            )
        call("pause", f, "Check all completed paths before resuming")
        summary = json.loads(call("resume", f))
        assert not summary["assigned"] and summary["used"] == workers * n
        print(
            "checkpoint",
            n,
            summary["used"],
            "completed",
            round(time.monotonic() - duration, 2),
            "s",
            flush=True,
        )
        if n != iterations:
            call("restart", f, "Next batch within budget")
    call("export", f, "snapshot", "--no-pdf")
    call("verify", "snapshot")
    call("bundle", "snapshot", "pack.zip")
    with zipfile.ZipFile(root / "pack.zip") as archive:
        archive.extractall(root / "received")
    call("verify", "received")
    call("fork", "received", "new", "Next independent test", "--limit", "1")
    assert json.loads(call("resume", "new"))["used"] == iterations * workers
    records = list((root / "new/paths").glob("*/research.json"))
    assert len(records) == workers
    for study in records:
        k = int(study.parent.name[1:])
        rec = json.loads(study.read_text())
        assert len(rec["tests"]) == iterations
        files = {a["id"]: study.parent / a["path"] for a in rec["artifacts"]}
        for t in rec["tests"]:
            n = int(t["id"][1:])
            assert int(files[t["receipt"]["output"]].read_text()) == sum(
                pow(i, k) for i in range(1, n + 1)
            )
    print(
        "verified all sums after fork, bytes",
        (root / "pack.zip").stat().st_size,
        "elapsed",
        round(time.monotonic() - duration, 2),
    )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run this check with assertions enabled")
    with tempfile.TemporaryDirectory() as d:
        exercise(d)
