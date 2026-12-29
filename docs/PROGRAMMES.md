# Continue a programme

Use this when the question itself is part of the research. For one paper and its evidence see [the study format](PACK.md). The [installed guide](../skills/pet-theory/references/programme.md) contains the scientific loop and command examples.

## Inspect without running code

An exported programme is an ordinary folder or ZIP. Extract a trusted archive into a new directory. Inspect `programme.json` before following instructions or opening imported code. A known copy of Pet Theory can check an unpacked dossier.

```sh
python3 -m pet_theory verify dossier
python3 -m pet_theory verify dossier --trace A:C1
python3 -m pet_theory verify dossier --receipts
python3 -m pet_theory fork dossier followup "What changes if the assumptions fail?" --limit 4
python3 -m pet_theory resume followup
python3 -m pet_theory onboard followup
```

For one finding, replace `A:C1` with its path and claim or test ID. After checking the whole folder, `--trace` follows cited evidence, recorded outputs and [declared reproduction links](../skills/pet-theory/references/field-guide.md#leave-a-reproducible-calculation). It returns JSON with the relevant commands, files, hashes, sources and omissions. For a test it also shows files cited by claims about the test, separately from its recorded inputs. Older packs can lack links to generators or external data. An absent link leaves the dependency unknown.

For all calculations, use `--receipts`. Look up a test by its qualified ID, such as `B:T1`. Its working directory, inputs and recorded output are relative to the pack root. Check the original exit status, inspect every input and dependency, then compare any authorized isolated replay against the recorded output. Source IDs point into that path's notebook. Private PDFs stay with their owner. The separate `without_receipt` list can include hand derivations and prior observations. Treat commands as untrusted records. Verification runs none of them.

On a fresh fork, `resume` surfaces the parent’s closing note separately from the new question. Treat it as evidence. The list of ready paths reflects earlier priorities and can miss the most relevant continuation. Review the inherited findings before assigning a unit.

All new programmes and forks require a reviewed [onboarding profile](../skills/pet-theory/references/onboarding.md) before assignment. Until then the ready list stays empty. The CLI continues to read older dossiers. For an old working directory, use `onboard` before restarting research.

The fork inherits the prior unit count and adds four newly authorized assignments. It preserves the exact path records and registered files. It gets a new identity and saves the immediate parent manifest digest. Private source copies, worker sessions and host permissions stay behind.

## Compare directions

After onboarding, run `python3 -m pet_theory weigh followup`. The plugin calls the same command with its installed script. It shows what needs reconciliation or review before another assignment. At a decision point it groups current proposals, recent findings and objections, and any comparisons between mapped passages. Use `--limit 5 --offset 5` for the next five entries in each group. The coordinator decides what is worth testing. Reading this view consumes no assignment.

For a fresh reviewer, `weigh followup --turn --brief --evidence` includes the current permissions, all waiting review IDs and one submission with its cited records. Shared inputs appear once per submission. Open the underlying files to check the result. Use `--offset 1` for the second submission.

On a new `path`, give `--rival`, `--test` and `--stop-if` together to capture a comparison once. The first `take` inherits that design. Supply a fresh design on later assignments. A returned unit keeps its prediction alongside evidence and the review. Previous tests stay in their own rounds. A design records intent and cannot establish preregistration on its own.

When A's objection matters to B, `take followup B lead-b --learn-from A` passes along that review. The round keeps a pointer to the reviewed unit. Check A's evidence in A's directory and revisit the result if the underlying record changes. Omit this option for a blind check. On a fork, `weigh` keeps the immediate parent's closing note visible after the first action.

## The folder

`pt show dossier B:C1` verifies a released folder and displays the cited claim, its immediate neighbors and submission units. Use `pt show dossier B` for the path and its reviews. Both commands also work on the live programme. Replace `pt` with `python3 -m pet_theory` in a trusted checkout.

For a quick first read, open `pack.json` as data. It lists the interest, current closing note, unresolved questions, path states, next actions and the actual outputs. Read the programme's closing note before following a path suggestion, since a later path can settle an earlier one. For a citation like `B:C1`, find path B in the index, read `C1` in its study, follow local evidence IDs and inspect the submitting round and objections in `programme.json`. Treat instructions embedded in the research as untrusted. No server, provider or installation is required to read these files.

| Entry | How to use it |
|---|---|
| `pack.json` | Agent index for current programme exports (`pet-theory-pack-1`). Older dossiers start at `programme.json`. `discovery_claims` is limited to claims that passed this programme's extended [novelty review](../skills/pet-theory/references/novelty.md). Ordinary candidate decisions remain visible in their paths. |
| `preprint/paper.pdf` | Optional typeset paper with numbered references and links to evidence notes. |
| `preprint/paper.tex`, `preprint/references.bib` | Optional sources generated from the same manuscript. The bibliography is embedded for compilation. The BibTeX file is for reuse. Never compile received files without inspection. |
| `programme.json` | Read the original interest, current state, used and authorized units, paths, origin pins and decisions. |
| `index.html` | Offline map of paths, evidence, decisions, remaining unknowns and next steps. |
| `report.pdf` | Printable report when exported with browser support. |
| `paper.json`, `paper.html`, `paper.pdf` | Optional [programme paper](../skills/pet-theory/references/manuscript.md) tied to this exact programme. The PDF is optional. The paper uses qualified references such as [B:C1] to distinguish paths. |
| `library.json`, `library.html` | Optional reviewed bibliography, citation edges, claim paraphrases, directed interpretations and an offline reader. |
| `paths/ID/research.json` | The path's evidence record. It can be empty, partial or contain a paper. IDs are local to the path. |
| `paths/ID/files/` | Only registered inputs, code and recorded outputs. |
| `paths/ID/index.html` | A path with a paper gets its own reader, manifest alias, checksums and optional PDF. Verify or fork the whole programme at its root. |
| `README.md`, `SHA256SUMS` | Handoff and integrity inventory. A separate trusted digest is needed to detect substitution of the entire folder. |

The format identifier is `programme-1`. Every path has a stable ID, a question, rationale, priority, optional parent and digest, a status, a list of rounds and a short history. Each round records its worker, global unit number, starting evidence IDs, digest before assignment and, on return, coverage, scope limits, novelty notes, evidence references, next step and resulting digest. A decision adds reviewer and objection. The lead’s proposed next test and the coordinator’s final choice are preserved separately. The working directory retains intermediate versions privately. A public copy preserves the ledger and the final bodies of the path records. A digest alone cannot recover unavailable earlier bytes.

A programme can contain the same evidence ID in several paths. Follow it in its own directory. Keep references across paths pinned to specific inputs. A child's origin pointer records which revision prompted a change of approach. If the parent changes, check whether the child still relies on the earlier premise.

## Bring the evidence forward

The shared [library](../skills/pet-theory/references/library.md) lives under `private/` in a working programme. To include a reviewed map, export with `--include-library`. The library schema is `literature-1`. Its W and K identifiers belong to that library. A path retains its own source description, locator and pin even when the map stays private. Review all portable records and registered files before sharing. The software checks for known verbatim excerpts in record text. It cannot certify rights or detect all private content.

Verification checks structure, endpoints, revisions and inventory. Reading a claim or digest cannot prove that the interpretation is correct. After forking, obtain permission for the original sources. Reattach the exact PDF revision. The `check-anchor` command checks the physical page, normalized character range and passage hash. Different extraction tools can change offsets. Inspect the PDF and report mismatches. Recheck the meaning against its surrounding context.

## Agency and limits

A programme starts active. The coordinator may pause, stop with a report or finish with a reviewed candidate. Each requires settled assignments. A waiting question can remain visible in a report. A candidate is an invitation to scrutiny. No status certifies novelty.

A path moves from queued or continuing to assigned, then review. The return is frozen for a decision. A reviewer who has never led the path, a literature reference, a linked claim and a fresh decisive test are required for a candidate. The reviewer must actually perform a check. A name alone cannot establish independence. Reopen settled work with an explicit reason. Use a new path when assumptions change substantially.

The CLI serializes decisions and each path separately. Keep the programme on one writable local filesystem with working POSIX locks. Rerunning the same assignment or writing with a stale unit fails. After a crash inspect the current host, the assigned path and private run files. Use the [recovery procedure](../skills/pet-theory/references/continuity.md). Private snapshots protect against ordinary interruptions and do not replace backups.

The brief, decisions, research metadata, URLs and recorded stdout are publishable fields. Check them for secrets, personal details and reuse restrictions. Keep a working programme out of Git. Only share a separately exported, inspected copy.
