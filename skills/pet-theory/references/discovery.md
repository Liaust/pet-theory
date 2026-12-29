# Which question is worth the next test?

Check `pt weigh lab --turn` for the chosen objective and habits. For [Forced Novelty](novelty.md), record a rival, a discriminating test and a stopping condition before every assignment. A known result should redirect the search while meaningful alternatives and approved resources remain. An ordinary challenge alone cannot promote a discovery.

The mission is the person's interest. The working question can change. Follow the strongest opportunity within that mission and the approved scope. One work unit should change a decision or leave a precise account of why it could not. The coordinator owns this loop. Use `pt resume lab` for operational recovery and `pt weigh lab` for scientific context.

## Find the disagreement

Treat the original interest as the brief throughout the investigation. A person can specify the exact theory, population or technique and still ask you to discover the problem. Keep those conditions fixed. If a toy case makes a test affordable, identify what would carry the answer back to the requested setting. Test that connection before claiming a contribution there. An absent connection is a gap to pursue or report.

For a contribution search, start from an obstacle in the actual field. Check the [shared library](library.md) and [authorized routes](access.md). Inspect the nearest result and the strongest contrary case you can reach, including later corrections and version differences. Keep permitted primary PDFs that other paths will need. With mapping enabled, spend it where resolving a particular premise could redirect work. If access fails, carry the gap forward. Use the existing path opening (`--why`) to say what the test could change for a researcher and point to the source. No separate planning document is needed.

Start with competing explanations, including a way the apparent phenomenon might be an artefact. Use the closest primary result, citations in both directions, alternate terminology and attempts to refute it. When access is local only, work from supplied material or original calculations and state the literature gap.

For a broad interest, look for genuinely different openings. A difference of definitions, an overlooked assumption, the limit of a method or a missing control can be more useful than an impressive result in an easy case. Try to make the competing answers agree by matching units, populations, boundary conditions and assumptions. Drop a supposed conflict that disappears. Search for the proposed answer itself, including equivalent formulations. An empty search establishes very little.

`weigh` brings the latest results, objections and relevant claim comparisons into view without reading full papers. It lists recorded links, including possible conflicts and qualifications. Verify these against the originals. The same source can underlie several apparently independent findings. Inspect a claim with `pt library lab K1` and its cited page with `pt check-anchor lab K1`. The literature is optional. Every path still needs evidence.

## Decide what to spend

Before committing to the most promising idea, try to make it unnecessary. Suppose the result were already known. Which obstacle would still prevent someone from using it? If the obstacle is an unsupported premise, inaccessible measurement or unrealistic approximation, try to resolve that first.

Group proposals that depend on the same assumption. A single control might rule out the whole group. If an adjacent field solved a similar problem, translate its variables and check the first assumption that might fail here. When a result is negative, look for a usable boundary, a smaller sufficient measurement or a reproducible failure case. Keep the original question visible when the new one is narrower.

Use the existing design and review fields. In `--test`, state what each rival predicts on the same observation. In `--stop-if`, name a result that changes the plan. During review, test whether the original problem would be solved even if the arithmetic is perfect. State the smallest useful result and any missing link in the existing decision.

For each serious alternative, ask what observation would change the next action. Compare how much it could teach us, whether the answer is known, whether the available evidence can separate the accounts and what the smallest credible check will cost. Give an inexpensive challenge priority over a much larger run that predicts the same thing under both explanations. Keep a promising expensive direction available if a smaller check can make it tractable. No numerical novelty score.

Make the choice concrete. Suppose nearby weather stations disagree each afternoon. Shade predicts a drop when the shadow reaches the sensor. A clock error also shifts the recorded time of sunrise. If both would fit a week of afternoon readings, check sunrise against an independent clock first. A matching offset makes recalibration the next move. If the clocks agree, test shade with an exposed control.

Record alternatives once using `path`. For the recommended first experiment, include the opening in `--why` with a short source reference when available, the rival, test and stopping condition. If autonomy is `ask`, stop after `weigh` and ask for approval. A fresh session can recover the proposal from `choices` in `pt weigh lab --turn --brief` without spending a unit. Confirm which test was approved before taking it.

```sh
pt path lab A "Does station shade explain the afternoon difference?" --why "Nearby stations agree at night. Daytime exposure differs." --rival "The stations measure genuinely different air temperatures." --test "Compare simultaneous readings before and after the shadow crosses only one sensor." --stop-if "The same jump appears at an unshaded control."
pt path lab B "Could a change in recording time create the jump?" --why "A fixed clock offset would also shift sunrise transitions."
pt weigh lab
pt take lab A lead-a
```

