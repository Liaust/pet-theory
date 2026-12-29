![Pet Theory — Reviewer 2 brings you a marked-up paper](site/social.png)

# Pet Theory

**Science belongs to everyone. Including you.**

Pet Theory is an open-source research lab for your AI agent. “I like the night sky” is a complete brief. You can also bring a problem you’ve worked on for years and [set the constraints](#what-makes-a-direction-worth-pursuing) before you know which approach to try.

Your agent can search the literature for an open question, test competing ideas and ask another investigator to challenge the result. Follow the work on a local map. A research pack keeps the evidence and code alongside the objections, dead ends and next question.

[Set up your agent](SETUP.md) · [Explore a field](docs/PROGRAMMES.md) · [Read a paper](site/study/paper.pdf) · [Take the study](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/study.zip)

## Start in an empty folder

Have Node, npm, Git and Python 3.11+? Run the [terminal installer](SETUP.md#terminal-setup) in your research folder.

```sh
npx github:Liaust/pet-theory
```

Choose Codex, Claude Code or both. Enter an interest or a precise question, or leave the topic blank. Reviewer 2 will show you the settings before anything is saved. Your agent can change them later. No research runs during installation.

Try **Forced Novelty** to keep looking past familiar answers. The agent has to design a test, face a skeptic, compare the closest work and get an independent recheck before reporting a candidate. If the search runs out of room, take home the paths that failed and what remains worth trying. No guarantee of priority.

## Start in your agent

Install the plugin for [Codex](SETUP.md#codex-cli) or [Claude Code](SETUP.md#claude-code). Open an empty folder in your agent and select Pet Theory. Tell it what interests you, describe the test you need or give it a pack to continue. The whole conversation happens there, including setup and decisions about cost and access.

In Codex CLI, run these two commands in your terminal.

```sh
codex plugin marketplace add Liaust/pet-theory
codex plugin add pet-theory@liaust-pet-theory
```

In Claude Code, use the in-session install command.

```text
/plugin install pet-theory --marketplace Liaust/pet-theory
```

The [single-project installer](SETUP.md#install-in-one-project) also works without a marketplace. Both routes use the same skill and Python 3.11+ runtime on Linux, macOS or WSL. Chromium or Google Chrome prints the PDF. For an HTML-only handoff, export with `--no-pdf`.

Your agent supplies research tools, model access and judgment. Pet Theory installs no background service. Review generated code before running it.

## From an objection to a paper

Ask for a [LaTeX preprint](skills/pet-theory/references/scientific-writing.md) for people and a [research pack](docs/PROGRAMMES.md#the-folder) for the next investigator. The pack works offline. An agent can start with `pack.json` and follow a claim to the exact notebook, source, test and decision. No registry account required.

When a result looks promising, a separate reviewer can [challenge one submission](skills/pet-theory/references/challenge.md). Your agent can then [write a paper](skills/pet-theory/references/manuscript.md) across the reviewed paths. Follow a claim to its test, sources, files and objections. The complete report also preserves what failed and what was left open. A new agent can start with those questions, even on a different machine.

## What goes into a first pass?

Your agent will [propose a scope](skills/pet-theory/references/onboarding.md) before research starts. A reasonable first pass is one agent, public search and up to three private PDFs. You can stay local, select a Zotero collection, offer library access through a browser or assemble a team. Choose the reasoning effort and model for each role where your host allows it.

The [shared library](skills/pet-theory/references/library.md) remembers which paths used each paper. Explore references and citations, then decide whether a disagreement warrants a closer read. The agent can estimate how much text it would need to read, show you the tradeoff and map individual claims **only with your approval**. This can take substantial tokens.

Open the two maps from the local tracker. One shows the research paths. The other shows which papers cite each other and how specific claims support, qualify or challenge one another. Each mapped claim points back to an exact page. You can release the reviewed map with the programme. PDFs, private excerpts and permissions stay local.

[Available sources and access choices](skills/pet-theory/references/access.md) · [Reading experiment](docs/READING.md) · [What gets lost in a cheaper claim map?](docs/GRAPH-TRIAL.md) · [Does the map pay for itself?](docs/WORKFLOW-TRIAL.md)

## How long can it work?

Choose an allocation and let the coordinator move from experiment to review to the next direction. Independent path leads can work concurrently where the host permits. The programme survives context changes as files. Reopen it with your agent or use the optional [foreground driver](skills/pet-theory/references/continuity.md) for a bounded sequence of fresh agent processes.

A work unit counts one assignment. The driver can hand a saved submission to a fresh reviewer after a host failure and check a token budget between turns. Both controls are opt-in. After a stop, inspect `pt resume lab`. With authorization, [continue the unused allocation](skills/pet-theory/references/continuity.md#optional-controls-for-one-launch) with `drive --resume TURN_ID`. Missing usage blocks metered continuation. Set hard spending and runtime limits in your host.

Want to check a finding? Ask your agent to trace a claim in the pack. It can show the tests, input files, recorded outputs and missing data before running anything. A useful negative result is welcome. No amount of computation guarantees an original discovery.

[Programme procedure](skills/pet-theory/references/programme.md) · [Research packs](docs/PACK.md) · [What we verified](docs/VERIFICATION.md)

## What makes a direction worth pursuing?

Imagine you model how dye moves through water. A wall cuts across your simulation grid, leaving a sliver of water in one cell. You give your agent a brief with strict limits and no proposed method.

> Look for an original contribution to finite-volume advection on cut cells. Use explicit updates, conserve mass and keep concentrations nonnegative. Hold the grid spacing and time step fixed as the sliver shrinks.

Your agent could compare how the closest papers handle tiny cells. Suppose an existing method already meets every requirement. Reviewer 2 still wants to know what happens to a narrow streak of dye. A method can conserve every drop and blur the streak beyond recognition.

Decide how much error in peak concentration you can tolerate. Send a pulse of dye along a straight wall at constant speed. Shift the wall between runs to shrink the sliver. For each run, average the exact solution over the same cells and compare the two peaks.

If the error exceeds your tolerance, keep the failed run. Another investigator can [pick up the pack](docs/PROGRAMMES.md) and test whether the error depends on the wall angle. A reproducible case that exposes an overlooked accuracy limit could be a contribution. The [next checks](skills/pet-theory/references/discovery.md) include looking for the same limit in earlier work and ruling out a bug in the calculation.

## Prove us wrong

**What does one bit change in a model of quantum correlations?** [Explore the planar Bell trade-off](https://github.com/Liaust/planar-bell-tradeoff). The planar Bell preprint inspired Pet Theory. A later investigation used Pet Theory to follow six paths without the preprint. [Check a provisional result](https://github.com/Liaust/planar-bell-tradeoff/blob/main/FIELD.md) or [continue from a research pack](https://github.com/Liaust/planar-bell-tradeoff#continue-the-research).

**Does it rain more on weekends in Groningen?** We compared 1,564 full local weeks of [KNMI weather observations](https://www.knmi.nl/nederland-nu/klimatologie/uurgegevens) at Groningen Airport Eelde from 1991 to 2020. A fresh agent received the exported folder, reproduced the output byte for byte and tried a different definition of rainier.

| Daily measure | Weekends | Weekdays | Weekend difference | Approx. 95% year-block interval |
|---|---:|---:|---:|---:|
| [Precipitation depth](site/study/) | 2.228 mm | 2.191 mm | +0.037 mm | −0.083 to +0.155 mm |
| [Precipitation duration](site/challenge/) | 113.444 min | 112.734 min | +0.710 min | −4.711 to +6.407 min |

Both intervals span zero. One airport gauge measures all forms of precipitation. That leaves plenty of room to disagree about a particular neighbourhood or the timing of a bike ride.

[Original PDF](site/study/paper.pdf) · [Original ZIP](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/study.zip) · [Follow-up PDF](site/challenge/paper.pdf) · [Follow-up ZIP](https://raw.githubusercontent.com/Liaust/pet-theory/main/site/challenge.zip)

Unzip either study and open `index.html`. Or, after inspecting the code, try the example from the repository root.

```sh
python3 -m pet_theory verify site/study
(cd site/study/files && python3 analyze.py)
python3 -m pet_theory fork site/study ../daylight "Does the pattern hold in daylight hours?"
python3 -m pet_theory resume ../daylight
```

The website shows public examples and installation links. New investigations begin with no papers or data. Your tracker, claim map, code, PDF and research pack live in your own folder. Keep the working folder private. Only share a reviewed export.

## Build and inspect

```sh
python3 -m unittest discover -s tests
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [the local website](http://127.0.0.1:8000/). The original dog, Reviewer 2, fetches the paper you hoped didn't exist. Click him.

[Vision](VISION.md) · [Product](PRODUCT.md) · [Architecture](ARCHITECTURE.md) · [Brand](BRAND.md) · [Verification](docs/VERIFICATION.md) · [Roadmap](ROADMAP.md)

Apache-2.0 covers the software and original materials. [Anton](site/fonts/anton-OFL.txt) and [Inter](site/fonts/inter-OFL.txt) carry their own licenses. The example credits [KNMI](site/study/files/README.md) for the source observations. Research packs have independent terms.
