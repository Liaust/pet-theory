# Write from settled evidence

First use [scientific writing](scientific-writing.md) for the argument, field-specific structure, bibliography and final review. When `discovery_required` is true, the programme must be complete. Cite a claim from `candidates` and its exact nearest source in the abstract or body. Otherwise deliver the report without `--paper`.

Write a programme paper only when there is a specific result worth communicating. It can be a counterexample or a precise limit on what the evidence can establish. Deliver a report alone if the evidence is insufficient. The agent writes and checks the paper. Do not ask the researcher to prepare JSON.

## Before writing

1. Read the actual sources, controls, failed approaches and reviews. Check for an equivalent prior result, including under different terminology. For a proposed contribution, [seek a separate challenge](challenge.md). Narrow or drop any claim the evidence cannot defend.
2. Before closing a path with a central calculation, [link its final recipe and any external inputs](field-guide.md#leave-a-reproducible-calculation) to the results they cover. Resolve outstanding work and use `finish`, `stop` or `pause` with the appropriate closing note. Keep claims and tests in their own path notebooks.
3. Run `pt manuscript lab`. Read the scope and limitations. Copy only its `template` object into `lab/private/draft.json`. Leave the version and programme digest intact. Read `pt show lab A` and the cited notebooks as needed.

## Draft and check

For a proposed contribution, compare the original interest with the reviewed `scope`, `difference` and `importance` in the candidate record. Show the consequence in the argument, with the evidence that supports it. Say explicitly which part of the original request remains open. A narrower result may warrant its own paper.

Write the document in `paper`. Give a clear title, an accurate byline with agent work disclosed, a precise abstract, titled sections with paragraph text in `body`, limitations and questions that a new investigator can actually test. Describe the data or assumptions, methods, results and strongest contrary evidence. Distinguish exploration, a confirmatory test and a proof. State what is already known, what you established and the boundary of the novelty search. Avoid claiming publication priority from a search or a software check.

Cite existing records in the prose of the abstract, sections, limitations or questions. For example, “The first test lacked a time control [A:T1]. After calibration, the difference disappeared [B:C2, B:S1].” Reserve square brackets around IDs for citations. Each ID needs the path prefix. A claim must have been submitted for review. Include a direct source citation and at least one definite claim with a decisive test reviewed in the same unit. The reader follows its evidence automatically. Use the actual IDs from the investigation. Do not invent missing references or add a new finding in the manuscript.

```sh
pt manuscript lab --check lab/private/draft.json
pt export lab dossier --paper lab/private/draft.json
pt verify dossier --trace B:C2
pt bundle dossier dossier.zip
```

Replace `B:C2` with the paper's central claim. Check each decisive test against its actual inputs, guide and omissions. For a comparison, trace the generation of both inputs. Add `--include-library` after checking the disclosure scope if the library belongs in the pack. With `--no-pdf`, the two offline readers and their data remain available.

## Preprint and proof references

Set `output` to `preprint` in the profile or add `--latex` to `export` to include `preprint/paper.tex` and `preprint/references.bib`. With PDF output, `--latex` requires pdflatex. The saved preference alone falls back to sources if it is missing. `--tex-only` adds the sources while skipping the TeX compiler. `--no-pdf` skips both PDF engines. Always inspect the files actually delivered. Never run TeX from a received pack.

The following illustrative section body uses JSON escaping.

```json
{"title":"Boundary case","body":"Lemma 1. For \\(n = 1\\), there is a single choice.\n\nProof. The set contains only its defining element [A:C1]."}
```

The top-level `formal` list is optional. Leave it empty unless you have checked what a declaration actually covers. Each entry needs a directly cited claim and a pinned `.lean` artifact from the same path. For example, a mapping for a restricted case could read

```json
{"claim":"A:C1","artifact":"A:F1","declaration":"Boundary.singleton","coverage":"partial","limits":"Only the singleton case. The induction step is outside this declaration."}
```

Coverage can be `partial` or `full`. This is an author statement. Pet Theory checks the references and file digest. It does not resolve the declaration or run Lean. Include the build evidence in the notebook and check the rendered scope. Add new formal work only in a separately authorized follow-up.

A stale draft needs a fresh review against the new evidence before adopting another digest. If scientific work is missing, reopen the investigation under its agreed limits. No new assignment is needed to revise prose alone. Export each revision to a fresh folder.

## Inspect the result

Only the current candidate decision can promote a provisional claim in the paper. Reopening its path removes that qualification until a new challenge examines it. The review section lists each decision and the IDs the reviewer actually checked. Read the corresponding notebook for IDs outside the paper. Later tests submitted against a cited claim appear alongside the original evidence.

Check `paper.html` and `paper.pdf` separately from the path map and `report.pdf`. Follow central references and verify the actual contents. Check attribution, omissions, filenames and disclosure. Reproduce the main test from an extracted copy after inspecting the code. Give the recipient the whole programme. A fork keeps the previous edition under `private/parent-paper.json` and shows its questions in `weigh`. It starts without permissions or a new paper.
