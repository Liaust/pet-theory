# Set up Pet Theory

Use a project folder where the user wants their research. Install only when requested. A host agent handles reasoning, literature access and writing. No extra API key, system service or global configuration is needed.

1. Detect the current agent and project. Check Python 3.11 or newer on Linux, macOS or WSL. Chromium or Google Chrome enables PDF export. With only Python you can use the offline HTML reader and print from another browser. Ask before adding missing dependencies.
2. Clone [this repository](https://github.com/Liaust/pet-theory) into a separate temporary directory or use a reviewed checkout. Inspect install.py. From that checkout run the matching command below, replacing the project path with an absolute path.
3. Read the installed SKILL.md. Ask what the person wants to investigate, broad or specific. An interest alone is enough. Follow [onboarding](skills/pet-theory/references/onboarding.md). Offer a first pass and confirm paper access, team settings, limits, code and autonomy together. Leave everything unapproved off. Check which tools and roles the host actually supports. Keep accounts and login steps in the person's own browser.
4. For sustained work, use the [programme guide](skills/pet-theory/references/programme.md). The optional [foreground driver](skills/pet-theory/references/continuity.md) starts bounded fresh host turns only with explicit authorization. For later sessions open the project and invoke `$pet-theory` in Codex or `/pet-theory` in Claude Code. If discovery is unavailable, tell the agent to read the installed SKILL.md directly.

Run the installed script's `doctor` command to check local tools. Poppler's `pdftotext` enables private page retrieval and evidence checks. Without it you can still index works, follow citations, read accessible originals through approved tools and record ordinary evidence. Once PDFs are available, [estimate the reading cost](skills/pet-theory/references/library.md) and ask separately about claim mapping. Show the tracker and the exact way to resume.

### Codex

```sh
python3 -I install.py --host codex --project /absolute/path/to/project
```

### Claude Code

```sh
python3 -I install.py --host claude --project /absolute/path/to/project
```

The installer stages a copy under .agents/skills/pet-theory (Codex) or .claude/skills/pet-theory (Claude Code). The project can move or the source checkout can be removed. No study is installed. No records are sent to us. Your agent's ordinary settings for model use, search and file access still apply.

Run the same installer again to check an identical installation. To upgrade, move the previous skill folder outside the skills directory first. To uninstall, remove only that skill folder. Keep your studies separate. Pet Theory will never need them for installation.

[Read the field guide](skills/pet-theory/references/field-guide.md) for commands, evidence records, checks and resumption.