The agent receives the first design with the assignment. For a path without a proposal or a later round, set `--rival`, `--test` and `--stop-if` on `take`. A new round can use a stronger design. Previous tests stay in their own rounds. Keep the decisive observation explicit. Use a rival construction or a boundary case in theoretical work. A framing task can end when the required definitions or evidence become clear. Avoid repeated justifications or speculative paths created to fill a quota.

When a review on A motivates a test on an existing B, use `pt take lab B lead-b --learn-from A`. The brief carries the finding, objection, remaining gap and evidence IDs under A's own digest. Recheck that record before relying on it. Use this selectively. Leave an independent or blinded check free of prior conclusions.

## Recover earlier objections

When revisiting an idea, use `pt recall lab "clock offset"` to find earlier objections, tests, claims, evidence and path decisions beyond the latest page. Search a synonym or a distinctive control as well. This is a local phrase search, including earlier rounds on the same path. Use `--path A` for one path and `--offset N` to page. It works on an unpacked pack too. Check the full record with `pt show lab A:T1` or the cited unit in `pt show lab A`. Check the current decision before reusing a historical finding. Search the library separately for the original literature.

On review, `weigh --turn --brief --evidence` includes `literature_checks` when a submitted source or dependency matches a library PDF fingerprint. `same_revision` connects path source IDs to work IDs. Up to three links touching those papers appear, objections first, with notes shortened after 240 characters. They may concern a different passage. Inspect the work and claim IDs in `pt library` for full coverage and verify the anchors. A pin identifies a revision. It says nothing about local availability or how much anyone read.

`weigh` shows `prior_checks` on choices and returns when the ledger connects them to earlier work. It gives the newest reviewed unit for each type of connection, even outside the current page. Look for an origin with the pinned study digest, a review used via `--learn-from`, a changed link or a separate challenge in this path. A challenge separates the objection from the reviewer's response. A novelty review also points to the nearest source, the claimed difference and search limits. Check whether the older result already implies the new one under the same assumptions.

A `recheck` flag means a newer unit or changed evidence needs inspection. With `ambiguous_origin`, multiple parent reviews share the same notebook revision. Check their sequence before attributing an objection to the branch. Use `pt show lab A` for the rounds and `pt show lab A:S1` for a source on A. Earlier objections may already be resolved.

Read each status in `new_tests` against its own hypothesis and reported result. A contradicted prediction can expose the limit of one proposed extension while leaving an earlier result intact. Inspect the method, inputs and output before deciding.

`same_test_wording` matches a proposed test or next action to a prior design, ignoring case and whitespace. Check what actually ran. A repeat can resolve a failure or test independence. Otherwise change the control, input or assumption that prevented a decision. A paraphrase can escape this check.

## Run and challenge

1. Reconcile waiting reviews, uncertain hosts and active workers first. Use `--limit` and `--offset` to page through long comparisons. Priority is the coordinator's current ordering. The command neither judges scientific value nor starts workers.
2. Choose a control or counterexample that can defeat the interpretation. For a confirmatory test, fix assumptions, input versions, method, tolerances, adjustable choices and stopping rule before observing the outcome. Use the path's planned test record and pinned files. The assignment alone is no proof of preregistration. Label exploratory results honestly.
3. Return only inspected evidence, coverage, the closest prior result, limits and a next test. Run `pt weigh lab` on the submission. Check what is fresh, including failed and inconclusive tests. Read the actual artifacts. Challenge the step that would most weaken the result if wrong. Distinguish replay, independent implementation, independent observations and independent review.
4. In `decide --review` state how the observation bears on the rival and stopping rule. If the test couldn't discriminate, change it or pause. Failure to find a witness in a bounded family says nothing about untested families. A failed implementation cannot refute a hypothesis.
5. Compare directions again. A useful negative can motivate a new path with `--origin`. A corrected assumption may invalidate a child path. Recheck the relevant evidence before building on it. If other tests converge, ask whether they all share the same hidden assumption. Re-rank with `rank` only when something changes.
6. Continue while a decisive step is feasible and authorized. If a direction is known, identify the exact overlap and search for the smallest remaining distinction. When no useful step remains, hand over the search boundary, negative evidence and conditions for reopening. A final inconclusive report is a valid result.

Keep the records short enough to work from. The tracker, pack and next session reuse them directly.
