# Release candidate verification

Version 0.1.0rc1 uses pack format 1.0. The independent checks below were done by fresh coding agents on Linux. They establish what worked in these exercises. They do not establish scientific peer review or a performance advantage over another workflow.

## What another agent could do

| Check | Observation |
|---|---|
| Clean setup | A separate agent installed a development checkout in an empty project, read the installed skill and researched which weekday most often falls on the thirteenth. Two calculations agreed on 688 Fridays in a 400-year Gregorian cycle. The agent produced and checked a PDF and pack. |
| Host discovery | Local Codex CLI 0.180.0 exposed the installed skill through its app server. An empty neighboring directory remained clear. Discovery survived moving the checkout and starting with a fresh Codex home. This was separate from the agent-led study. |
| Real research | Work on the Eelde question began in an empty directory while the recorder was in development. It used KNMI observations, source documents and a local analysis plan. We registered the evidence, replayed the calculation through the runtime and checked the result against the original. The local plan was never publicly preregistered. |
| Independent challenge | A fresh agent had the original export without the working notebook or private sources. It checked the inputs, reproduced the depth result byte for byte and wrote a separate analysis of duration. We ran that calculation in a fork and verified the match. Both analyses share the same underlying observations. |
| Recovery | Killing the coordinator during a live child left the attempt unresolved. Inspection succeeded. Another run and premature conclusion were blocked. After the child exited the attempt could be closed as interrupted. A retry requires a fresh ID. |
| Downloads and display | Both ZIPs matched their respective release folders. The paper and follow-up opened, citation targets resolved and both outputs reproduced. Browser checks covered 320, 390, 768, 1024 and 1440 CSS pixels, copy controls, the challenge reveal and a ZIP download. |

## Repeat from a reviewed clone

Run these commands at the repository root with Python 3.11 or newer. Tests run only local fixtures and the two pinned example analyses. Inspect them before executing.

```sh
python3 -m pet_theory doctor
python3 -m unittest discover -s tests
python3 -m pet_theory verify site/study
python3 -m pet_theory verify site/challenge
```

[The example checks](../tests/test_examples.py) compare every ZIP entry with the corresponding file, check parentage and reproduce the recorded output bytes in temporary directories. The two example programs need only the included daily data and the Python standard library. The [rebuild guide](../site/study/files/README.md) includes the optional network step for recreating the daily series from hourly files.

| File | Expected SHA-256 |
|---|---|
| Original research-pack.json | `04d6344afa18377eb90e33abc70f3579af8d01b244b66d7b8ee9fe032d26de15` |
| Follow-up research-pack.json | `d79f3f159e6473745f2de758e11f1a2409518adc8334e16d859d8a2c61c791ab` |
| Daily data | `68670cdb88a518704f1183cbf7e00ade02aad546a8391fe6ee448a7a40841468` |
| study.zip | `7e17abcc9346b10255f7d12feb9f6446c36f9a22d9b3a7a85aec56290ee987fe` |
| challenge.zip | `4aa16dfbf16d53ab87d503bc817d12d3b297963d51a62611028e10d006d86af1` |

Published file hashes identify these specific downloads. A new export can have different PDF metadata and ZIP timestamps. Compare the underlying data and calculation outputs when reproducing the research.

## Try a new handoff

1. Follow [SETUP.md](../SETUP.md) in a blank project. Give the agent a question unrelated to weather. Check its access assumptions and the offered cost of deeper analysis.
2. Interrupt after a checkpoint. Start a fresh session with just the workspace. Check the proposed next action and look for duplicated work.
3. Inspect the exported PDF, recorded output and omissions. Check whether each central conclusion actually follows from the named evidence.
4. Give another agent only the export. Ask it to reproduce a result, change a definition and write a new paper. Compare the parent manifest digest with the original after the fork.

## Boundaries

Tested on Linux with Python 3.13 and Chromium. Both installation layouts and their local executables were exercised. Native Claude Code discovery and end-to-end sessions, macOS and WSL remain unverified. Host tools and permissions govern delegation, literature access and any optional formalization. Lean proof generation was outside these empirical exercises. There is no automated claim of literature completeness, provenance authentication or safe execution of imported code.
