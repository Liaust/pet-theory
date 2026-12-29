# What we need to learn next

[The study and programme exercises](PRODUCT.md) set a practical standard for a research handoff. [Verification](docs/VERIFICATION.md) distinguishes exercised behaviour from open questions.

## Questions still worth testing

1. **What survives a long investigation?** Run a genuinely multi-day programme with a defined resource allocation. Inspect recovery after a real host restart, the cost of revisiting prior work and whether later decisions use earlier objections correctly.
2. **Would a domain expert pursue the result?** Give a qualified reader the best candidate, nearest literature and strongest objections. Ask what is already known, what could be wrong and which next test would be decisive.
3. **Can a stranger pick it up?** Compare a paper plus code archive with a programme handoff. Count reproduced results, missed assumptions and interventions needed to reach a defensible new claim.
4. **When does a claim map pay for itself?** The [first comparison](docs/GRAPH-TRIAL.md) measured generation on paper pairs. The [three-team trial](docs/WORKFLOW-TRIAL.md) measured two handoffs in a table-heavy field. Next, repeat in a field where claims depend on assumptions scattered across papers. Test a map built around one contested decision. Count which missing alternatives a fresh reviewer catches and include review costs.
5. **How portable is setup?** Exercise a full programme in native Claude Code, on macOS and under WSL. Keep discovery services optional. A shared folder should always remain useful by itself.
