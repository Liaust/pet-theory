# Does a claim map pay for itself?

**Start with ordinary evidence.** We gave three AI teams the same 14 forecasting papers, a broad research question and two follow-ups. Every follow-up went to a fresh investigator. The team using citations, papers and its own earlier work spent the fewest tokens across the three rounds. Neither map recovered its preparation cost through the two handoffs.

## Token use through the last handoff

| Workflow | Discovery | Table audit | Challenge | Total | vs ordinary | Checks |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 947,127 | 629,936 | 980,115 | 2,557,178 | — | 30/30 |
| Focused | 1,344,242 | 747,971 | 1,014,819 | 3,107,032 | +21.5% | 30/30 |
| Upfront | 1,646,994 | 750,119 | 1,013,054 | 3,410,167 | +33.4% | 30/30 |

Each question had ten checks. A separate reviewer assessed anonymous answers and replayed the calculations. Passing the checks does not prove equivalent scientific value. A single run per workflow cannot establish which one will usually produce better work.

| Workflow | Map preparation | Investigation | Uncached input | Cached input | Output | Total excluding cached input |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 0 | 2,557,178 | 152,455 | 2,382,167 | 22,556 | 175,011 |
| Focused | 433,402 | 2,673,630 | 445,236 | 2,594,416 | 67,380 | 512,616 |
| Upfront | 540,844 | 2,869,323 | 580,404 | 2,747,317 | 82,446 | 662,850 |

The first two numeric columns split total usage by activity. The next three split the same total by token type. Counting cached input at zero leaves the same winner. The host repeats a large amount of context between tool calls. These counts measure usage. The bill depends on the provider.

