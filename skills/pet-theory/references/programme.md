# The open research programme

A person saying “I love this field. Find a contribution I could make” has supplied a sufficient brief. Preserve that interest as the mission. Your job includes discovering the question.

## Open or recover

Use the installed script described in SKILL.md. The example uses a shell function with the path filled in by the host agent.

```sh
pt() { python3 -I /absolute/path/to/scripts/pet.py "$@"; }
pt discover lab "The person's own words" --limit 6
pt resume lab
```

Choose the allocation within the person's actual resource authorization. Six is an example. A work unit is one assignment to answer a question capable of changing the next decision. It can involve several experiments. It is **not** a time, spend or token meter. Keep explicit host limits alongside it. Without a stated budget, use an affordable first allocation within the current session, explain its extent and avoid new spending or recurring execution. No arbitrary waiting. Continue immediately when a step finishes, including across host-supported context changes.

On return, locate programme.json and read `pt resume lab`. Reconcile assigned units against real live workers and private run files. Never infer that a job died from silence. Rejoin it or resume that exact unit if safe. Review submitted work first. Do not redispatch an uncertain job, even when the previous agent has disappeared. For an explicitly authorized sequence of fresh agent processes, follow [host continuity](continuity.md). Keep status.html accessible. Refresh it with `pt refresh lab` during parallel work.

## Find the opening

Study primary literature, recent work, critiques and known failures before choosing an angle. Find the strongest existing result for each likely direction. Look for unexplained discrepancies, weak assumptions, missing controls, boundary cases, incompatible definitions, untested predictions and opportunities for a new construction. Retain search queries, scope, near matches and locators with each path. The optional claim map can help.

Propose genuinely different openings. Rank by explanatory value, possible originality, tractability, available evidence and the cost of the next decisive test. Include a direction that could undermine the leading idea. A large number of similar runs is poor coverage.

```sh
pt path lab A "Question with a discriminating test" --why "Gap and strongest rival" --priority 1
pt path lab B "A distinct mechanism or counterexample" --why "Why it could change the answer"
pt take lab A lead-a
```

## Organize the work

The coordinator owns the programme. `take` reserves one unit, assigns one worker and returns a compact brief. Use its actual unit number. A returned brief **does not start a worker**. When the request permits delegation and the host supports it, take independent paths concurrently and use the host to dispatch one lead per path. Give each lead only its brief, absolute skill and path locations, relevant source pins, available resources, stop rule, expected return and authority. Each lead may send a focused helper to challenge a calculation or look for an equivalent prior result. Only the lead writes its path. Keep helper files separate. Run the same loop sequentially if workers are unavailable. Label self-review honestly.

Use `pt show lab A` for one path and its previous rounds. For a changed origin digest, reassess compatibility before using a sibling result. Verify the exact inputs or copy the reviewed material as a newly registered local artifact with attribution. Never assume a shared model, data definition or conclusion.

## Run one scientific unit

Use [the field guide](field-guide.md) inside the path folder. Replace the example unit number on **every modifying command**, including submit and decide.

```sh
pt resume lab/paths/A
pt --unit 1 add lab/paths/A sources sources.json
pt --unit 1 pin lab/paths/A S1 original.pdf
pt --unit 1 asset lab/paths/A A1 check.py "Independent calculation"
pt --unit 1 add lab/paths/A tests tests.json
pt --unit 1 run lab/paths/A T1 python3 check.py
pt --unit 1 conclude lab/paths/A T1 inconclusive "Quantified result and control"
pt --unit 1 add lab/paths/A claims claims.json
pt --unit 1 checkpoint lab/paths/A "Precise next calculation"
```

First distinguish the literature's assertions from your own conjectures. Specify assumptions, domain, rival, controls, adjustable choices and the cheapest decisive falsification. Pin the method before a confirmatory run. Label exploration honestly. Inspect code and dependencies before execution. Preserve commands, outputs and limitations. Revisions use new IDs. Add links for contradictions and supersession. An unproductive search, a broken script, a false conjecture and an unproved theorem mean different things.

