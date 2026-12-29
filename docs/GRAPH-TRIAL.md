# What gets lost in a cheaper claim map?

Five passages per paper cut token use by more than half. They also lost 23 of 40 facts, including 11 of the 19 we marked crucial. The most useful shortcut was to plan whole pages locally, follow references to related pages, then check where a sentence ran onto the next page. This preserved both discrepancies in the traffic papers and all 19 crucial checks in the development set. The resulting maps still left out connections.

Our recommendation is to **spend tokens where a decision depends on them**. Use short passages to find a claim. Use a focused map when several investigations need the same claim or a disagreement matters. Inspect the complete method and relevant evidence before ruling out a rival or making a novelty claim. A sparse map is a reason to check for missing links. Adding weak links makes it worse.

## First comparison

Each run asked a fresh reader for a graph of 6–12 claims across a pair of PDFs, with scopes, page anchors and typed relationships. The four development pairs concerned rainfall, traffic waves, queues and Bell inequalities. Here are the first runs of each method on those four pairs. All six methods returned 48 claims each. Totals include host instructions, cached input and generated output.

| Input and instructions | Source characters | Host tokens | Facts / 40 | Crucial / 19 | Supported / proposed links | Valid imports / 4 |
|---|---:|---:|---:|---:|---:|---:|
| All pages | 336,608 | 164,620 | 40 | 19 | 56/58 | 3 |
| Five short passages per paper | 30,839 | 74,696 | 17 | 8 | 45/46 | 4 |
| Three keyword pages per paper | 105,195 | 94,817 | 25 | 13 | 51/52 | 3 |
| Context, 24k characters per paper | 152,976 | 108,675 | 36 | 18 | 51/55 | 3 |
| Widen on related pages, compact instructions | 224,345 | 123,780 | 37 | 19 | 37/37 | 4 |
| Same, follow page breaks | 248,833 | 132,251 | 39 | 19 | 41/41 | 4 |

The last method saved 19.7% of reported tokens. It missed part of the driver setup in the traffic study. It caught the disagreement about initial conditions between a method and a figure caption, and the difference between the speed setting named in prose and the one implied by the tables. Three rainfall claims had no links. The all-pages maps had no isolated claims.

We also ran all pages and a fixed 48k budget twice each on traffic and Bell with the original instructions. Both full reads scored 10/10 on each pair. The fixed budget scored 10/10 twice on traffic and 8/10 twice on Bell. Both shorter Bell maps missed the complete four-parameter inequality check and the setting distribution needed to interpret the information estimate. Simply doubling a page budget can leave the same holes.

## A pair held back during development

We froze the all-pages and page-break methods before applying them to two papers on voting paradoxes. Both scored **9/10**, passed all **5 crucial checks** and imported on the first attempt. Both missed part of the rule for exhausted ballots.

| Voting | Input | Output | Total | Supported links | Across papers | Connected groups |
|---|---:|---:|---:|---:|---:|---:|
| All pages | 58,373 | 3,392 | 61,765 | 14 | 6 | 2 |
| Follow page breaks | 38,520 | 3,197 | 41,717 | 8 | 3 | 5 |

The 32.5% saving hides a real tradeoff. The full reader caught conflicting conditional rates in one paper. The focused reader derived a useful finite counterexample that the reviewer checked over 120 ballot allocations. A shared fact score does not tell us whether the resulting graphs are equally useful.

## Holding the instructions constant

The first comparison changed both the pages and how the reader was asked to draw edges. We repeated all five pairs with identical instructions on both sides, asking the reader to trace premises and look for missing comparisons. Voting was now part of the development set. Each method returned 60 claims and one connected group per pair.

| Same instructions | Host tokens | Facts / 50 | Crucial / 24 | Supported / proposed links | Faulty | Uninformative | Proposed across papers | Valid imports / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All pages | 230,240 | 50 | 24 | 114/119 | 4 | 1 | 36 | 3 |
| Follow page breaks | 180,569 | 49 | 24 | 103/110 | 6 | 1 | 33 | 5 |

This saved **21.6%** of total host tokens. Savings varied from 1.3% on rainfall to 31.4% on voting. The focused voting run again missed the exhaustion rule. Two all-pages imports failed, one because a quotation could not be located exactly and one because a private excerpt appeared in a portable field. No attempt was repaired for scoring.

### A correct quotation at each end of a false inference

The focused reader proposed that a voting profile exhibiting one paradox must also exhibit a particular case of the other. It reversed an inequality after renaming candidates. The reviewer found a counterexample. An independent enumeration confirmed it.

Take five ballots ranking A above B above C, four ranking B above A above C, and three ranking C above B above A. B wins 7–5. Add three more of the last kind and A wins 9–6 despite being ranked last on every added ballot. Can the original electorate split into two parts that both elect A outright under the papers' strict-winner rules? Each part is specified by choosing how many of the three ballot types go into the first group. Of the 6 × 5 × 4 = 120 allocations, including empty endpoints, **zero** work.

Both source anchors passed and all five crucial voting checks were satisfied. The inferred relationship was still false. This is why the [mapping procedure](../skills/pet-theory/references/library.md) asks for a targeted test of an inference that might determine the next experiment. A consequential link can remain open even when both endpoint claims are well supported.

## Repeat the comparison

Use Python 3.11+ and Poppler's `pdftotext` from a checkout. Give the tool a new, private output directory. Rain uses the two included studies. For the other cases supply the ordered PDFs yourself.

