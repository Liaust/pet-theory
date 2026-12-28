# Deeper investigations

## Optional claim map

For claims in papers across a programme use [the shared library](library.md). The following instructions connect claims inside a single study. Keep study claims separate from interpretations of prior literature.

Ask for a source count and cost boundary. Start with one paper if costs are uncertain. Quote a short locator and paraphrase one precise claim per record. Keep the distinction between an author's position and a result you verified. Identify population, definitions and assumptions before connecting claims. Include evidence IDs and specific limits. Select relationships such as supports, qualifies, contradicts, extends or needs-review. Never infer agreement from keyword overlap.

Add claims first, then use `pt add run links links.json` for directed relationships.

```json
[{"from":"C2","relation":"qualifies","to":"C1","note":"State which assumption changed and where to check it."}]
```

Follow a claim using `pt show run C1`. Record the reviewed sample and remaining gaps. Stop at the agreed bound. If a link is only a candidate, label it accordingly.

## Paths and workers

One orchestrator owns the integrated record and user-facing decisions. Split only if separate questions warrant the overhead. With permission and host support, assign one lead per independent path with a private folder, pinned inputs, resource limit, stopping condition and expected check. Leads may use focused helpers for independent calculations or literature challenges. Without delegation, work sequentially through the same checks.

Only the coordinator writes the primary record. Each path returns its focused evidence, code, coverage, failed attempts, unresolved objections and next action. Review the return against the pinned inputs, allocate distinct IDs and rerun consequential tests before integration. Keep a worker's unfinished result open. Prefer a new path or a fork when assumptions change substantially. Use records for recovery, never a private conversation transcript.
