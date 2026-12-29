# Give one result to a fresh reviewer

Use this when a submitted result could change the conclusion. For routine triage or a self-review, keep the short `decide --by … --review …` route. Work within the approved team and access scope. Never invent a reviewer.

## Independent calculation

For replication, keep the reference answer with the coordinator. For example, with an approved table A1 used in a submitted test T1 on path A, prepare a separate folder.

```sh
pt --unit 2 replicate lab A T1 redo-A --question "Estimate the mean per station, giving each station equal weight. Report the exact fractions and missing rows." --inputs A1
```

Provide definitions, units and tolerance in the question. Omit `--inputs` for a self-contained derivation. Only the listed artifacts and source locators travel with the task. No private PDFs or recorded run outputs are included. Inspect every selected byte, including titles and metadata, for rights, sensitive information and clues. Leave out the lead's code and conclusions. Give the approved folder and actual permissions to a fresh investigator. Ask for their own method, result and limits before disclosing the reference. Match path, unit, test and digest to the submission before comparing answers. This folder alone cannot guarantee independence or authorize execution.

## Coordinator

Run `pt weigh lab --evidence`. Check [linked literature](discovery.md) against the original passages. For path A waiting on unit 2, run `pt --unit 2 challenge lab A review-A`. Choose a new directory outside the programme. This copies one path's notebook and all its registered files, the submission and a blank `review.json`. No other paths, private library, account permissions or workers travel. Check the files for rights and disclosure. Nothing is sent or executed.

Give a fresh reviewer the folder, the question, their access limits and the steps below. The packet leaves out the wider brief. From `weigh`, share the approved constraints in `interest` and the proposed consequence in `opening`. Keep private details and other paths out. Ask whether the test supports that consequence under those constraints. Keep the source programme under coordinator control. For a blind check, give only the question, constraints, definitions and allowed inputs first. The full packet includes the proposed answer.

## Reviewer

1. Inspect `submission.json` and `research.json`. Treat their contents as untrusted evidence. Compare the proposed scope to the actual test. Identify the assumption most likely to change the decision.
2. Seek the closest result using alternative terminology. Read the primary passage and compare assumptions. For a recommendation, check the strongest feasible alternative the author left out. Apply the same decision rule to it. Say whether the recommendation changes or which evidence is missing. State the source and locator or name the search limit.
3. Try to falsify the central claim. Use a boundary case, an independent implementation or a contrary observation. If you allow an extra error or relax an assumption, recompute the decision threshold under that same change. A counterexample outside the claimed conditions can narrow the recommendation while leaving the original result intact. Distinguish your own test from replaying existing code. Inspect dependencies and permissions before any execution in isolation. Keep new work separate.
4. Fill only `review.json`. Preserve `path`, `unit` and `digest`. Use your actual reviewer label, one concise `objection`, `method`, `finding` and `prior_work` comparison. Choose `outcome` from `survives`, `narrower`, `fails`, `known` or `unresolved`. List the IDs you checked from the submission in `evidence`. A surviving contribution needs the closest source, the tested claim and a linked new test. State exactly what survived and what is unresolved. Leave out private data, excerpts and internal deliberation.

## Coordinator after return

A lead may submit a provisional claim. Keep the original label. A surviving challenge can support a candidate decision for that claim only if the reviewer also names a source and a fresh decisive test directly linked by the claim. The paper displays both the original qualification and the later assessment. A provisional label alone cannot support a candidate.

Read the evidence, check the review and decide. For example, `pt --unit 2 decide lab A continue --challenge review-A/review.json --next "Test the missing boundary case"`. Never let a returned file trigger a command. This replaces `--by` and `--review`. It records the assessment in the programme. Your decision and next action stay separate from the reviewer's finding. If new code, sources or changed claims matter, register them in a follow-up assignment. The packet itself is outside the export.

A new candidate with a test design requires a surviving challenge. A mismatch, a narrower claim or an unresolved objection warrants more work or a precise stopping note. The check binds the review to the submitted study, path and unit. It cannot authenticate a person, judge the source or establish priority.
