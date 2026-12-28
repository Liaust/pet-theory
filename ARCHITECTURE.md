# How an investigation works

A person brings an interest and an agent. The question can emerge from the investigation. The [project skill](skills/pet-theory/SKILL.md) teaches the agent the procedure. A local Python tool makes records, checks references, runs explicit commands and prints the handoff. Only the host agent needs access to a model or literature search.

## From an empty folder

1. **Install.** [The plugin](SETUP.md) exposes the same skill in new folders through a host marketplace. Its cache includes the public examples. Alternatively, [the installer](install.py) copies the skill, Python runtime source, reader assets and licenses into one project's skills directory without the examples. The copied skill works after the original clone disappears. Both begin with an empty research workspace.
2. **Scope.** Check actual access. Ask for a topic if needed. For a broad interest, open a programme and look for competing approaches. For a specific question, start with a single study. Ask before extending the cost of the investigation. A full claim map and later Lean work are independent choices.
3. **Investigate.** An orchestrator owns the workspace. It can hand separate questions to path leads, each with a separate folder and a concrete check. A lead can ask a helper for an independent calculation or an objection. The orchestrator inspects returned evidence and integrates only what survives. Follow the [worker guide](skills/pet-theory/references/paths.md) when the host permits delegation. The same procedure works in one session. Host tools start agents. The programme tracks reservations and reviews.
4. **Record.** A stable ID names each source, claim, test and file. A claim carries its limits and references. A source has a locator. An optional private copy gets a digest. A test separates the method, what ran and how to interpret it. The agent records consequential changes and next actions. The reader and status page use those records without a second narration pass.
5. **Share.** Pause, stop or finish the programme and export to a new directory. The [programme folder](docs/PROGRAMMES.md) can include several papers or none. It carries the proposals, evidence, decisions and remaining openings. A second agent can verify it and fork with a fresh allocation. A single [study](docs/PACK.md) can travel on its own and be forked under a new question.

## Shared sources and research permissions

The [onboarding profile](skills/pet-theory/references/onboarding.md) is private and tied to a single working programme. New programmes and all forks require it before dispatch. The CLI checks operations it owns, including searches, private PDF copies, mapping reservations, code execution, assigned paths and foreground turns. Actual tool permissions, context budgets, helper concurrency and model selection belong to the host. A host role definition is a request. Check which settings took effect.

The coordinator keeps the [bibliography](pet_theory/library.py) and [reading records](pet_theory/evidence.py) under the programme lock. A document digest identifies the local PDF. One extraction supports multiple readers. References connect indexed papers. Optional claim records bind paraphrases to pages, normalized text ranges and passage digests. Directed relationships carry the researcher's interpretation. A source in an individual path can reuse the same pin. The [offline reader](pet_theory/atlas.py) renders these records without a second model pass.

Keep the entire working folder private. Review the export, including filenames, notes, code, stdout, landing pages and direct public PDF links. An [optional library export](docs/PROGRAMMES.md) preserves the graph. The next person can reacquire the documents and check the same passages without access to the first person's session.

## How paths fit together

[The coordinator](pet_theory/programme.py) records the mission and a ledger of assignments in `programme.json`. Each reservation consumes a unit before the worker starts. Each path is a separate study under `paths/ID`. The lead supplies the assigned unit number when changing it. Separate paths can advance concurrently. A submission freezes the evidence for review. The reviewer can continue the question, branch from it, or settle it with a scoped judgment. The programme keeps the parent digest for later comparison. Path identifiers and worker names support coordination. They provide no authentication or sandbox.

An agent that loses context can use `resume` to see pending assignments, returns and decisions. The optional [foreground driver](skills/pet-theory/references/continuity.md) passes operator scope to a trusted command, waits for its exit and checks durable progress before authorizing another turn. It has a separate lock and private turn receipts. A failure or abandoned receipt calls for inspection and explicit reconciliation. Neither a work unit nor a process count measures tokens. Use the host to control cost and permissions.

The [programme tracker](pet_theory/frontier.py) renders from this ledger and the individual evidence records. The working version updates on coordinator checkpoints and refresh. [Export](pet_theory/program_pack.py) pins the final state of each path, carries the history and generates static readers for papers. Earlier private snapshots remain in the workspace.

## Inside each study

For a potentially original result the coordinator can give a [reviewer](pet_theory/challenge.py) one submitted path and its registered files. A structured return identifies the path, unit, notebook digest and evidence. The coordinator decides whether the result warrants more work. The research record can carry a reviewer's objection, method, assessment of earlier work and finding. These fields cannot authenticate reviewer identity.

After review, [a programme paper](pet_theory/manuscript.py) can cite several independent paths. Its input pins the exact programme manifest. The programme in turn pins the notebooks and files. The reader resolves qualified references and follows evidence links without changing the research records. On a fork the previous paper goes into private context beside the parent manifest. A new export needs its own manuscript.

| Path inside a workspace | Purpose | On export |
|---|---|---|
| `research.json` | Authoritative working record | Validated content becomes the manifest, including history |
| `status.html` | Open after a checkpoint and refresh to see changes | Replaced by a standalone reader |
| `files/` | Files prepared for the reader | Only explicitly registered artifacts, including captured stdout |
| `private/` | Source copies, previous records, staging directories, stderr, local lock, immediate parent snapshot | Excluded |

[The CLI](pet_theory/__main__.py) serializes mutations with a local POSIX file lock. [The recorder](pet_theory/workspace.py) preserves the last manifest before replacing the current one. It saves a running state before starting a command and passes the lock descriptor to the child. Readers can inspect the last committed state during a run. A new session calls `resume`. There is no timer, retry daemon or distributed lock.

## Where automation stops

A command must match explicit arguments. The runner stages declared inputs in a new directory and uses no shell of its own. Code still runs under the invoking user's account, with access to the environment, network and filesystem. Inspect it first. Use a disposable isolated environment for material you do not trust.

A zero exit produces a receipt and a pending interpretation. A nonzero exit records failure. A killed coordinator can leave a running entry even after the child exits. Inspect private run files and any outside effects, close uncertainty as interrupted and use a new ID for a deliberate retry. The lock cannot account for detached programs or remote jobs.

[Validation](pet_theory/model.py) checks file contents, references and some invalid conclusions. It cannot judge whether a paper supports a claim, license a dataset or detect every disclosure. [Export](pet_theory/release.py) stages and verifies a snapshot before making it available. Review every field and selected file before sharing.
