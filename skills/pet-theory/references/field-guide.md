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

## Deliver or continue

`pt add run paper paper.json` accepts one document.

```json
{"title":"Question","authors":["Credit responsible contributors and disclose agent work"],"abstract":"Answer [C1]","sections":[{"title":"Method","body":"First paragraph.\n\nSecond paragraph."}],"limitations":["Boundary"],"questions":["What should the next researcher change?"]}
```

```sh
pt rights run "Specify actual reuse terms"
pt omit run "Describe unavailable or deliberately excluded material"
pt export run release-1
pt verify release-1
pt bundle release-1 study.zip
pt fork release-1 alternative "Which assumption changes the result?"
```

A fork carries all previous evidence and pins the original manifest. It requires a new paper. Use fresh IDs, preserve parent files, add your own claims and compare the results. Only listed files are copied. The public release also includes history, source metadata, a localized copy of the reader, and a PDF unless --no-pdf was requested. Keep both workspaces if future work needs private originals.
