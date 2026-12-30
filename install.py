"""Install a self-contained, project-local skill from this checkout."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def fingerprint(folder):
    return {
        f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in folder.rglob("*")
        if f.is_file() and "__pycache__" not in f.parts
    }


def destination(project, host):
    target = project.resolve()
    for part in (".agents" if host == "codex" else ".claude", "skills"):
        target /= part
        if target.is_symlink() or (target.exists() and not target.is_dir()):
            raise SystemExit(f"Refusing an unsafe install path at {target}")
    config = os.getenv("CODEX_HOME" if host == "codex" else "CLAUDE_CONFIG_DIR")
    if config and target.is_relative_to(Path(config).resolve()):
        raise SystemExit("Install in a project outside your global agent settings.")
    return target / "pet-theory"


def install(project, hosts, *, quiet=True):
    from pet_theory import setup

    if sys.version_info < (3, 11) or sys.platform == "win32":
        raise SystemExit("Use Python 3.11+ on Linux, macOS or WSL.")
    setup.project_directory(project)
    destinations = [destination(project, host) for host in hosts]
    project.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        stage = Path(tmp) / "pet-theory"
        shutil.copytree(
            ROOT / "skills/pet-theory",
            stage,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        runtime = stage / "scripts/runtime"
        for pattern in (
            "pet_theory/*.py",
            "pet_theory/reader.css",
            "pet_theory/reader.js",
            "site/reviewer-2.svg",
            "site/fonts/*.woff2",
            "site/fonts/*-OFL.txt",
            "LICENSE",
        ):
            for src in ROOT.glob(pattern):
                dest = runtime / src.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)
        subprocess.run(
            [sys.executable, "-I", "-B", str(stage / "scripts/pet.py"), "doctor"],
            check=True,
            stdout=subprocess.DEVNULL if quiet else None,
        )
        expected = fingerprint(stage)
        for skill in destinations:
            if skill.is_symlink() or (
                skill.exists()
                and (
                    not skill.is_dir()
                    or any(f.is_symlink() for f in skill.rglob("*"))
                    or fingerprint(skill) != expected
                )
            ):
                raise SystemExit(
                    f"Existing skill differs. Move {skill} aside before upgrading."
                )
        for i, skill in enumerate(destinations):
            if not skill.exists():
                skill.parent.mkdir(exist_ok=True, parents=True)
                copy = Path(tmp) / str(i)
                shutil.copytree(stage, copy)
                copy.rename(skill)
    if not quiet:
        print(
            f"Installed {destinations[0] / 'SKILL.md'}\n"
            f"Read that skill now and continue setup in {project.resolve()}. "
            "No research permissions were granted."
        )


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    from pet_theory import setup

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--host",
        choices=["codex", "claude"],
        help="install the skill only, without starting setup",
    )
    cli.add_argument("--project", type=Path, default=Path.cwd())
    setup.arguments(cli)
    args = cli.parse_args()
    if args.host and (
        args.config
        or args.show
        or args.template
        or args.start is not None
        or args.confirm
    ):
        cli.error("--host installs only. For setup choose the host inside the form.")
    try:
        if args.host:
            install(args.project, [args.host], quiet=False)
        else:
            setup.command(args, args.project, install)
    except (KeyboardInterrupt, EOFError):
        sys.exit("Setup cancelled.")
    except (ValueError, TypeError, KeyError, OSError, RuntimeError) as exc:
        cli.error(str(exc))
