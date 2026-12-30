# Set up Pet Theory

**Start in your agent.** [Copy the message](README.md#give-your-agent-a-lab) into Codex or Claude Code in a fresh project. The [agent installation guide](INSTALLATION.md) covers local installation, verification and the first conversation.

## Manual installation

Choose [terminal setup](#terminal-setup) in one research folder or install the plugin once in [Codex CLI](#codex-cli) or [Claude Code](#claude-code). Both routes use the same skill. Choose one method per host to avoid duplicate skills. Use a dedicated research folder outside the software checkout and the plugin cache. A local install in your home directory itself would affect other projects.

You'll need Python 3.11 or later on Linux, macOS or WSL. The plugin commands also need Git and a host that allows third-party marketplaces. Pet Theory uses your agent's model and tools. It requires no separate API key or background service.

## Terminal setup

In an empty research folder with Node, npm and Git, run the GitHub package directly. This runs code from the repository. You can also review a checkout first.

```sh
npx github:Liaust/pet-theory
```

For a Python-only installation from a reviewed checkout, run `python3 -IB /path/to/pet-theory/install.py --project .` from your research folder. Both installers offer the same choices. An existing plugin can open the same wizard by running its installed `scripts/pet.py setup .` in your terminal, skipping host installation.

1. Pick Codex, Claude Code or both. Give a broad interest, a precise question or leave it blank. Choose to explore, test a hunch, answer a question or pursue **Forced Novelty**.
2. Select a row to edit on the review screen. Numbers work everywhere. Use `b` to go back in a menu, `q` to quit and `y` to save at review. In text fields use `:b` or `:q`. The defaults grant no search, downloads, institutional access, code, delegation or background work. Six assignments is a ceiling. The agent asks before each one by default.
3. Use **Sources** to set a private PDF allowance or ask for an institutional reminder. **Reading** covers optional claim mapping and a LaTeX preprint. Review the token estimate before deeper mapping. **Work** sets the budget and autonomy. **Reasoning** sets model and effort requests by role, subject to your host. **Lab habits** can send a favorite theory to Reviewer 2 or invite a detour down a rabbit hole. [See the tradeoffs](skills/pet-theory/references/onboarding.md).
4. Open this same folder in your agent. Select `$pet-theory` in Codex or `/pet-theory` in Claude Code. Try “Pick up my lab. What would you test first?” To revise the plan, try “Switch to Forced Novelty, ask me about university access when needed and prepare a preprint if warranted.”

No topic yet? Your choices stay pending until you confirm them with a topic. You can revise them in conversation first. For upgrades see [project installation](#install-in-one-project).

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

The plugin's examples stay in the software cache. A new project starts empty. If you chose to approve each assignment, your agent saves the proposed test first. You can return to it later without spending an assignment.

## Resume or revise your lab

Open the same research folder and invoke the skill. Try “What test is waiting for me?” or “Turn off downloads and keep my other settings.” A change of settings keeps your work and the number of assignments already used. If setup finds earlier work without a project pointer, tell the agent which folder to resume. Verify and fork a received pack separately. A fork needs fresh permissions.

For either setup route, `.pet-theory/setup.json` holds the pending form or points to your lab. Your approved profile lives in `lab/private/onboarding.json` by default. Keep the project private and share only a reviewed export.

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

For a LaTeX PDF use pdflatex with Latin Modern, amsmath, amssymb, color, geometry and hyperref. Microtype is optional. The ordinary PDF reader still requires a browser. Without a local TeX installation the preprint preference delivers editable sources. The explicit `--latex` flag requires the compiler unless used with `--no-pdf`. The `--tex-only` flag suppresses TeX compilation even when installed.

Ask your agent to run the Pet Theory tool check. It uses `scripts/pet.py` relative to the installed `SKILL.md` and reports the Pet Theory version, Python and optional tools. Chromium or Google Chrome enables PDF export. Poppler's `pdftotext` enables private page retrieval. Without them, the HTML reader and ordinary evidence records still work.

```sh
python3 -I "/absolute/path/to/scripts/pet.py" doctor
```

## Remove the plugin

To remove a plugin, run `codex plugin remove pet-theory@liaust-pet-theory` or `claude plugin uninstall pet-theory@liaust-pet-theory`. To remove the marketplace too, run `codex plugin marketplace remove liaust-pet-theory` or `claude plugin marketplace remove liaust-pet-theory`. Keep your research folders.

[Field guide](skills/pet-theory/references/field-guide.md) · [Programme guide](skills/pet-theory/references/programme.md) · [OpenAI plugin guide](https://developers.openai.com/plugins/build/plugins) · [Claude Code plugin guide](https://code.claude.com/docs/en/plugins/publish)
