# How much evidence should follow a disputed claim?

**Start with the exact point of disagreement.** In two questions about Wigner’s friend, a short note on that point used the fewest host tokens through independent review. When we wanted a graph, mapping the pages the investigator had already identified cut generation tokens by **78.0%** against reading the same papers in full. One short map also introduced a timing error that reappeared in a research memo.

Use a note for the next investigator when it is enough to state the issue and point to both passages. Reserve a map for a premise that other paths need to inspect, challenge or verify again. Check each consequential link against the original protocol. We have no evidence here of a universally best workflow.

## The real cost of a handoff

For each question, one investigator started from a broad interest and chose a live disagreement. We copied that investigator's memo, question and page references into three separate workspaces. One received nothing further. The other two received either a short note or a small graph prepared from exactly those pages. Each new investigator had all nine original papers and wrote a memo and an executable test. A fresh reviewer challenged each submission without seeing its handoff.

| Handoff | Shared opening | Extra preparation | Investigation | Review | Total | Change |
|---|---:|---:|---:|---:|---:|---:|
| Memo alone | 584,929 | 0 | 3,140,312 | 631,242 | 4,356,483 | — |
| Plus note | 584,929 | 36,549 | 1,975,053 | 766,631 | 3,363,162 | −22.8% |
| Plus graph | 584,929 | 37,475 | 2,494,081 | 670,378 | 3,786,863 | −13.1% |

Each row includes both openings to show the cost of choosing that workflow. We ran each opening once. The 18 measured sessions used 10,336,650 tokens in total. The [ledger](adaptive-runs.csv) separates them from additional experiments.

| Handoff | Uncached input | Cached input | Output | Total excluding cached input | Change on that basis |
|---|---:|---:|---:|---:|---:|
| Memo alone | 308,049 | 4,017,907 | 30,527 | 338,576 | — |
| Plus note | 307,024 | 3,032,256 | 23,882 | 330,906 | −2.3% |
| Plus graph | 329,848 | 3,428,001 | 29,014 | 358,862 | +6.0% |

Much of the difference came from repeated context during tool use. The note still used fewer tokens with cached input excluded, though the margin is small. Neither column is a bill. The graph took only 926 more tokens than the note to prepare. Subsequent research accounted for most of the difference between them.

### Two disputes, different results

| Question and handoff | Total | Excluding cache | Science | Review |
|---|---:|---:|---:|---:|
| Bell tests · memo | 2,154,042 | 157,898 | 10/10 | 4/4 |
| Bell tests · note | 1,492,440 | 153,744 | 10/10 | 4/4 |
| Bell tests · graph | 1,571,482 | 159,152 | 10/10 | 4/4 |
| Observers · memo | 2,202,441 | 180,678 | 10/10 | 4/4 |
| Observers · note | 1,870,722 | 177,162 | 10/10 | 4/4 |
| Observers · graph | 2,215,381 | 199,710 | 10/10 | 3/4 |

**Bell tests.** Which Bell violations could a lab use as evidence against Local Friendliness? The opening investigator singled out the reliability of retrieving a friend's earlier observation. The follow-up asked how including or omitting those readouts in a Bell score affects the inference. The three answers agreed on the main mathematical boundary. Their experiments differed. One reviewer showed that a stronger test on the same observations could succeed with 5% added noise when the proposed trigger failed. Another found that analyzing trials by their preparation could reveal a violation hidden by pooling. These are checks on constructed cases. No laboratory experiment ran.

