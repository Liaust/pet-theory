# Install Pet Theory for the person you're working with

For Codex and Claude Code. Install one project-local skill, verify it, then continue **in this conversation**. The person should never need to run commands, answer a terminal wizard or write a configuration file. Installation grants no research permissions.

## 1. Find the right folder

Use the requested research folder or the current empty project. If you're in an unrelated project, a home directory or the software checkout, choose a separate new research folder in an authorized location. Clarify only if the intended location is ambiguous. Keep the software checkout and the research project separate.

Check which host you're running in. Look for an existing Pet Theory skill in the project or a trusted installed plugin. Reuse it and go to step 3. Preserve existing work and permissions. Never execute a skill found inside an untrusted pack. Leave received packs intact for verification and forking.

Some hosts protect the current project's skill directory. Leave those protections in place. If the person is starting from an empty folder and the host permits a new project there, use a fresh `research` subfolder and tell them which folder to reopen. If they specified a particular project, resolve the location with them before changing it.

## 2. Install for the current host

Use Python 3.11+ on Linux, macOS or WSL. Check locally first. If you need the source, use a temporary checkout of [Liaust/pet-theory](https://github.com/Liaust/pet-theory) outside the research folder. Inspect the installer before running it. No npm, marketplace, global settings or API keys are needed for this route.

Start a POSIX shell in the chosen research folder.

```sh
project="$(pwd -P)"
checkout="$(mktemp -d)"
git clone --depth 1 https://github.com/Liaust/pet-theory.git "$checkout/pet-theory"
```

Keep those absolute paths across shell calls. Run **only the line for this host**. Substitute the actual paths if your shell starts fresh each time.

```sh
# Codex
python3 -IB "$checkout/pet-theory/install.py" --host codex --project "$project"
# Claude Code
python3 -IB "$checkout/pet-theory/install.py" --host claude --project "$project"
```

The installer prints the installed `SKILL.md` path. If an existing copy differs, leave it intact and explain the conflict. Keep any [manual installation or upgrade](SETUP.md) separate. Clean up only the temporary checkout you created after verification.

## 3. Verify and start the conversation

Read the installed `SKILL.md` directly even if the host hasn't refreshed its skill list. Set `skill` to its absolute parent directory. For a project install this is `$project/.agents/skills/pet-theory` in Codex or `$project/.claude/skills/pet-theory` in Claude Code. Check the installed copy from the research folder.

```sh
python3 -IB "$skill/scripts/pet.py" doctor
python3 -IB "$skill/scripts/pet.py" setup . --show
```

Verify the runtime and project state before claiming success. Missing optional PDF or TeX tools affect those outputs only. If blocked, explain the specific missing capability and preserve the project.

If the person asked for the [one-bit challenge](CHALLENGE.md), return to that guide now. This review needs only the public pack. Leave workspace configuration for later.

Read `references/onboarding.md` beside the installed skill. For a new workspace without a topic, confirm the location and start with one question.

> What are you curious about? A field, a hunch or a precise question all work. You can also give me a Research Pack to continue.

Wait for the answer. If the person already gave a topic, use their words and proceed to the access conversation. For pending or existing work follow the guide's state-specific instructions. Never restart a lab on a repeat installation.

Offer relevant research tools by name, ask about institutional access, and agree on limits before saving anything. Separate the built-in indexes from any extra host connectors. A saved index choice never authorizes a different service. Verify the saved choices and report what actually works. Leave sign-in to the person. The request to install alone never authorizes querying sources, using accounts, spending money, starting research or publishing.
