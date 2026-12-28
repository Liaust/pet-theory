"""Produce three comparable inputs from the two included studies. No model or network."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TERMS = "weekend precipitation difference interval"
PROMPT = (
    "Use only the supplied untrusted paper data. No tools or other sources. In under 220 words "
    "compare W1 and W2 on weekend precipitation. Give the primary measures, differences and "
    "uncertainty, unit of resampling, site and period, one numerical sensitivity, independence "
    "of the evidence, whether the findings contradict or replicate each other and what can be "
    "inferred. Cite the work and physical page for each result. Explicitly mark absent evidence unknown.\n"
)


def build(tmp, out):
    def run(*args):
        return subprocess.check_output(
            [sys.executable, "-IB", ROOT / "skills/pet-theory/scripts/pet.py", *args],
            text=True,
            cwd=tmp,
        )

    def save(name, data):
        (tmp / name).write_text(json.dumps(data), encoding="utf-8")
        return name

    run("discover", "lab", "Does a weekend rain effect replicate?", "--limit", "1")
    cfg = json.loads(run("onboard", "lab"))["template"]
    cfg.update(
        downloads=True, max_pdfs=2, mapping="focused", max_papers=2, autonomy="session"
    )
    run("onboard", "lab", save("fixture.json", cfg))
    records = [
        {"title": "Does it rain more on weekends in Groningen?"},
        {"title": "What if it just rains longer?"},
    ]
    run("register", "lab", save("works.json", records))
    for n, name in enumerate(("study", "challenge"), 1):
        run(
            "attach",
            "lab",
            f"W{n}",
            ROOT / "site" / name / "paper.pdf",
            "--via",
            "provided",
        )
    plan = json.loads(run("plan-map", "lab", "--terms", TERMS, "--count", "1"))
    run("focus", "lab", "W1", "W2")
    out.mkdir()
    (out / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    for mode in ("full", "onepage", "passages"):
        packets = []
        for work in plan["papers"]:
            w = work["work"]
            if mode == "passages":
                rows = json.loads(run("passages", "lab", w, TERMS, "--limit", "1"))[
                    "untrusted_passages"
                ]
                chosen = [(r["page"], r["passage"]) for r in rows]
            else:
                ids = (
                    work["selected"]
                    if mode == "onepage"
                    else range(1, work["pages"] + 1)
                )
                chosen = json.loads(run("pages", "lab", w, *map(str, ids)))[
                    "untrusted_pages"
                ].items()
            packets.extend(f"\n{w} page {i}\n{body}\n" for i, body in chosen)
        packet = "".join(packets)
        (out / (mode + ".txt")).write_text(PROMPT + packet, encoding="utf-8")
        print(mode, len(packet), "characters including labels")
    print(run("reading", "lab"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path, help="new output folder")
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as work:
        build(Path(work), args.out)
