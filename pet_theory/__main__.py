"""Small command surface for the agent, with no background services."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import sys

from . import __version__, release, programme, driver, onboarding, shelf
from .model import REPLAY, check, digest, dump, read, text, validate, neighborhood
from .workspace import (
    acquire_lock,
    artifact,
    atomic,
    find,
    next_step,
    progress,
    run,
    save,
    start,
)


@contextmanager
def locked(root, *, inspection=False):
    # A single coordinator serializes writes. OS locks are released after a crash.
    check(
        (root / "private").is_dir()
        and not (root / "private").is_symlink()
        and not (root / "private/lock").is_symlink(),
        "No trusted working directory here",
    )
    with (root / "private/lock").open("a") as handle:
        try:
            acquire_lock(handle, wait=not inspection)
        except BlockingIOError:
            if not inspection:
                raise ValueError(
                    "A coordinator or test still holds the workspace. Check before retrying."
                ) from None
            yield None
        else:
            yield handle.fileno()


def add(p, kind, value):
    if kind == "paper":
        p[kind] = value
        return
    for row in value if isinstance(value, list) else [value]:
        check(isinstance(row, dict), f"Invalid {kind} object")
        if row in p[kind]:
            continue
        if kind == "links" and str(row.get("relation")).startswith("replay:"):
            check(
                row["relation"] in REPLAY, f"Choose a replay link from {sorted(REPLAY)}"
            )
        if kind == "tests":
            check(
                row.get("status") in ("planned", "observed", "inconclusive", "failed"),
                "New tests must be planned or explicitly imported as observed, inconclusive or failed",
            )
            check("receipt" not in row, "Receipts come from run")
            check(
                row["status"] == "planned" or text(row.get("result")),
                "Imported tests need a nonempty result. For a future test use planned.",
            )
        p[kind].append(row)


def work(args, root, lock_fd):
    p = validate(read(root / "research.json"), root)
    action = args.action
    if action == "resume":
        if lock_fd is not None:
            atomic(root / "status.html", progress(p))
        print(
            dump(
                dict(
                    question=p["question"],
                    next=next_step(p),
                    last=p["history"][-4:],
                    tests={t["id"]: t["status"] for t in p["tests"]},
                    claims={c["id"]: c["text"] for c in p["claims"]},
                )
            ),
            end="",
        )
        return
    if action == "show":
        print(dump(neighborhood(p, args.id)), end="")
        return
    if action == "add":
        data = read(args.json)
        before = dump(p)
        add(p, args.kind, data)
        if dump(p) == before:
            return
        detail = args.kind
        if args.kind != "paper":
            detail += " " + ", ".join(
                r.get("id", r.get("relation", ""))
                for r in (data if isinstance(data, list) else [data])
            )
    elif action == "asset":
        row = artifact(root, args.id, args.path, args.description)
        if row in p["artifacts"]:
            return
        p["artifacts"].append(row)
        detail = row["id"] + " / " + row["path"]
    elif action == "pin":
        s = find(p["sources"], args.id)
        h = digest(args.file)
        check(s.get("sha256", h) == h, "Source revision changed. Register a new ID.")
        path = root / "private/sources" / args.id
        if path.exists():
            check(digest(path) == h, "Different private copy already exists")
            if s.get("sha256") == h:
                return
        else:
            shutil.copyfile(args.file, path)
        s["sha256"] = h
        detail = s["id"]
    elif action == "checkpoint":
        action, detail = "Next", args.text
    elif action == "omit":
        if args.text in p["omissions"]:
            return
        p["omissions"].append(args.text)
        detail = args.text
    elif action == "rights":
        p["rights"] = args.text
        detail = args.text
    elif action == "run":
        return run(root, p, args.id, args.argv, args.timeout, lock_fd)
    elif action == "shelve":
        check(
            "paper" in p and text(args.reason),
            "Give a reason to shelve an existing draft",
        )
        del p["paper"]
        detail = "Draft preserved in private versions. " + args.reason
    elif action == "restore-result":
        t = find(p["tests"], args.id)
        check(
            t["status"] in ("observed", "inconclusive", "failed")
            and "receipt" not in t
            and "result" not in t,
            "Only a missing result in a legacy imported test may be restored",
        )
        check(text(args.result), "Provide the actual result or document the gap")
        t["result"] = args.result
        detail = args.id + " / restored a missing imported result after the fact"
    elif action == "withdraw":
        t = find(p["tests"], args.id)
        check(
            t["status"] == "planned" and args.reason.strip(),
            "Only unstarted plans may be withdrawn, with a reason",
        )
        t.update(
            status="interrupted", result="Withdrawn before execution. " + args.reason
        )
        detail = args.id + " / " + t["result"]
    elif action == "conclude":
        t = find(p["tests"], args.id)
        if t.get("result") == args.result and t["status"] == args.status:
            return
        if t["status"] == "running":
            check(
                args.status == "interrupted",
                "Resolve an uncertain attempt as interrupted first",
            )
        else:
            check(
                t["status"] == "ran" and args.status != "interrupted",
                "Only a completed execution can receive a new interpretation",
            )
        t.update(status=args.status, result=args.result)
        detail = args.id + " / " + args.status
    elif action == "export":
        release.export(root, p, args.out, not args.no_pdf)
        print(args.out / "index.html")
        return
    else:
        raise ValueError(f"Unknown action {action}")
    if not p["history"] or (action, detail) != (
        p["history"][-1]["event"],
        p["history"][-1]["detail"],
    ):
        save(root, p, action, detail)
    elif dump(p) != dump(read(root / "research.json")):
        save(root, p, action, detail)


def main(argv=None):
    cli = argparse.ArgumentParser(
        prog="pet-theory", description="Test a hunch. Hand over the evidence."
    )
    cli.add_argument("--version", action="version", version=__version__)
    cli.add_argument(
        "--unit", type=int, help="programme assignment number, before the command"
    )
    sub = cli.add_subparsers(dest="action", required=True)

    def cmd(name, help, *names):
        parser = sub.add_parser(name, help=help, description=help)
        for key in ("workspace", *names):
            parser.add_argument(
                key, type=Path if key in {"workspace", "json", "file", "out"} else str
            )
        return parser

    from . import recall, setup

    sub.add_parser("doctor", help="check the local runtime")
    setup.arguments(cmd("setup", "configure a new programme in this project"))
    recall.register(cmd)
    cmd("init", "start in an empty directory", "question")
    cmd("resume", "show next action, tests and open work")
    cmd("checkpoint", "save one specific next action", "text")
    cmd("show", "follow an evidence ID or a programme citation like B:C1", "id")
    rec = cmd("add", "append JSON records or set the paper")
    rec.add_argument("kind", choices=["sources", "tests", "claims", "links", "paper"])
    rec.add_argument("json", type=Path)
    cmd(
        "asset",
        "pin a publishable file relative to files/",
        "id",
        "path",
        "description",
    )
    cmd("pin", "keep a source private and record its digest", "id", "file")
    test = cmd("run", "run the exact reviewed test from files/", "id")
    test.add_argument("--timeout", type=int, default=300)
    test.add_argument("argv", nargs=argparse.REMAINDER)
    cmd(
        "restore-result",
        "fill an absent legacy imported result, preserving the earlier record",
        "id",
        "result",
    )
    cmd("shelve", "move a paper draft back to private versions", "reason")
    cmd("withdraw", "record why a planned test never started", "id", "reason")
    done = cmd("conclude", "interpret an executed test", "id")
    done.add_argument(
        "status",
        choices=[
            "supported",
            "contradicted",
            "observed",
            "inconclusive",
            "interrupted",
        ],
    )
    done.add_argument("result")
    cmd("omit", "state a known omission", "text")
    cmd("rights", "describe permitted reuse", "text")
    cmd("export", "release a new snapshot", "out").add_argument(
        "--no-pdf", action="store_true"
    )
    sub.choices["export"].add_argument(
        "--paper", type=Path, help="programme manuscript pinned to this revision"
    )
    editions = sub.choices["export"].add_mutually_exclusive_group()
    editions.add_argument(
        "--latex",
        action="store_true",
        help="also build a preprint with pdflatex (sources only with --no-pdf)",
    )
    editions.add_argument(
        "--tex-only",
        action="store_true",
        help="include preprint sources without running pdflatex",
    )
    cmd(
        "manuscript", "prepare a paper from settled paths or check a draft"
    ).add_argument("--check", type=Path, metavar="FILE")
    inspection = cmd(
        "verify", "check an unpacked pack without executing its contents"
    ).add_mutually_exclusive_group()
    inspection.add_argument(
        "--receipts",
        action="store_true",
        help="list recorded runs, inputs and outputs as JSON after verification",
    )
    inspection.add_argument(
        "--trace",
        metavar="ID",
        help="trace evidence and reproduction links for a claim or test (A:C1 or A:T1 in a programme, C1 or T1 in a study)",
    )
    cmd("bundle", "create a ZIP of a verified pack", "out")
    cmd("fork", "continue a pack into a new workspace", "out", "question").add_argument(
        "--limit", type=int
    )
    sub.choices["export"].add_argument(
        "--include-library",
        action="store_true",
        help="include the reviewed library metadata and paraphrases in the programme snapshot",
    )
    programme.register(cmd)
    onboarding.register(cmd)
    shelf.register(cmd)
    driver.register(cmd)
    args = cli.parse_args(argv)
    if args.action == "doctor":
        from .reader import browser_path

        chrome = browser_path()
        print(
            dump(
                dict(
                    version=__version__,
                    python=sys.version.split()[0],
                    chromium=chrome,
                    pdftotext=shutil.which("pdftotext"),
                    pdflatex=shutil.which("pdflatex"),
                    workspace_supported=os.name == "posix",
                )
            )
        )
        return
    root = args.workspace
    if args.action == "recall":
        return recall.command(args, root, locked)
    if args.action == "setup":
        check(args.unit is None, "Only the coordinator can set up a project")
        return setup.command(args, root)
    if args.action in ("drive", "halt", "reconcile"):
        check(args.unit is None, "A worker unit cannot manage the host")
        return driver.command(args, root)
    if (
        args.action
        in programme.ACTIONS
        | {"discover", "challenge", "replicate", "manuscript"}
        | onboarding.ACTIONS
        | shelf.ACTIONS
        or (root / "programme.json").is_file()
    ):
        return programme.command(args, root, locked)
    check(
        not getattr(args, "include_library", False),
        "Export the programme to include the library",
    )
    check(not getattr(args, "paper", None), "Use add paper for a standalone study")
    check(
        not (getattr(args, "latex", False) or getattr(args, "tex_only", False)),
        "Preprints require a programme manuscript",
    )
    if args.action == "init":
        p = start(root, args.question)
        save(root, p, "Opened", args.question)
        print(root / "status.html")
    elif args.action == "show" and (root / "SHA256SUMS").exists():
        print(dump(neighborhood(release.verify(root), args.id)), end="")
    elif args.action == "verify":
        study = release.verify(root)
        if args.trace is not None:
            print(dump(release.trace(study["id"], study, args.trace)), end="")
        elif args.receipts:
            print(dump(release.inventory(study["id"], {"": study})), end="")
        else:
            print(f"Verified files and links for {study['id']}")
    elif args.action == "bundle":
        release.bundle(root, args.out)
        print(args.out)
    elif args.action == "fork":
        release.fork(root, args.out, args.question)
    else:
        with locked(root, inspection=args.action in ("resume", "show")) as lock_fd:
            if args.action not in ("resume", "show"):
                programme.authorize(
                    root.resolve(), args.unit, args.action, getattr(args, "file", None)
                )
            return work(args, root, lock_fd)


def entry():
    try:
        return main()
    except (KeyboardInterrupt, EOFError):
        print(
            "Setup cancelled." if "setup" in sys.argv else "Interrupted.",
            file=sys.stderr,
        )
        return 130
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        print(f"pet-theory: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(entry())
