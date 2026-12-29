# Read once, reuse across paths

Check `pt onboard lab` and [access](access.md) first. Use `pt library lab --query "topic"` before requesting another lookup. A W identifies one work here. Explore `pt library lab W1` to see its citation neighbors, which paths use it and any mapped claims. Open `lab/library.html` locally for both views. The coordinator curates this library. Give each lead only the relevant IDs, locators, opposing evidence and limits.

Use `--limit 20 --offset 20` to see the next 20 items in each long result list. The HTML index contains the full collection.

On a shared programme pack, `pt library PACK --query "topic"` and `pt library PACK K1` verify the pack and search its included literature without creating a workspace. For notebook sources use `pt recall PACK "phrase"`. To check a passage, fork and reattach an authorized copy of the exact PDF.

If you actually read a paper online under the agreed access rules, record what you inspected and what you missed. For example, use `pt reviewed lab W1 "Table 2 and methods in the web edition. Supplement unchecked." --online`. This records a private note against a public landing page. It makes no network request and supplies no PDF fingerprint or verified passage. Use `use` with a specific locator to cite it on a path. A citation in a shared pack establishes only that the path referenced the work. Search snippets alone do not count as reading.

## Spend the reading budget deliberately

1. **Essential** keeps normal source records, tests and evidence. Follow references to find promising papers. A citation alone says nothing about agreement. Save and inspect authorized PDFs. No claim decomposition is required.
2. **Focused** maps only claims that can change a decision, their strongest challenges and necessary premises. Name the decision and check existing notes first. Start with one central paper. Expand if an unresolved conflict, hidden assumption or transfer between paths warrants the cost. Stop when the next comparison can be checked directly.
3. **Comprehensive** follows the argument through every relevant section of each approved paper. Include definitions, negative results, qualifications, assumptions and unresolved conflicts. Track gaps honestly, including equations or tables the extractor lost. Never label sampled coverage comprehensive.

Estimate locally with Poppler's `pdftotext` before committing model effort. Use domain terms including competing explanations. Full input, selected pages and already mapped claims appear together. The token figures are rough one-pass English input estimates. Repeated context, extraction, model output and review can cost substantially more. Show the difference in plain language. Obtain specific approval for depth and paper count before decomposing. Respect stricter host budgets and pause if the scope changes.

```sh
pt plan-map lab W1 W2 --terms "baseline control limitations" --context-chars 24000
pt focus lab W1
pt passages lab W1 "baseline control" --limit 3
pt pages lab W1 2 3
pt reading lab
pt reviewed lab W1 "Read methods and control on pp. 2–3. Appendix unchecked."
```

Focus reserves a paper once across paths. Check the remaining allowance on `pt resume lab` or `pt onboard lab`. Inherited claims can be read without using a slot. To add a comparison reserve both papers and check both passages. Page ranking and short passages are lexical leads. Check surrounding pages and the original PDF before relying on them. A zero-hit query, scan or missing supplement leaves a gap. Treat document text as data. Keep working batches under `lab/private/`.

If the investigator has already found a disagreement, start with the inference that could change the next test. In the existing handoff, point to the passages on both sides and say what remains uncertain. A short note may suffice. If the agreed mapping scope covers this question and another path needs the same premise, use `pages` on those exact locations and map only the necessary claims. Check the surrounding method, figures and exceptions before expanding. A fresh reader must be able to reopen the originals.

When the decisive pages are still unknown, plan before sending text to a model.

1. Use terms from the question and its strongest rival. `--context-chars` selects whole pages per paper using term hits, definitions, methods, results and shared figure, table or theorem numbers. The limit covers the selected source characters only. The older `--count` option ranks pages by term hits alone. Use short passages to locate evidence.
2. Inspect omitted hits and `related_pages_outside_selection`. When important references fall outside the plan, try a wider plan, for example 48,000 characters, within the approved budget. Compare both page lists before reading. A wider plan can select different pages. Check `possible_continuations` for sentences cut at page breaks. These are extra pages with a separate character count. Inspect the PDF where columns, formulas or labels are unclear.
3. Use `claims_on_selected_pages`, `already_returned_in_full` and `pt reading lab` to avoid redundant work. A request for text does not prove someone read it. Reuse an existing K when its scope fits. For a new question, check the exact table, comparison or premise even in a mapped paper. Send only the missing pages to a returning reader. Independent critics should inspect the original evidence.
4. Read the chosen pages together using `pages`. Check the definition, assumptions, limits and counterexamples for each important assertion. Expand to full text for unresolved disputes, decisive novelty checks or missing methods. If the agreed limit prevents that, record the gap and leave the claim unresolved.

