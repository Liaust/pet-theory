# Write the paper a skeptical reader needs

Use this when deciding whether to write, drafting a manuscript, or revising one after review. Work from the settled record. The human should be able to understand the result without installing anything. The pack carries the full investigation. Keep this pass separate from spending new research units.

## Decide whether there is a paper

Read the strongest claim, the actual test or proof, the nearest primary source and the strongest objection. Try to complete this sentence in ordinary language.

> Under ___, we found ___ by ___. The closest prior result covers ___. This matters because ___. The conclusion would change if ___.

If any blank hides a missing test, return it to the coordinator. A null result is useful when it rules out something precise. If evidence runs out, deliver the report with a next test. In [Forced Novelty](novelty.md), inspect the three reviews and the current surviving claim. A discovery paper requires a completed programme. A blocked search, a known answer or inconclusive work gets a report. A new counterexample can qualify.

## Build the argument

Choose a single central question. Sketch the shortest sequence of claims a reader would have to accept. For each consequential sentence, inspect the linked record and locator and the contrary evidence. Use the existing IDs. No separate reasoning diary. Drop unsupported links in the argument. Put alternatives that change the inference in the paper. Keep the full search tree and run logs in the pack.

- **Title and byline.** Name the phenomenon and the finding. Bound the population, model or regime if the title would otherwise mislead. Credit only authorized contributors. Disclose AI drafting, computations, human checks and funding where relevant. Leave absent affiliations and journal claims out.
- **Abstract.** Lead with the unresolved question. State the method, main result with magnitude or exact quantifiers, and the most consequential limit. Close with what a reader can do differently. Keep it self-contained and spell out uncommon terms. Draft it last.
- **Opening.** Give a concrete instance of the puzzle. Place the closest published result beside yours, identify the exact assumption or observation that changes the conclusion and explain why it matters. Cite the primary passage and distinguish borrowed work from your contribution. If the literature is divided, state the incompatible predictions.
- **Body.** Use headings that tell the reader what each step resolves. Define notation before use, keep units alongside quantities and put the core evidence where the conclusion is made. Explain what a result means immediately after showing it. Relegate repeated derivations and secondary diagnostics to cited artifacts.
- **Discussion and limits.** Give the strongest competing explanation a fair test. Name what survived and what failed. State search boundaries, missing access, sensitivity and the narrowest justified inference. End with a tractable next experiment and the observation that would discriminate the rivals. Keep a proposed mechanism clearly separate from an observed effect.

Choose the structure the evidence needs.

| Kind of result | What must appear in the argument |
|---|---|
| Mathematical | Definitions and assumptions, exact proposition, small worked example, proof with boundary cases, dependence on earlier lemmas, scope of any formalization. Separate finite enumeration from a general proof. |
| Empirical | Population and sampling frame, exclusions, comparator, units, measurement and identification assumptions, primary estimate and uncertainty, controls, robustness and alternative explanations. Distinguish exploratory choices from held-out tests. |
| Computational | Input provenance, algorithm and baseline, resource budget and environment, seeds or deterministic rule, evaluation criterion, failure cases and a minimal reproducible check. Explain why the experiment bears on the scientific question. |
| Null result or refutation | Exact target, observable prediction, sensitivity or search bound, counterexample or excluded range, unresolved alternatives. Explain what stronger test could still change the answer. |

For instance, replace “Our search proves the method never works” with “Across all 64 binary inputs of length six, neither rule changed the output. Longer inputs remain untested.” Use actual counts from the record. A failed implementation alone cannot exclude a scientific hypothesis.

## Make the evidence readable

Use [the manuscript format](manuscript.md) for a programme. A source citation `[A:S1]` belongs next to the borrowed statement. A claim `[B:C1]` and a test `[B:T1]` let the reader follow your result. In the preprint source citations become numbered references and evidence IDs become linked superscripts. Keep a sentence meaningful if its references are hidden. Avoid citations inside titles or math.

Read every cited passage, check its version and exact page, section or theorem, and verify that the source record has the actual attribution, title, public stable URL and locator. Include author and year in the source title or attribution in the prose if needed. Do not infer metadata from a filename or invent an author or DOI. Check the generated bibliography against each edition. Describe where, when and under which equivalent formulations priority was checked. “We found no earlier proof under these search conditions” requires recorded searches. Avoid unqualified claims of being first.

For mathematics use `\(x_i\)` inline, or a standalone section paragraph like `\[p = \frac{k}{n}\]`. In JSON, double each backslash. Leave a blank line between paragraphs. The preprint distinguishes paragraphs beginning with `Definition 1.`, `Lemma 2.`, `Theorem 3.`, `Proposition 4.`, `Corollary 5.` or `Conjecture 6.`. State a proof separately, including the role of each assumption. Use simple scripts, fractions and supported symbols. Avoid raw TeX, packages and layout commands. The offline evidence reader retains literal math notation.

## Describe Lean precisely

Offer formalization separately after delivery when useful. Agree on a statement, toolchain, work limit and cost before starting. Never imply that a diagram, a checked example or a file extension is a proof.

For an existing formalization inspect the pinned source, theorem type, imported results and assumptions. Compare the quantifiers and definitions with the mathematical claim. Check a clean build with the approved toolchain under the agreed code policy. Review warnings, placeholders, extra axioms and the output of `#print axioms` for the named declaration. Retain the toolchain version, command and result in the path. Do not execute code from a received pack during inspection. If unavailable, identify the gap and avoid a checked-proof claim.

Map each supported claim to its actual declaration and source in `formal`. Use partial coverage if only a lemma or a restricted case is covered. Full coverage refers to that precise statement only. State what remains outside Lean, including interpretation, data and model assumptions. The exporter checks record links, not theorem validity. Leave `formal` empty for future work.

## Read the finished pages

1. Read title and abstract alone. Could a careful reader infer more than the strongest supported claim? Narrow them.
2. Follow each central claim to the original passage or calculation. Compare units, signs, denominators, quantifiers and uncertainty. Use [the verified trace](field-guide.md#deliver-or-continue) on the delivered pack. With permission, reproduce the calculation in an inspected fresh copy. State whether you started with original observations, a derived table or saved outputs. Report any inputs you could not obtain and any step you only compared.
3. With a fresh reader when available, try to defeat the strongest conclusion. Address the objection in the paper or narrow the claim. Reopen scientific work under the agreed budget if the evidence must change.
4. Inspect the PDF pages, equations, footnotes, links, citations, bibliography, page breaks and final limitations. Compare the readable preprint with `paper.html` and the source records. Resolve broken glyphs, stranded headings, missing references and divergent numbers before handoff.
5. Give the reader the paper, the verified pack and the one next question worth pursuing. For a paper with TeX equations, lead with the checked `preprint/paper.pdf` when available. The evidence reader and its print copy display the literal notation. If no typesetter is available, make the argument readable in plain text and point out which source still needs compilation. Preserve negative paths and unresolved objections. Make no external submission without the owner's authorization.
