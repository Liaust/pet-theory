# How an investigation works

A person brings a question and an agent. The [project skill](skills/pet-theory/SKILL.md) teaches the agent the procedure. A local Python tool makes records, checks references, runs explicit commands and prints the handoff. Only the host agent needs access to a model or literature search.

## From an empty folder

1. **Install.** [The installer](install.py) copies the skill, Python runtime source, reader assets and licenses to one project's skills directory. The host can load it next time. The copied skill works after the original clone disappears. The two example studies stay in the product repository.
2. **Scope.** Check actual access. Ask for a topic if needed. Narrow a broad hunch by naming an alternative explanation and a result that could change the answer. Ask before extending the cost of the investigation. A full claim map and later Lean work are independent choices.
3. **Investigate.** An orchestrator owns the workspace. It can hand separate questions to path leads, each with a separate folder and a concrete check. A lead can ask a helper for an independent calculation or an objection. The orchestrator inspects returned evidence and integrates only what survives. Follow the [worker guide](skills/pet-theory/references/paths.md) when the host permits delegation. The same procedure works in one session.
4. **Record.** A stable ID names each source, claim, test and file. A claim carries its limits and references. A source has a locator. An optional private copy gets a digest. A test separates the method, what ran and how to interpret it. The agent records consequential changes and next actions. The reader and status page use those records without a second narration pass.
5. **Share.** Export into a new directory. Check the paper and observed result on another machine or in a fresh copy. A second agent can use the [pack](docs/PACK.md) directly. Forking keeps earlier evidence intact and starts a fresh paper under a new question.

## Where the state lives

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
