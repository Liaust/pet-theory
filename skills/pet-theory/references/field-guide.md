# The field guide

Use the installed script from any directory. In examples, `pt` stands for `python3 -I /absolute/path/to/scripts/pet.py`. Keep your working directory outside the program checkout. Supply UTF-8 JSON files you create, with one record or a list of records. Use unique IDs. For a programme, replace `run` with the path directory, such as `lab/paths/A`, and put `--unit N` before each modifying command. Put drafts and source copies in private/, executable material intended for handoff in files/. The examples illustrate the shape. Replace the content with genuine evidence.

## Open or recover

```sh
pt init run "Your actual question"
pt resume run
pt checkpoint run "Check the control before interpreting the result."
```

Open run/status.html after checkpoints. research.json is authoritative. History is public on export. Write only material suitable for the recipient. Previous snapshots live in private/versions. An uncertain attempt needs human or agent inspection of private/runs/ID, including the exit file and outputs. Check for live processes, remote jobs and side effects before resolving it. Resolve it as interrupted if no terminal record can be established. Never repeat an attempt under its old ID.

## Evidence and tests

`pt add run sources sources.json` accepts records like this.

```json
{"id":"S1","title":"Source name and date","url":"https://example.org/","locator":"page or table","note":"Specific observation and qualification"}
```

With permission, use `pt pin run S1 source.pdf` for a standalone study. In a programme the coordinator attaches the PDF once via [the shared library](library.md). Leads use `pt --unit 1 use lab W1 A S1 --locator "Methods" --note "Defines the control"` to register the source in place of adding or pinning that PDF in a path. For a local-only dataset omit the url key, pin the approved input and describe any access limits in the omissions. Do not invent a URL.

Write code and inputs under run/files/. Review rights and check for secrets. Include every necessary file and a short reproduction guide. Register each once with `pt asset run A1 analysis.py "Computation"`. Settle names and contents first. A changed artifact fails verification. Restore the original and register revisions under fresh paths and IDs.

`pt add run tests tests.json` accepts this shape.

```json
{"id":"T1","hypothesis":"What could fail","method":"Comparison, controls, decision rule and scope","command":"python3 analysis.py","status":"planned","evidence":["S1","A1"]}
```

- `pt run run T1 python3 analysis.py` requires the exact recorded argument list. When T2 builds on T1, give T2 the IDs of the underlying sources and input artifacts, including the output artifact named by T1’s receipt if needed. A test ID is not a file. Connect T2 to T1 via a link. The executable runs with local privileges in a fresh copy of files/ containing only the artifact IDs listed in the test. This is dependency staging, without a shell or security sandbox. Include every input and script. Use an interpreter explicitly. Review it first, including outbound access. It should print publishable results, keep pinned inputs intact and never include private paths. Inspect new files in private/runs/ID/files/, copy selected outputs to files/ and register them separately.
- After checking the output, use `pt conclude run T1 inconclusive "Finding, control checks and uncertainty"`. Other interpretations are supported, contradicted or observed. An unresolved execution can only be closed as interrupted. A nonzero exit stays failed.
- For a derivation, review or externally completed test, add an observed record with a result, evidence and a command field describing how to check it. Such entries have no runtime receipt. Never claim they were run by the tool.

`pt add run claims claims.json` accepts records like this.

```json
{"id":"C1","text":"Qualified claim","status":"inconclusive","evidence":["T1","S1"],"limits":"What this test cannot distinguish"}
```

When recovering an older import with a missing result, use `pt restore-result run T1 "Actual result and source, or explicit gap"` inside the assigned unit. It accepts only an absent field in an imported terminal record and labels the correction in history. If the path has closed, reopen it with an authorized unit and submit the correction for review. Never invent a result.

Claim states are supported, contradicted, reported, provisional, inconclusive, observed and disputed. Square brackets around IDs in paper text are reserved for citations.

Connect two records with `pt add run links links.json`. Both IDs must exist in the same path. For example, `{"from":"T2","to":"T1","relation":"checks","note":"Independent enumeration with the same input"}`. A link describes the relationship. Keep the actual evidence IDs on the test and claim.

Use `pt show run C1` for direct neighbors. Check references against the original. Cite IDs as [T1] or [A1, S1] in the paper.

## Leave a reproducible calculation

Before submitting a central result, pin one final guide with `pt asset`. Identify the claim, environment, seeds, working directory, ordered commands, expected values and tolerances. Label pilot instructions by scope. A filename such as `README.md` does not identify the final recipe.

Add the applicable links with `pt add run links links.json`. In this example, external run T1 produced table A3. T2 compared that table with a saved result. Guide A4 covers claim C1.

```json
[
  {"from":"C1","relation":"replay:guide","to":"A4","note":"Final analysis. The pilot used different filters."},
  {"from":"T1","relation":"replay:external","to":"A2","note":"Manifest of restricted survey inputs."},
  {"from":"A3","relation":"replay:generated-by","to":"T1","note":"Table saved outside the recorder."},
  {"from":"T2","relation":"replay:compares","to":"A3","note":"Compared row counts only."}
]
```

- Link a claim or test to its guide. Choose one guide per ID. Register a revised finding and guide under fresh IDs.
- Link a test to an external source or a pinned manifest of required files. Give exact versions, access conditions, locators, file sizes and SHA-256 digests. Record both original and transformed bytes when they differ. Keep restricted data private. Use `pt omit` to explain missing inputs or fingerprints.
- Link a derived file to its generating test. The recorder already connects captured stdout. For an external calculation, record a separate observed test with its command, code and inputs.
- Link a comparison to each saved output it checks. Include those artifacts in the test evidence. Links never stage inputs.

## Deliver or continue

`pt add run paper paper.json` accepts one document.

```json
{"title":"Question","authors":["Credit responsible contributors and disclose agent work"],"abstract":"Answer [C1]","sections":[{"title":"Method","body":"First paragraph.\n\nSecond paragraph."}],"limitations":["Boundary"],"questions":["What should the next researcher change?"]}
```

```sh
pt rights run "Specify actual reuse terms"
pt omit run "Describe unavailable or deliberately excluded material"
pt export run release-1
pt verify release-1 --trace C1
pt bundle release-1 study.zip
pt fork release-1 alternative "Which assumption changes the result?"
```

Use a real claim or test ID. For a programme use `pt verify dossier --trace A:T1`. The command verifies the whole pack before returning evidence in JSON. Paths start at the pack root. Read the guide and omissions. Verification checks the manifest file's digest. Check its entries and any source hashes against separately authorized originals.

A null receipt means the recorder has no execution record. In a test trace, `citing_claims` lists files cited by claims that mention the test. They may include the guide or data manifest in older packs. Only artifact IDs in `receipt.inputs` were staged. Treat missing links as unknown. Verification neither fetches external data nor executes the recipe.

For a programme, `reviews` lists decisions on submissions naming this ID and includes any recorded challenge. An empty list means no submission named that ID directly. A claim trace keeps the original `claim.evidence` and also follows tests submitted alongside the claim in later reviews. Check whether a later test narrowed or contradicted the finding. The `path_status` applies to the whole path. Check which claims the reviewer examined with `pt show dossier A`.

A fork carries all previous evidence and pins the original manifest. It requires a new paper. Use fresh IDs, preserve parent files, add your own claims and compare the results. Only listed files are copied. The public release also includes history, source metadata, a localized copy of the reader, and a PDF unless --no-pdf was requested. Keep both workspaces if future work needs private originals.