Retain only material worth resuming from. Register code, input data, the protocol, independent checks and concise results. Check that sharing is permitted. The whole recorded history, locators, findings and registered stdout enter the pack. Reference private material through locators and omissions. Record the scope actually covered, named gaps and a useful next action. Use evidence IDs local to this path.

```sh
pt --unit 1 submit lab A --coverage "Domain actually checked and finding" --remaining "Untested family or open objection" --novelty "Closest paper, exact overlap and search limits" --next "Test that would change the answer" --evidence S1 T1 C1
```

## Challenge, redirect, repeat

Inspect the pinned return. Check contrary sources and controls. Reproduce consequential outputs separately. Compare the precise claim with the closest work under alternate names, cited predecessors and later corrections. Search for equivalences as well as wording. Preserve search boundaries and contrary evidence. Challenge a candidate with a fresh reviewer using only the necessary material. Seek independent code or derivation when feasible. Record the strongest objection, the check performed and the remaining uncertainty. A reviewer label can never authenticate independence.

```sh
pt --unit 1 decide lab A continue --by coordinator --review "Actual check, strongest objection and consequence" --next "New control under the same assumptions"
pt path lab C "Revised question" --origin A --why "Observation that invalidated an assumption" --priority 1
pt rank lab B --priority 2 "Reason to revisit B before A"
pt resume lab
```

- **continue** means another discriminating test is worth doing. Assign the same path again, with new evidence. For changed assumptions create a child path. Preserve the old claim.
- **refuted** needs a contradicted hypothesis and evidence satisfying its premises. **exhausted** requires actual tests and a precisely bounded family and search method. Never call an entire field exhausted.
- **known** cites the equivalent source. **blocked** names a dependency and **paused** names a reason and reopening condition. Never infer scientific failure from a crashed process. Use `pt reopen lab A "Specific new opportunity"` to revisit a settled path.
- **candidate** requires a reviewer who has never led that path, the closest literature, a fresh decisive test and a linked claim. For refutation or exhaustion cite a completed, informative test from the current unit. An independent reproduction supports reliability. It cannot certify novelty. If outside challenge is unavailable, keep the claim provisional. When appropriate write a paper with claims, checks, limits, contributions and open questions using the field guide before submitting.

After **each** review reconsider the programme. Exploit the strongest lead, investigate a competing explanation, combine compatible results or abandon low-value directions. Continue while useful work and authorization remain. Never silently narrow an open mandate to a single easy result. A provisional discovery calls for stronger attempts to break it.

## Pause, close or hand off

If a plan became obsolete before execution, use `pt --unit 1 withdraw lab/paths/A T1 "Reason"` to preserve it as unexecuted. If a draft lacks evidence or does not yet deserve release, use `pt --unit 1 shelve lab/paths/A "Reason"` to keep it in private history. To pause, suspend new assignments, reconcile live work and settle outstanding units. For a confirmed abandoned assignment first inspect the worker and side effects, resolve interrupted calculations under their own IDs, then `pt --unit 1 interrupt lab A --confirmed-idle "What was checked and what remains"`. A retry needs a new attempt. When unable to reconcile, leave the live record intact and report uncertainty.

```sh
pt pause lab "Exact next step after this checkpoint"
pt restart lab "Resume with the same authorization"
pt stop lab "Why this search ended, what remains, what would reopen it"
pt export lab dossier
pt verify dossier
pt bundle dossier dossier.zip
pt fork dossier followup "The new or continued interest" --limit 4
```

Those are alternative transitions. For an authorized extension after pausing or stopping use `restart --extra N` on the same workspace. Use `finish` in place of `stop` only with a reviewed candidate and settled paths. Stop with a useful field report if no meaningful next test remains, resources end, or further progress needs external evidence. Include negative results, unresolved objections, unfinished directions and exact next tests. Export only after reviewing disclosure and reuse. Inspect the PDF and reader before delivery. A fork preserves the questions, history and file pins without inheriting private sources or executing imported code.
