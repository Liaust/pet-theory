"""Install a self-contained, project-local skill from this checkout."""

import argparse
import hashlib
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


def install(project, host):
    if sys.version_info < (3, 11) or sys.platform == "win32":
        raise SystemExit("Use Python 3.11+ on Linux, macOS or WSL.")
    target = project.resolve()
    for part in (".agents" if host == "codex" else ".claude", "skills"):
        target /= part
        if target.is_symlink():
            raise SystemExit(f"Refusing a symbolic link at {target}")
        target.mkdir(exist_ok=True, parents=True)
    skill = target / "pet-theory"
    with tempfile.TemporaryDirectory(dir=target) as tmp:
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
        )
        if skill.is_symlink() or (
            skill.exists() and fingerprint(skill) != fingerprint(stage)
        ):
            raise SystemExit(
                f"Existing skill differs. Move {skill} aside before upgrading."
            )
        if not skill.exists():
            stage.rename(skill)
    print(
        f"Ready at {skill}. Open SKILL.md or start a fresh agent session in {project}."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--host", choices=["codex", "claude"], required=True)
    cli.add_argument("--project", type=Path, required=True)
    args = cli.parse_args()
    install(args.project, args.host)
