# Try to disprove a contribution

Forced Novelty asks you to keep looking when a familiar answer turns up. It cannot certify priority. Agree on the research scope, access, work limit and stopping conditions before starting. The mode grants no additional permissions.

## Follow the open question

Run the [discovery loop](discovery.md). When an earlier result settles the question, record `known` with its exact locator and the equivalence. Ask which assumption might change the answer. Try a boundary case, a different mechanism or a stronger control. Start a child path with `--origin` when the question changes. Check whether a difference would matter before investing in it.

Before submitting a possible contribution, include the closest primary source, a fresh decisive test and the claims that cite that test in `--evidence`. A provisional claim must also cite that source. Record what you searched and what remains open.

## Check what the result would change

Before shelving a result because a larger application is unresolved, try to name a decision a researcher could make today. Could two implementations pass the usual check, yet only one preserve a property the original method requires? Can you supply the input that separates them? Look for an existing use of that requirement and check whether earlier work already settles this narrower question.

Distinguish a restriction the field actually uses from one you added to make the example work. If the narrower result matters on its own, challenge it on its own terms. Preserve the broader gap. If its value depends on an unsupported assumption, test that assumption or pause. Use the existing review and next action to record the distinction.

## Arrange three independent checks

For path A awaiting review on unit 1, use a fresh folder outside the programme.

```sh
pt --unit 1 challenge lab A ../review-A
```

Check disclosure before sharing anything. Use three distinct reviewers who have never led this path. Work sequentially when necessary. The command creates files only. The coordinator collects the returns into `review.json` and `novelty.json`. Preserve the path, unit and digest. Keep private excerpts and credentials out of both files.

1. The **skeptic** follows the [challenge procedure](challenge.md). Try to break the claim under its stated assumptions. In `review.json`, include every checked claim, the closest source and the decisive test in `evidence`.
2. The **historian** looks for a result that already implies the claim. Try equivalent formulations, older names and citation trails in both directions. In `searches`, record at least two distinct queries. Give the corpus and date in `where`, the terms or citation route in `query` and the strongest hit or bounded miss in `finding`. Read the original. Give its submitted source ID in `nearest`. Explain the exact overlap and remaining `difference`, its `importance` and the search `limits`. Include inaccessible work and plausible missed equivalents.
3. The **replicator** checks the decisive test independently. Prepare a [separate task](challenge.md#independent-calculation) with definitions, inputs and tolerances before revealing the answer. The full packet contains the result. Use a separate derivation, implementation or observation. A replay alone cannot establish independence. Give the submitted test ID in `replication`. Record the independent `method`, actual `finding` and a `comparison` with the reference result, including tolerances and shared assumptions. Inspect code and dependencies before authorized execution.

## Decide what survived

Check the result at the level where someone would use it. A pooled gain may reverse in every subgroup. Two mechanisms may differ in simulation yet produce identical recorded data. If a change of variables, averaging or conditioning matters, try to construct a case where it changes the decision. State which evidence fixes that choice. A proof that the available observations cannot decide the question can itself change what a researcher should measure next.

Try to remove the new step. With only the nearest prior result, what could a researcher already calculate, rule out or test under the same conditions? In `importance` name the specific inference or decision that changes and the evidence for it. In `scope` state exactly where it holds. If the only difference is notation, a convenient example or a parameter nobody needs, keep searching. If applying the result to the original problem needs another assumption, test that assumption or narrow the claim and leave the larger question open.

Inspect the evidence behind all three returns. Use the actual reviewer labels for `reviewer`, `historian` and `replicator`. The software checks labels and evidence links. It cannot authenticate reviewers, evaluate a search or verify the reported match.

Only when the checks agree, list the covered claim IDs in `claims` and state their exact `scope` in `novelty.json`. They must share the same rechecked test and prior comparison. Set both outcomes to `survives`.

```sh
pt --unit 1 decide lab A candidate --challenge ../review-A/review.json --novelty-check ../review-A/novelty.json --next "Test the remaining boundary"
```

If a reviewer finds prior work, a mismatch or a gap, record it in the [ordinary decision](programme.md) and omit `--novelty-check`. Register consequential new evidence or a narrower claim in another authorized unit. If independent review is unavailable, keep the claim provisional. When useful tests or resources run out, settle the paths and use `stop`. Report the strongest findings, search limits and what could reopen the question.