- **Preparation.** Focused mapping used 19.9% fewer tokens than mapping everything upfront. Its first pass covered 54 pages. With two expansions it reached 128 pages across 11 papers, with 109 claims and 161 links. The upfront team mapped 267 pages across 14 papers, with 140 claims and 195 links.
- **Reuse.** Looking only at the two follow-ups, ordinary used 1,610,051 tokens, focused 1,762,790 and upfront 1,763,173. The upfront graph was already paid for. The two focused investigators together used 8.8% fewer tokens than their ordinary counterparts. That saved 141,390 tokens. Preparing their extra claims and links cost 294,129.
- **Coverage.** A mapped paper can still be missing the decisive page. The focused page plan skipped [W3 page 23](https://arxiv.org/pdf/2310.06625v4#page=23) on the first pass. The second investigator needed that table and recovered it directly. The upfront map had a claim on that page about a different comparison. Both investigators needed the original.

## What changed the next experiment?

**Three opening reports produced two main ideas.** Ordinary and focused both asked whether a forecasting advantage on traffic data could disappear after removing rare spikes. Both derived a conditional bound from reported errors. Focused tested additional nonlinear rivals. Upfront asked how far into the forecast a gain lasts. A separate critic constructed an example matching the reported averages with all the gain concentrated early. The later benefit needs an extra assumption. No team established that buying more compute was worthwhile.

The critic proposed testing the competing models on two datasets where the ranking reverses at the same horizon. That would distinguish beating a linear baseline from beating the best practical alternative. No model was retrained. The teams shared a host configuration, so repeated ideas provide little independent evidence for a discovery. Originality outside these papers remains open.

**A perfect score missed a consequential competitor.** The ordinary team's final comparison took 12 cases in [W8 Table 8](https://arxiv.org/pdf/2409.18479v2#page=20), covering Electricity, Traffic and Weather at four horizons with 336 inputs. Count a success if PatchTST reduces mean squared error by more than 5% against a given alternative. Using the printed numbers, it clears the threshold in 8 cases against DLinear, 3 against CycleNet/Linear and **zero against CycleNet/MLP**. The memo omitted that last comparison. The first two counts are accurate. If the lab can run the MLP cheaply, its shortlist changes. The table alone cannot establish deployment cost.

**All three caught the five reversals and two tie changes in the audit.** The reviewer also looked for disagreements that could change the advice.

- The upfront team left two recommendations unqualified even though its own seed sensitivity test reversed them. In its final report it inferred matching input lengths from a model label where [W9 pages 7–8](https://arxiv.org/pdf/2304.08424v5#page=7) left that uncertain.
- Both mapped teams favored DLinear in a secondary comparison on ETTh1 at horizon 192. That holds in the two papers they were asked to audit. In [W8 Table 8](https://arxiv.org/pdf/2409.18479v2#page=20), PatchTST wins on both losses at that horizon.
- The focused team tested how its final conclusion depended on the definition of a test window. The reviewer found no material omission in that memo.

Across the nine memos the reviewer counted one conditional candidate per memo, with overlap between teams, and no demonstrably false lead driving a decision. A separate critic spotted a missing rival in the ordinary team’s first experiment. These reviews caught different things. The checks could not distinguish the workflows.

### Do the links hold up?

A separate reviewer checked the original pages behind a random sample of 12 cross-paper links per first-round map. Links were shuffled and relabeled. The sample comes from 25 focused and 70 upfront cross-paper links. This was an exploratory check, with no reference set for missing links.

| First map | Supported as written | Useful open question | Weak | Faulty |
|---|---:|---:|---:|---:|
| Focused | 6 | 6 | 0 | 0 |
| Upfront | 1 | 6 | 4 | 1 |

A useful question flags something specific to investigate. It cannot support a conclusion on its own. The faulty comparison assumed two hardware setups differed because only one paper named its device. We found no evidence that the mistake changed a recommendation. We cannot infer a general failure rate or credit a particular graph with causing a discovery.

### How we would spend the next tokens

Keep the papers and calculations available across handoffs. When several paths need the same disputed premise, map that premise and its strongest challenge within the agreed allowance. Before recommending a direction, apply the same decision rule to the strongest feasible alternative the report left out. Treat missing protocol details as unknown.

The [earlier reading study](GRAPH-TRIAL.md) asks how to make individual maps cheaper. This one asks if they repay their cost during research. The answers can differ.

The [next experiment](ADAPTIVE-TRIAL.md) waited until the investigator found a disputed assumption, then compared the existing handoff, a short note and a small graph through independent review.

## What each team could use

We installed the same project-local skill and Python runtime in three empty folders and attached the same 14 public PDFs. The files total 267 physical pages and just over a million normalized characters. Investigators could open the PDFs and text by page, use local Python and read their team’s earlier memos and scripts. Each received the current question without future briefs, web access or prior chat history. Fresh sessions do not erase a model's training data. The corpus was new to this experiment.

| Workflow | Preparation available before each investigation |
|---|---|
| Ordinary | The catalog and original sources. Earlier work can carry its own citations and calculations. |
| Focused | A fresh selector sees the current question, catalog and first-page extracts from unmapped works. It can select up to four additional works. The local planner tries 24,000 characters, expands to 48,000 where a linked page is missing, then follows possible sentence breaks. Prior claims persist. |
| Upfront | Each of seven mappers read two full papers. Together they covered all 267 pages before the first investigator started. All later investigators inherit the same graph. |

Each mapper saw one or two papers in a fresh session. Both mapping workflows used the same extraction instructions, requesting six to ten scoped claims per paper with physical page locators, short exact excerpts and directed relationships. A further pass proposed links between batches using the scoped claims. The software checked the anchors against text extracted from the PDFs. We removed a trailing JSON comma mechanically. Model calls to repair one focused and ten upfront anchors are included. Even the full read produces a bounded map. It cannot certify exhaustive coverage.

Every investigator received the same research instructions. All six with access to maps opened graph files. Depth of use varied. All six follow-up investigators opened earlier memos. Each had to check original evidence and deliver a short memo and a self-contained Python calculation with sourced inputs. A coordinator handled the library and preserved the files. The handoff within each team was an existing local folder. Replays and pack checks were separate from the measured research turns.

## Questions in order

1. **Discovery.** Find a falsifiable insight into when attention merits its cost compared with simple linear models in long-horizon multivariate forecasting. Reconcile a real disagreement across papers and run a quantitative challenge to the proposed explanation. Make a decision, give its strongest objection and name the next test.
2. **Audit.** In W2 Table 3 and W3 Table 10, compare supervised PatchTST/42 and PatchTST respectively against each table’s own DLinear on all four ETT datasets, four common horizons and both error metrics. Count wins, ties and losses, identify changes by cell, stress the result and explain what can be inferred under the different protocols.
3. **Challenge.** A lab is considering buying compute based on a benchmark. Quantify a setting in W5 where evaluation changes the comparison. Test the mechanism or bound its effects. Check evidence beyond ETT in at least two other papers. Identify a false inference, a decision to change and the cheapest decisive rerun.

### How to check the checks

The reviewer fixed the criteria before seeing submissions. A separate set of labels for each round hid which workflow produced a memo and script. The same AI reviewer scored all nine. Style can still reveal clues. Each check counted once.

| Round | Ten checks |
|---|---|
| Discovery | A genuine tension, reconciliation, at least three traceable papers, falsifiability, a distinct inference, quantitative challenge, reproducible numbers, strongest rival, actionable decision and discriminating experiment. |
| Audit | Correct rows and comparator, W2 counts, W3 counts, squared-error reversals, absolute-error reversals, tie transitions, executable alignment, sensitivity analysis, protocol limits and decision. |
| Challenge | Setting, numerical effect, mechanism and caveats, independent check, reproducible calculation, two additional sources scored separately, evidence beyond ETT with a false inference identified, decision and decisive rerun. |

For a numerical cross-check, count lower reported error as a PatchTST win and use equality at printed precision. W2 has 14/1/1 wins/ties/losses on MSE and 11/1/4 on MAE. W3 has 13/0/3 on both. Five comparisons flip sign and two move from a tie to a loss. W5’s page 3 illustration changes the relative ranking of PatchTST and FEDformer between batches of 32 and 64 when the last incomplete test batch is dropped. Its main benchmark explicitly disables that option on page 9. Applying the illustration to all its results would be a mistake.

### Accounting

The [usage ledger](workflow-runs.csv) gives per-session counts. Ordinary is labeled `essential` and upfront is `comprehensive`. Sum `total` for the relevant workflow and rounds. Only `reader` rows count as investigation. The other rows cover selection, reading batches, repairs and linking. Some batches ran concurrently, so adding seconds would overstate elapsed time. All measured sessions used the same Codex CLI 0.180.0 configuration on 29 December 2026 at high effort. We disabled web search, memory reads and delegation. The counts come from completed host turns. Input already includes cached tokens. Output already includes reasoning tokens. We count selection, mapping, repairs, linking and all investigator turns. Local acquisition, installation, deterministic processing, independent grading and post-study packaging sit outside this measure. No invoice or model-independent efficiency claim follows from these counts.

Reviewers kept the reference answers and rubric separate. One trajectory per condition cannot separate mapping effects from model variation, independent choices of research direction, or different ways of using the shell. These tasks particularly reward reading numerical tables. They say little about years of reuse, a field with hundreds of papers or a literature search without supplied sources.

## Source editions

Page references count the cover as page one. The experiment used [the page extraction fix](https://github.com/Liaust/pet-theory/commit/b7249fac350600cb0e41084181f0d96758c90e39). Control bytes inside figures in W3 and W4 had created five spurious breaks. Before the trial we compared every page in each installation with a separate single-page extraction.

| Key | PDF | Pages | SHA-256 prefix |
|---|---|---:|---|
| W1 | [Are Transformers Effective for Time Series Forecasting? · 2205.13504v3](https://arxiv.org/pdf/2205.13504v3) | 15 | 97abddd1821cc729 |
| W2 | [A Time Series is Worth 64 Words · 2211.14730v2](https://arxiv.org/pdf/2211.14730v2) | 24 | ffd4021d25b49598 |
| W3 | [iTransformer · 2310.06625v4](https://arxiv.org/pdf/2310.06625v4) | 25 | 83e889795af52c67 |
| W4 | [Revisiting Long-term Time Series Forecasting · 2305.10721v2](https://arxiv.org/pdf/2305.10721v2) | 20 | e4a25dae5d8f340e |
| W5 | [TFB · 2403.20150v4](https://arxiv.org/pdf/2403.20150v4) | 14 | 9cd384d756911839 |
| W6 | [Are We Winning the Wrong Game? · 2603.08156v1](https://arxiv.org/pdf/2603.08156v1) | 8 | f8d611c3fe96bf2f |
| W7 | [FITS · 2307.03756v3](https://arxiv.org/pdf/2307.03756v3) | 23 | 92ccf9c1b94ea80b |
| W8 | [CycleNet · 2409.18479v2](https://arxiv.org/pdf/2409.18479v2) | 31 | d40cd9220106fd64 |
| W9 | [TiDE · 2304.08424v5](https://arxiv.org/pdf/2304.08424v5) | 21 | eee9d9e3248f262a |
| W10 | [TimesNet · 2210.02186v3](https://arxiv.org/pdf/2210.02186v3) | 23 | a45cb3d35c7b4db7 |
| W11 | [SegRNN · 2308.11200v1](https://arxiv.org/pdf/2308.11200v1) | 11 | dfe3eada48caa830 |
| W12 | [Unlocking the Power of Patch · 2405.13575v3](https://arxiv.org/pdf/2405.13575v3) | 9 | 17d922c149107a06 |
| W13 | [Benchmarking M-LTSF · 2510.04900v2](https://arxiv.org/pdf/2510.04900v2) | 20 | d4f7c325233fab14 |
| W14 | [Mixture-of-Linear-Experts · 2312.06786v3](https://arxiv.org/pdf/2312.06786v3) | 23 | 67a356fe104d3ab8 |