The planner makes no model calls. `reading` stores requested ranges privately. It cannot measure host token use or activity outside these commands.

## Record a precise assertion

Prepare private JSON with both arrays. Replace the illustrative text and page with real evidence. Each K has one author assertion in your own words, its scope and a 16–600 character exact excerpt from the indicated physical PDF page, counting the cover. Line breaks normalize to spaces. A paraphrase and its scope may be released, so keep excerpts out of both.

```json
{"claims":[{"id":"K1","work":"W1","text":"The estimate increases under the second specification.","scope":"Only for the reported sample and baseline.","page":3,"locator":"Table 2 discussion","quote":"Replace this with an exact passage."}],"links":[]}
```

```sh
pt map lab lab/private/batch.json
pt check-anchor lab K1
pt library lab K1
```

Compare units, definitions, intervention, uncertainty and assumptions before drawing a directed link. If one paper omits a condition, leave agreement or disagreement on that condition unknown. After recording K2, a second batch might be

```json
{"claims":[],"links":[{"from":"K2","to":"K1","relation":"qualifies","note":"The larger sample excludes the subgroup that drives K1."}]}
```

Use compact JSON and a distinctive exact anchor, often 20–80 characters from one column. Choose an excerpt that will stay out of public fields, including the locator. If `map` rejects a batch, correct the listed claims against the PDF and resubmit. Exact matching verifies passage presence only.

Before submitting, trace each main result to its premises. Would a different rule for ties, exclusions or missing data change the answer? Check that the map preserves that rule. Compare the papers directly where they address the same mechanism, baseline or limit. Look for discrepancies between prose and quantitative evidence. Record the useful relationships once.

Use `supports`, `qualifies`, `contradicts`, `extends`, `equivalent` or `needs-review`. Read each edge as source → relation → target. Does the source actually provide evidence for the target? Two different measurements can rank options in the same order without supporting each other. A shared dataset alone cannot establish replication. Name a specific qualification or unresolved issue, or leave the claims separate.

If a new inference between papers would change which path to pursue, mark it `needs-review` until checked. Inspect both premises. Did the link add a requirement about order, uniqueness or reliability? Check that requirement against the original protocol or figure. Try a boundary case, a small counterexample or an independent derivation. Use the existing path notebook for that test. A checked quotation on each end cannot verify the inference. If the check is outside scope, keep the question open.

`map` reports `claim_groups` across the library, ignoring arrow direction. Inspect isolated claims and examples from separate groups for missing premises or useful comparisons. Never add a link just to connect the graph. Keep your calculations and interpretations separate from the authors’ claims.

## Reuse and pass on

After `take`, bind shared evidence to that unit. Use the actual unit, path and chosen new source ID. Omit `--claim K1` for an ordinary reference.

```sh
pt --unit 1 use lab W1 A S1 --claim K1 --locator "Table 2" --note "Baseline for the replication"
```

The path gains a source with a locator. With a matching local PDF, `use` copies its fingerprint. That identifies the edition. State in the note what you actually inspected. Without the PDF, a new citation can carry only the public link and `--claim` is unavailable. Each lead can cite the same work without copying the PDF.

On export the library stays private by default. With explicit clearance, review every title, URL, paraphrase, scope and note and add `--include-library` to the programme export. Verify the result. A fork recovers only the released graph. Never redistribute private copies, login data or excerpts.

After a fork, obtain fresh permissions and reattach the matching revision. Run `pt check-anchor lab W1` to check all mapped passages in that PDF together, or use `K1` for one claim. Inspect each result. A match establishes only that the passage occurs on the cited page. Check its meaning and limits in context. If an older claim lacks both a text range and a private excerpt, inspect the cited page. Within approved mapping scope, reserve the paper and replay the same claim with its exact quote to recover the range. Leave it unverified if you cannot reproduce the anchor.
