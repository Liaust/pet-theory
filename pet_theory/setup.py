"""One setup flow for the project installer, installed agents and human terminals."""

from copy import deepcopy
from pathlib import Path
import re
import shutil
import tempfile

from . import onboarding, programme
from .model import check, dump, read, text
from .workspace import atomic

RECORDS = ("programme.json", "research.json", "research-pack.json")


def arguments(parser):
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--template", action="store_true", help="print a blank setup form, no writes"
    )
    source.add_argument(
        "--config", type=Path, help="apply complete user-reviewed setup choices"
    )
    source.add_argument(
        "--show", action="store_true", help="inspect the local project entry point"
    )
    source.add_argument(
        "--start", help="supply the deferred interest after reviewing preferences"
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="confirm the saved choices for a deferred start",
    )


def defaults():
    return dict(
        hosts=[
            "claude"
            if shutil.which("claude") and not shutil.which("codex")
            else "codex"
        ],
        programme="lab",
        interest="",
        limit=6,
        profile=deepcopy(onboarding.TEMPLATE),
    )


def name(value):
    check(
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}", value),
        "Choose a simple programme directory name (letters, digits, hyphens and underscores)",
    )
    return value


def validate(form):
    check(
        isinstance(form, dict) and form.keys() == defaults().keys(),
        "Use a complete setup template",
    )
    name(form["programme"])
    hosts = form["hosts"]
    check(
        isinstance(hosts, list)
        and hosts
        and all(h in ("codex", "claude") for h in hosts)
        and len(set(hosts)) == len(hosts),
        "Choose codex, claude or both",
    )
    check(
        form["interest"] == "" or text(form["interest"]),
        "Enter a topic or leave it empty",
    )
    check(programme.number(form["limit"]), "Choose a positive assignment limit")
    return dict(form, profile=onboarding.validate(form["profile"]))


def project_directory(project):
    """Keep local installs and research out of the user's home root and the skill."""
    check(
        not project.is_symlink() and (not project.exists() or project.is_dir()),
        "Choose a project directory",
    )
    target = project.resolve()
    runtime = Path(__file__).resolve().parents[1]
    software = (
        runtime.parents[1] if runtime.parts[-2:] == ("scripts", "runtime") else runtime
    )
    check(
        target != Path.home().resolve() and not target.is_relative_to(software),
        "Choose a separate research folder outside the Pet Theory software. "
        "Using your home directory would install skills globally.",
    )
    check(
        not (project / "SHA256SUMS").exists()
        and not (project / "research-pack.json").exists()
        and not any(
            (parent / "SHA256SUMS").is_file()
            and any((parent / marker).is_file() for marker in RECORDS)
            for parent in target.parents
        ),
        "Use a separate project directory outside the release. Verify and fork a pack first.",
    )


def location(project):
    project_directory(project)
    folder = project / ".pet-theory"
    entry = folder / "setup.json"
    check(
        not folder.is_symlink()
        and (not folder.exists() or folder.is_dir())
        and not entry.is_symlink()
        and (not entry.exists() or entry.is_file()),
        "Invalid project setup path",
    )
    check(
        not (project / "programme.json").exists()
        and not (project / "research.json").exists(),
        "Use a separate project directory outside a study or working programme",
    )
    return entry


def inspect(project):
    entry = location(project)
    if not entry.exists():
        # A standalone programme or fork has no project pointer. Never infer trust
        # or choose between labs from their names or modification times.
        children = project.iterdir() if project.exists() else ()
        candidates = sorted(
            child.name
            for child in children
            if not child.is_symlink()
            and child.is_dir()
            and any((child / record).is_file() for record in RECORDS)
        )
        if candidates:
            return dict(
                state="existing",
                candidates=candidates,
                next="Check the intended folder. Resume a working study or programme, "
                "or verify and fork a pack. For new research use a separate folder "
                "or supply --config with an unused programme name.",
            )
        return dict(
            state="new",
            next="Follow references/onboarding.md in the installed skill. Ask for a broad interest, a precise question or a pack to continue. Agree on sources, institutional access and limits before starting.",
        )
    data = read(entry)
    check(isinstance(data, dict), "Invalid setup entry")
    if set(data) == {"pending"}:
        return dict(
            state="pending",
            suggestions=validate(data["pending"]),
            next="Follow references/onboarding.md. Ask for a topic, confirm the suggested sources, access and limits, then use setup --start with --confirm. Suggestions grant nothing.",
        )
    check(set(data) == {"programme", "id"}, "Invalid project pointer")
    folder = project / name(data["programme"])
    check(
        not folder.is_symlink()
        and folder.is_dir()
        and not (folder / "SHA256SUMS").exists(),
        "Check the programme directory before resuming",
    )
    record, _ = programme.load(folder)
    check(record["id"] == data["id"], "Programme identity changed")
    return dict(
        state="ready",
        programme=folder.name,
        interest=record["interest"],
        status=record["status"],
        next=f"Use pt weigh {folder.name} --turn --brief to check permissions and "
        f"the next decision. For recovery use pt resume {folder.name}.",
    )


def configure(project, form, *, installer=None, pending=False):
    form = validate(form)
    entry = location(project)
    check(
        not entry.exists() or pending,
        "Setup already exists. Inspect setup --show, then update the existing profile with onboard.",
    )
    root = project / form["programme"]
    check(
        not root.is_symlink() and not root.exists(),
        "Choose an unused programme directory",
    )
    if installer:
        installer(project, form["hosts"])
    entry.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    ignore = entry.parent / ".gitignore"
    if not ignore.exists():
        with ignore.open("x", encoding="utf-8") as f:
            f.write("*\n")
    if not form["interest"]:
        atomic(entry, dump(dict(pending=form)))
        return inspect(project)
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        stage = Path(tmp) / "new"
        p = programme.new(stage, form["interest"], form["limit"])
        onboarding.store(stage, p["id"], form["profile"])
        (stage / ".gitignore").write_text("private/\n**/private/\n", encoding="utf-8")
        p["next"] = programme.summary(p, {})["next"]
        programme.save(stage, p)
        check(
            not root.is_symlink() and not root.exists(), "Programme destination changed"
        )
        stage.rename(root)
    atomic(entry, dump(dict(programme=root.name, id=p["id"])))
    return inspect(project)


def command(args, project, installer=None):
    check(not args.confirm or args.start is not None, "Use --confirm only with --start")
    if args.template:
        result = defaults()
    elif args.show:
        result = inspect(project)
    elif args.start is not None:
        prior = inspect(project)
        check(
            args.confirm and text(args.start) and prior["state"] == "pending",
            "Inspect the pending setup and confirm its choices with --start 'topic' --confirm",
        )
        result = configure(
            project, dict(prior["suggestions"], interest=args.start), pending=True
        )
    elif args.config:
        check(
            not args.config.is_symlink() and args.config.is_file(),
            "Supply a reviewed regular JSON file",
        )
        result = configure(
            project,
            read(args.config),
            installer=installer,
            pending=inspect(project)["state"] == "pending",
        )
    else:
        from .wizard import collect

        result = inspect(project)
        if result["state"] == "new":
            form = collect(defaults(), installed=installer is None)
            result = configure(project, form, installer=installer)
            print("\nPet Theory is ready in", project.resolve())
            for host in form["hosts"] if installer else []:
                print(
                    "  Codex  $pet-theory"
                    if host == "codex"
                    else "  Claude Code  /pet-theory"
                )
            print(
                "Open your agent here.",
                "Ask it to pick up " + form["programme"] + "."
                if form["interest"]
                else "Bring a curiosity, a question or a pack.",
            )
            return
    print(dump(result), end="")
