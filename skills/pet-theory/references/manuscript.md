# Write from settled evidence

Write a programme paper only when there is a specific result worth communicating. It can be a counterexample or a precise limit on what the evidence can establish. Deliver a report alone if the evidence is insufficient. The agent writes and checks the paper. Do not ask the researcher to prepare JSON.

## Before writing

1. Read the actual sources, controls, failed approaches and reviews. Check for an equivalent prior result, including under different terminology. For a proposed contribution, [seek a separate challenge](challenge.md). Narrow or drop any claim the evidence cannot defend.
2. Resolve outstanding work and use `finish`, `stop` or `pause` with the appropriate closing note. Keep the claims and tests in their own path notebooks. The report retains the directions the paper omits.
3. Run `pt manuscript lab`. Read the scope and limitations. Copy only its `template` object into `lab/private/draft.json`. Leave the version and programme digest intact. Read `pt show lab A` and the cited notebooks as needed.

## Draft and check

Write the document in `paper`. Give a clear title, an accurate byline with agent work disclosed, a precise abstract, titled sections with paragraph text in `body`, limitations and questions that a new investigator can actually test. Describe the data or assumptions, methods, results and strongest contrary evidence. Distinguish exploration, a confirmatory test and a proof. State what is already known, what you established and the boundary of the novelty search. Avoid claiming publication priority from a search or a software check.

Cite existing records in the prose of the abstract, sections, limitations or questions. For example, “The first test lacked a time control [A:T1]. After calibration, the difference disappeared [B:C2, B:S1].” Reserve square brackets around IDs for citations. Each ID needs the path prefix. A claim must have been submitted for review. Include a direct source citation and at least one definite claim with a decisive test reviewed in the same unit. The reader follows its evidence automatically. Use the actual IDs from the investigation. Do not invent missing references or add a new finding in the manuscript.

```sh
pt manuscript lab --check lab/private/draft.json
pt export lab dossier --paper lab/private/draft.json
pt verify dossier
pt bundle dossier dossier.zip
```

Add `--include-library` after checking the disclosure scope if the library belongs in the pack. With `--no-pdf`, the two offline readers and their data remain available.

A stale draft needs a fresh review against the new evidence before adopting another digest. If scientific work is missing, reopen the investigation under its agreed limits. No new assignment is needed to revise prose alone. Export each revision to a fresh folder.

## Inspect the result

Only the current candidate decision can promote a provisional claim in the paper. Reopening its path removes that qualification until a new challenge examines it. The review section lists each decision and the IDs the reviewer actually checked. Read the corresponding notebook for IDs outside the paper. Later tests submitted against a cited claim appear alongside the original evidence.

Check `paper.html` and `paper.pdf` separately from the path map and `report.pdf`. Follow central references and verify the actual contents. Check attribution, omissions, filenames and disclosure. Reproduce the main test from an extracted copy after inspecting the code. Give the recipient the whole programme. A fork keeps the previous edition under `private/parent-paper.json` and shows its questions in `weigh`. It starts without permissions or a new paper.
