# What does it cost to compare two results?

The right amount of context depends on what could change the answer. We ran a small test using the two public Pet Theory studies about rain at the same weather station. They measure different outcomes on the same observations. An agent could easily mistake one for independent replication of the other.

The [follow-up experiment](GRAPH-TRIAL.md) measures the additional work of generating claims and relationships across five pairs of papers.

## A reproducible reading exercise

From a checkout with Python and Poppler's `pdftotext`, give the script a new output directory.

```sh
python3 tools/reading_trial.py ../reading-inputs
```

This builds three prompts and a plan locally. It makes no model calls. The script uses the same terms, “weekend precipitation difference interval”, for both papers. Each prompt asks the same question about outcomes, uncertainty, resampling, controls and independence. For an optional comparison, give each prompt to a separate fresh agent with tools off and record the actual usage reported by that host.

We specified ten checks before reviewing the answers. Give one point each for site and period, amount difference with interval and units, duration difference with interval and units, interpretation of both intervals, shared observations, distinction between outcomes and independent replication, resampling unit, numerical sensitivity and a correct page citation for each of the two studies. Accept only evidence present in the prompt. Flag unsupported additions separately.

| Input per paper | Requested effort | Source characters | Host input tokens | Host output tokens | Checks satisfied |
|---|---|---:|---:|---:|---:|
| All pages | High | 16,730 | 24,119 | 389 | 10/10 |
| One ranked page | High | 4,978 | 18,579 | 376 | 10/10 |
| One ranked page | Low | 4,978 | 20,503 | 390 | 10/10 |
| One short passage | High | 1,600 | 17,755 | 405 | 7/10 |

Source counts cover the pair and exclude page labels. These were single Codex runs on 28 December 2026. Each reported 9,344 cached input tokens. Host input includes instructions and other context. It varied even on identical prompt text. Effort is the requested setting. These observations cannot establish the best model, predict a bill, or estimate an entire investigation.

The selected pages contained both results and essential caveats. They used 70% less document text. In these two high-effort runs total input was 23% lower. Short passages saved only another 824 host input tokens and left three important gaps. The agent correctly marked the missing duration bounds, resampling method and sensitivity as unknown. These papers summarize unusually much on their first pages.

## What changes in a longer paper?

In a separate field trial, a fresh agent studied traffic waves on a circular track. A lexical shortlist selected six of 37 pages from two public PDFs. The estimate was 5,820 versus 31,735 English input tokens for one read. **Only two of the four eventual evidence pages were on that shortlist.** The agent opened additional pages to inspect the methods, figures and tables. The estimates describe the initial selection only.

A second agent received just a programme ZIP and the public software, reacquired the matching PDFs and verified all four original passages. It then compared a statement about one setting in experiment B with the values for both settings in [the preprint, page 11 and Tables 2–3](https://arxiv.org/pdf/1705.01693). Relative to the first wave window, the printed standard deviations imply reductions of about 33% and 50%, respectively. The text associates the larger reduction with the first setting. This discrepancy matters for interpreting which setting worked best. Both values are below the original baseline. The observation concerns that preprint version and makes no claim to priority.

## How to use the result

- Use citation links to find rival explanations. Check whether multiple papers reuse the same data.
- Estimate locally with `plan-map`. Treat passages as pointers. Read the surrounding pages, the relevant table and the definition of the baseline before accepting a claim.
- Use `reading` to spot repeated text requests across paths. Reviewers may need to revisit the same passage independently.
- Keep the ordinary evidence trail on every path. Opt into decomposition when two accounts disagree, an assumption matters to a test, or several paths need the same claim. Map the relevant assertion and its limits once. Reuse its ID and locator.
- Validate a broader mapping strategy on harder corpora with known disagreements before generalizing these numbers. This exercise measures reading inputs. It does not measure the total cost of creating or maintaining a graph.