```sh
python3 tools/graph_trial.py rain ../rain-inputs
python3 tools/graph_trial.py traffic ../traffic-inputs first.pdf second.pdf
```

The tool computes page plans, writes `plan.json` and builds private prompts. It makes no network or model calls. Keep the output local because it contains source text. Confirm your permissions before sending text to a model.

- `full` takes all normalized text in physical page order. `ranked` uses three pages by lexical relevance. `passages` uses five windows of up to 800 characters.
- `context` selects whole pages within 24,000 characters per work. It scores term hits, method and definition cues, and repeated table, figure or theorem numbers. `expanded` uses 48,000. These English cues and PDF extraction can fail on other layouts and languages.
- `guided` tries 24,000 first. For each paper where a related page is outside the selection it switches to the 48,000 plan before sending text. It asks for short anchors, defensible edges and compact JSON. `continuity` also adds each indicated next page once. Those pages can exceed the nominal allowance. The interactive [reading procedure](../skills/pet-theory/references/library.md) shows the extra cost separately and requires staying inside the agreed scope.
- `audit` and `auditfull` use exactly the pages in `continuity` and `full` respectively. They share the same instructions to trace each result to premises and compare mechanisms, evidence and limits.

### Source pairs

The first 12 hexadecimal digits of each local PDF's SHA-256 identify the files used. Mirrors can change. Physical page numbers include covers.

| Case | First work | Second work |
|---|---|---|
| rain | [Amount](../site/study/paper.pdf) `82839c0419dd` | [Duration](../site/challenge/paper.pdf) `e71048b08f39` |
| traffic | [Dufour et al.](https://arxiv.org/pdf/2503.23594v1) `a769a58e2f6d` | [Stern et al.](https://arxiv.org/pdf/1705.01693v1) `8ad06ae7dbc8` |
| queues | [Sandmann](https://www.uni-bamberg.de/fileadmin/ktr/Dateien/sandmann/fairness-mmb06.pdf) `e6ba8a9d0619` | [Neumann and Baumann](https://www.econstor.eu/bitstream/10419/246332/1/1025517083.pdf) `90dda0f4fd33` |
| bell | [Hall](https://arxiv.org/pdf/1007.5518v4) `2dd905258825` | [Friedman et al.](https://arxiv.org/pdf/1809.01307v2) `fb3c926ff6a7` |
| voting | [McCune and Wilson on reinforcement](https://arxiv.org/pdf/2502.05185v4) `5aee3d0ba68e` | [McCune and Wilson on participation](https://arxiv.org/pdf/2403.18857v3) `5f203d266f35` |

### Scoring and limits

[Per-run measurements](graph-runs.csv) cover 42 attempts on 28–29 December 2026. Each prompt ran in a separate ephemeral Codex CLI 0.180.0 session, high effort, with web, memory and delegation disabled. No reader used tools. Record the host's input and output totals for each attempt. Cached tokens are already part of input. The counts measure graph generation only. Acquisition, review, repairs, later reuse and the rest of the investigation are outside the totals. Billing depends on the host.

One separate AI reviewer defined ten binary checks per pair before seeing the corresponding answers. It received anonymous graph IDs and the original papers. Style and content can still reveal a method. Credit requires an explicit scoped claim or a justified comparison, with a relevant page and locator. A quotation by itself earns no credit. Crucial checks are a subset with no extra weight. The reviewer assessed support, direction and usefulness of links separately. More links do not establish greater recall because we lack an exhaustive reference graph.

The software separately attempted an unedited import of each entire batch, checked every accepted anchor and validated the portable library. A single bad excerpt can fail the import even where a human could locate the evidence. A valid import cannot establish that the interpretation is correct. Groups ignore arrow direction. An isolated claim has no edge at all.

The `items` column records passes in the order below. A star marks a crucial item. These are abbreviated checks for repeating the exercise.

| Pair | Checks 1–5 | Checks 6–10 |
|---|---|---|
| Rain | Site and period, amount with interval★, duration with interval★, interval interpretation★, shared observations | Distinct outcomes and independence★, resampling unit, numerical sensitivity, amount page, duration page |
| Traffic | Stability and noise★, initial-state dependence, jam threshold and trend, methods vs caption★, spacing and trained driver | Onset vs pooled variability★, first setting vs baseline, second setting vs baseline, prose vs tables★, simulation vs intervention★ |
| Queues | Metric components, overtaking ties★, remaining-service thresholds★, double counting, single-server result | Routing assumptions★, pooled expectation, separate-line bound★, simultaneous-arrival reversal★, perceived fairness |
| Bell | Independence★, distance, overall bound and saturation★, singlet model★, observer distances | Two-parameter and one-sided bounds★, four-parameter bound, tightness, setting distribution and bits, family optimum vs conjecture★ |
| Voting | Partition criterion★, identical ballot addition★, majority and elimination, necessary winner mismatch★, incomplete ballots and exhaustion | Common probability model, partition rate with denominator, observed vs completed ballots★, conditional rate, compatible counterfactuals★ |

This is a small adaptive experiment. Only one pair was held out for the first comparison. The papers are text-readable, the questions specific and the graph size bounded. Most cells are single attempts on one host. The results cannot establish equal performance on a new field, a long corpus, scanned figures, or the downstream task of finding an original question.

The [next experiment](WORKFLOW-TRIAL.md) followed three teams from a broad question through two further investigations on 14 different papers. It includes the cost of using the map.
