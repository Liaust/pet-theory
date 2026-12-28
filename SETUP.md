# Set up Pet Theory

Install once in [Codex CLI](#codex-cli) or [Claude Code](#claude-code). For a portable copy in a single folder, use the [project installer](#install-in-one-project). Choose one method per host to avoid duplicate skills.

You'll need Python 3.11 or later on Linux, macOS or WSL. The plugin commands also need Git and a host that allows third-party marketplaces. Pet Theory uses your agent's model and tools. It requires no separate API key or background service.

## Codex CLI

Run these commands in a terminal to add the [repository](https://github.com/Liaust/pet-theory) as a marketplace and install the plugin for your user account.

```sh
codex plugin marketplace add Liaust/pet-theory
codex plugin add pet-theory@liaust-pet-theory
```

Open an empty research folder in a fresh Codex session. Type `$`, select Pet Theory and send it. The full skill name is `$pet-theory:pet-theory`.

If it's missing, check `codex plugin list --marketplace liaust-pet-theory` and `/skills`. If your CLI lacks `plugin add`, use the project installer.

## Claude Code

Run these commands in a terminal to add the same marketplace and install the plugin for your user account.

```sh
claude plugin marketplace add Liaust/pet-theory
claude plugin install pet-theory@liaust-pet-theory
```

Open an empty research folder in a fresh Claude Code session. Send `/pet-theory:pet-theory`. If the skill is missing, check the Installed and Errors tabs in `/plugin`.

## Start a conversation

You can invoke the skill on its own. Your agent should ask what you're curious about. A field, a hunch or a question is enough. You can also ask for Pet Theory in ordinary language. If your host doesn't select it, invoke the skill explicitly.

The agent checks local tools and [proposes a first pass](skills/pet-theory/references/onboarding.md). Decide what it can access, whether it can run code or use other agents, and how far it should go. Keep sign-ins in your own browser. Review the [reading estimate](skills/pet-theory/references/library.md) before approving detailed claim mapping. A [foreground run](skills/pet-theory/references/continuity.md) needs separate permission.

Keep research outside the software checkout and plugin cache. The plugin caches the public repository. Its example studies stay there. A new project starts empty and uses none of that data. To resume, reopen your research folder and invoke the same skill.

## Install in one project

Review [install.py](install.py) in a separate checkout. From its root, run one command for your host. Replace the path with your research folder's absolute path.

```sh
python3 -I install.py --host codex --project /absolute/path/to/project
```

```sh
python3 -I install.py --host claude --project /absolute/path/to/project
```

| Host | Skill in a fresh session | File to open if discovery fails |
|---|---|---|
| Codex | `$pet-theory` | `.agents/skills/pet-theory/SKILL.md` |
| Claude Code | `/pet-theory` | `.claude/skills/pet-theory/SKILL.md` |

This installs the same skill and runtime without the examples. You can move the project or remove the checkout. Running the installer again checks an identical copy. To upgrade, move the previous skill folder outside the skills directory first. To uninstall, remove only that skill folder.

## Check the installation

Ask your agent to run the Pet Theory tool check. It uses `scripts/pet.py` relative to the installed `SKILL.md` and reports the Pet Theory version, Python and optional tools. Chromium or Google Chrome enables PDF export. Poppler's `pdftotext` enables private page retrieval. Without them, the HTML reader and ordinary evidence records still work.

```sh
python3 -I "/absolute/path/to/scripts/pet.py" doctor
```

## Remove the plugin

To remove a plugin, run `codex plugin remove pet-theory@liaust-pet-theory` or `claude plugin uninstall pet-theory@liaust-pet-theory`. To remove the marketplace too, run `codex plugin marketplace remove liaust-pet-theory` or `claude plugin marketplace remove liaust-pet-theory`. Keep your research folders.

[Field guide](skills/pet-theory/references/field-guide.md) · [Programme guide](skills/pet-theory/references/programme.md) · [OpenAI plugin guide](https://developers.openai.com/plugins/build/plugins) · [Claude Code plugin guide](https://code.claude.com/docs/en/plugins/publish)