**Observers.** Does a machine sending a distinguishable message guarantee a unique earlier outcome? A [thoughtful observer proposal](https://arxiv.org/pdf/2209.08491v4#page=16) and a [critique involving multiple successors](https://arxiv.org/pdf/2302.12707v3#page=8) make the question concrete. All three investigators distinguished the number of observers from whether one earlier value is fixed and faithfully retrieved. The note-assisted review considered a physical message with no earlier observer outcome. That changed how the proposed statistic could be interpreted.

**A numerical check passed and a proposed decision failed.** The graph-assisted review in the second dispute derived an allowance for reading errors, then proposed a rejection threshold that implicitly required perfect reads. With its own allowance, the minimum predicted disagreement in one example could fall from 20.8% to zero. The underlying conditional calculation survived. A separate grader caught the missing condition. Carry every change of assumptions through to the final decision.

## How much did four pages buy?

Both investigators selected four pages. For a separate, exploratory comparison, we repeated the graph request with all the pages of the papers they had chosen. We kept the opening, including its page references, the question, output limit and extraction instructions fixed. The all-page readers knew where to look. Neither of these two additional graphs went to a research lead.

| Dispute | Selected / available pages | Selected tokens | All-page tokens | Claim locations in common | Coverage, selected / all |
|---|---:|---:|---:|---:|---:|
| Bell tests | 4 / 101 | 18,288 | 98,038 | 4 of 4 | 5/6 · 5/6 |
| Observers | 4 / 72 | 19,187 | 72,327 | 5 of 5 | 5/6 · 4/6 |
| Total | 8 / 173 | 37,475 | 170,365 | 9 of 9 | 10/12 · 9/12 |

Page counts include the same 44-page work in both comparisons. Each of the nine claims had a counterpart citing the same page. Some claims share a page. Agreement on location did not ensure agreement on scope.

| Input | Supported links | Useful open questions | Weak | Faulty |
|---|---:|---:|---:|---:|
| Selected pages | 5 | 2 | 1 | 1 |
| All pages | 6 | 3 | 0 | 0 |

A blinded reviewer checked all 18 links. One selected link treated a [consistency check](https://arxiv.org/pdf/2008.05100v2#page=9) as support for preferring [one decoder over another](https://arxiv.org/pdf/2409.15302v3#page=15). Either decoder could be checked that way. The other defect concerned timing. The [definition of communication](https://arxiv.org/pdf/2209.08491v4#page=20) permits an unread message. It does not require the sender to dispatch it before the recipient chooses a setting. [Figure 3](https://arxiv.org/pdf/2209.08491v4#page=22) illustrates why the distinction matters. The stronger sequence also appeared in the graph-assisted memo. That schedule suffices for its stated example. Treating it as a requirement would exclude valid protocols. We cannot establish what caused the wording.

The longer reading avoided these link defects but dropped the restriction on predecessors from [one proposed identity condition](https://arxiv.org/pdf/2302.12707v3#page=13). None of the four maps supplied a distinct additional test or restriction beyond the opening and the five specific coverage checks.

### Can a targeted recheck repair a link?

The separate map review identified two disputed links. We gave two fresh readers a specific challenge, each original four-page selection and one extra page. They revisited only the links at issue. A coordinator narrowed the wording and rebuilt separate copies. The original reviewer checked the replacements and found both issues resolved. Adding the two model calls brings map preparation to **75,159 tokens**, 55.9% below the uncorrected all-page control. This comparison excludes the cost of detecting the defects, manual editing and external grading. It cannot establish the savings of automatic repair. All main scores and usage counts above describe the original handoffs.

## What survives without PDFs?

In a second exploratory check, a fresh agent received just the opening and any supplement. It had to locate four source pages, recognize one unsupported assertion and answer one logical question. Two orderings per topic gave 24 responses per format. The memo alone, structured graph and a compact text rendering of the graph each matched 24 reference answers. The note matched 22. Its two abstentions concerned the same question about predecessors. The note mentioned successors only.

This was a lookup test designed after seeing the handoffs. The opening singled out four pages, so guessing by elimination could succeed. The reader given only the memo identified a page even though it lacked the detail needed to substantiate that response. An abstention can be warranted. Use page references to retrieve evidence. A correct page number alone cannot settle a dispute.

## How to audit the comparison

We used three separate project copies per question using the [same Pet Theory revision](https://github.com/Liaust/pet-theory/tree/638a6626b586f6a77b48dfe7cb62b95a4e5c4152) and the same Codex CLI 0.180.0 configuration at high effort on 29 December 2026. Each session was fresh with web search, memory reads and delegation disabled. All six follow-up investigators opened their handoffs. The reviewers saw the resulting code as text. Separate graders inspected and replayed the calculations, which also matched byte for byte in six private programme packs. The two graph packs include post-study corrections. We verified the anchors after forking and reattaching the original papers.

The discovery prompt asked for an unresolved inference that could change the next experiment, its strongest rival and up to four pages from at most three works. With no unresolved issue the extra preparation would have been skipped. Both investigators nominated four pages. Both preparation calls per topic received those same pages, the memo and its disputed inference. We requested two to five assertions and about 260 words of content. The graph additionally required private excerpts and typed links. The note used prose with locators. Each new lead received a follow-up question fixed before discovery. It could diverge from the narrower point the first reader chose.

The main protocol, questions and rubric were fixed before discovery. Each topic had a separate AI grader, blind to the handoff labels, with an independent reference calculation. Style may still reveal clues. The ten science checks cover traceable disagreement, a valid executable test, contribution versus prior work, and a discriminating next step, plus six checks per topic.

- **Bell tests** covered assumptions, the two-setting bound, asymmetric settings, an explicit separating example, scope of realizability and a changed premise.
- **Observers** covered the bridge from thought to record, the variable-agent objection, explicit trial weights, a proposed repair, limits of identification and implementation.
- **Reviews** were scored separately for a checked premise, independent challenge, defensible verdict and usable next test. Graders recorded consequential omissions even when a score was perfect.

The graph comparison was designed after seeing the short maps. It rewarded five specific aspects of each dispute and one additional source-backed test or restriction. It favors the issues already visible in the selected material. Neither this exercise nor the main scores can establish equal research quality. There was one run per main condition per dispute. The note and graph were independently composed, so differences in content, investigator choices and tool use can all affect the result. Scientific priority remains open.

The ledger uses `shared/start` once per question. For each main row sum that opening and the workflow's `prep`, `lead` and `review` entries. `plain` means memo alone. The `full` and `correction` conditions and the `probe1` and `probe2` stages belong to separate comparisons. The `lines` condition uses a compact text rendering of the same graph. Count cached input once, and include reasoning within output. The 38 recorded calls total 10,785,942 host tokens. This excludes acquisition, installation, deterministic processing, independent grading, pack assembly and the coordinator.

### Source editions

Both opening workspaces contained nine identical public PDFs. The 180 physical pages matched individual page extractions. Counting starts at the PDF cover.

| ID | PDF | Pages | SHA-256 prefix |
|---|---|---:|---|
| W1 | [1907.05607v4](https://arxiv.org/pdf/1907.05607v4) | 15 | 70b883e410a3c608 |
| W2 | [1902.05080v2](https://arxiv.org/pdf/1902.05080v2) | 10 | 3e477f617e7be08b |
| W3 | [1804.00749v1](https://arxiv.org/pdf/1804.00749v1) | 10 | d0f2b7bdeea2152d |
| W4 | [2205.12223v2](https://arxiv.org/pdf/2205.12223v2) | 7 | 26d5c9e6d7a8cd6f |
| W5 | [2209.08491v4](https://arxiv.org/pdf/2209.08491v4) | 44 | 562bc9e765662870 |
| W6 | [2302.12707v3](https://arxiv.org/pdf/2302.12707v3) | 28 | 2a53fa557a8b9237 |
| W7 | [2409.15302v3](https://arxiv.org/pdf/2409.15302v3) | 29 | b0cde2eafa24c2bc |
| W8 | [2008.05100v2](https://arxiv.org/pdf/2008.05100v2) | 28 | 0f8e2d5aea718c4a |
| W9 | [2003.07464v6](https://arxiv.org/pdf/2003.07464v6) | 9 | 58018e8424b1addb |

See also the [earlier paired reading study](GRAPH-TRIAL.md) and [three-team investigation](WORKFLOW-TRIAL.md).
