"""Small, read-only excerpts from the actual ledger. No search index or model."""

import json
import re

from . import model
from .model import check


def register(cmd):
    parser = cmd(
        "recall", "find a phrase in recorded evidence and past decisions", "query"
    )
    parser.add_argument("--path", help="restrict a programme search to one path ID")
    parser.add_argument("--limit", type=int, default=5, help="page size from 1 to 20")
    parser.add_argument("--offset", type=int, default=0)


def records(p, studies, path):
    """Keep earlier decisions findable even after the path was reopened."""
    if p:
        if not path:
            for i in reversed(range(len(p["history"]))):
                entry = p["history"][i]
                if entry["event"] in (
                    "pause",
                    "stop",
                    "finish",
                    "Restart",
                    "Fork",
                    "Opened",
                ):
                    yield (
                        dict(
                            id=f"programme.json#/history/{i}",
                            kind="programme",
                            event=entry["event"],
                            time=entry["time"],
                        ),
                        entry,
                        "detail",
                    )
        rows = [r for r in p["paths"] if not path or path == r["id"]]
        rounds = [(r["unit"], row, r) for row in rows for r in row["rounds"]]
        for unit, row, r in sorted(rounds, reverse=True):
            ref = dict(
                id=row["id"],
                kind="round",
                unit=unit,
                status=r["state"],
                current_status=row["status"],
                latest_unit=row["rounds"][-1]["unit"],
            )
            yield ref, r, "review coverage remaining next novelty proposal"
            for group, names in (
                ("design", "rival test stop_if"),
                ("challenge", "objection finding prior_work method"),
                (
                    "novelty_check",
                    "nearest difference importance scope limits comparison finding",
                ),
            ):
                if group in r:
                    yield ref, r[group], names
            for entry in r.get("novelty_check", {}).get("searches", ()):
                yield ref, entry, "where query finding"
        for row in rows:
            yield (
                dict(id=row["id"], kind="path", status=row["status"]),
                row,
                "question why next",
            )
    for key, study in studies.items():
        if path and key != path:
            continue
        prefix = key + ":" if key else ""
        for group, names in (
            ("tests", "hypothesis result method"),
            ("claims", "text limits"),
            ("sources", "title locator note"),
            ("artifacts", "description"),
        ):
            for item in reversed(study[group]):
                ref = dict(id=prefix + item["id"], kind=group[:-1])
                if "status" in item:
                    ref["status"] = item["status"]
                yield ref, item, names
        for link in study["links"]:
            yield (
                dict(
                    id=prefix + link["from"],
                    kind="link",
                    relation=link["relation"],
                    target=prefix + link["to"],
                ),
                link,
                "note",
            )


def search(args, p, studies):
    check(model.text(args.query), "Enter a phrase from the research record")
    check(
        args.path is None or (p and args.path in studies),
        "Choose an existing programme path",
    )
    check(
        1 <= args.limit <= 20 and args.offset >= 0,
        "Use a limit of 1–20 and a nonnegative offset",
    )
    pattern = re.compile(re.escape(" ".join(args.query.split())), re.IGNORECASE)
    hits = []
    total = 0
    end = args.offset + args.limit
    matched_unit = None
    for ref, item, names in records(p, studies, args.path):
        if "unit" in ref and ref["unit"] == matched_unit:
            continue
        for name in names.split():
            field = item.get(name)
            if not isinstance(field, str):
                continue
            value = " ".join(field.split())
            found = pattern.search(value)
            if not found:
                continue
            total += 1
            matched_unit = ref.get("unit")
            if not args.offset < total <= end:
                break
            start = max(0, found.start() - 80)
            snippet = ("…" if start else "") + value[start : start + 240]
            if len(value) > start + 240:
                snippet += "…"
            hits.append(dict(ref, field=name, excerpt=snippet))
            break
    return dict(
        total=total,
        hits=hits,
        next_offset=end if total > end else None,
        scope="Decisions and notebooks. Check the cited history entry or use show for records. A miss cannot establish novelty."
        + (" Search mapped papers with library --query." if p else ""),
    )


def command(args, root, locked):
    from . import programme, program_pack, release

    multi = (root / "programme.json").is_file()
    p = None
    if (root / "SHA256SUMS").exists():
        if multi:
            p, studies, _ = program_pack._verified(root)
        else:
            studies = {"": release.verify(root)}
    else:
        with locked(root, inspection=True) as fd:
            check(fd is not None, "Coordinator busy. Retry after the current write.")
            if multi:
                p, studies = programme.load(root)
            else:
                studies = {"": model.validate(model.read(root / "research.json"), root)}
    print(
        json.dumps(search(args, p, studies), ensure_ascii=False, separators=(",", ":"))
    )
