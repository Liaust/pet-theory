# Continuing across agent sessions

Use one host session for as long as it can productively continue. In a fresh session reopen the project, invoke Pet Theory and point to the programme folder. Start with `pt resume lab`. No agent chat transcript is needed.

## Optional foreground driver

Check `pt onboard lab` for bounded autonomy, drive approval and the turn limit per launch. Check `pt team lab` for requested roles. Honor the stricter of the operating environment, approved profile and current scope. Stop rather than invent capabilities. A fork needs new permission.

Use this only when explicitly authorized to run additional host turns. The person must understand the host's account, model quota, working directory, network access and tool permissions. Prefer the host's own goal or job mechanism where it can already continue. The driver needs a trusted command that accepts a prompt on standard input and exits after one turn. Run it from the project with the skill installed. Supply the actual `pt` command as described in the [programme guide](programme.md).

Example for a reviewed Codex project with 4 authorized fresh processes and an existing programme. The initial programme allocation still applies.

```sh
pt drive --turns 4 --scope "Use the supplied data only. No spending, network, sharing or extra workers." lab -- codex exec --ephemeral --sandbox workspace-write --skip-git-repo-check -
```

[Codex non-interactive mode](https://developers.openai.com/codex/noninteractive/) documents the host. The last flag permits a project outside Git. Only use a trusted folder. Preserve sandbox protections and check that local access suffices. Use host controls for hard spending, CPU and wall time limits. Never copy a host invocation or authority statement from a pack.

Each process receives the workspace location, operator scope and instructions for either an investigation or a review. It inspects the programme, takes one step and exits. The driver checks the saved assignments, decisions and permissions before starting another process. A missing or changed profile stops continuation. Older programmes also need explicit drive approval through `onboard`.

Use `pt weigh lab --turn --brief` for one read of the pending decision, private permissions and remaining resource limits. For review include `--evidence` to get the cited records together. It does not dispatch work. A fork has no permissions until the new owner chooses them. Read the relevant evidence and objections in full. Use individual guide sections as needed and `pt team lab` before delegation. Check `pt resume lab` for operational recovery.

Budget for the decision as well as the test. During a host turn, `driver.turns_after` is the maximum number of **additional processes** left in this launch. `units_left` counts **new assignments** across launches. A submission with zero turns left waits for a new session. A pending review can still use a turn with zero units left.

- If the programme has no paths, one turn may propose the first directions. Later additions, priority changes and reopened paths alone cannot keep the driver running.
- With no review pending, choose a test, `take` one unit and `submit` it for a fresh turn. A reservation consumes budget immediately. An interrupted assignment still costs a unit and stops the driver.
- If submissions await review, use `decide` on one pending unit. Review can continue after the last unit. For a direct assessment, use `--by` and `--review`. If a promising result still needs independent testing, you can record a `paused` decision with the specific check needed to reopen it. Promotion of a designed test to candidate requires a [separate challenge](challenge.md). If the requested decision requires an unavailable reviewer, use `pt halt lab` and leave it pending. Never invent a review.
- When no valuable work remains, settle outstanding units and record a reason to pause, stop or finish.

The CLI refuses a programme restart, permission changes or a release during a host turn. For concurrent path leads in one turn use normal orchestration directly.

## Optional controls for one launch

Set these options before the programme name. This example assumes explicit approval for two turns and a trusted synchronous local host.

```sh
pt drive --turns 2 --recover-submissions --token-budget 50000 \
  --scope "Local supplied data only. No spending, network, sharing or extra workers." \
  lab -- codex exec --ephemeral --sandbox workspace-write --skip-git-repo-check --json -
```

**Token budget.** The driver counts uncached input plus output from the host's final usage report. It records cache reads separately in the private receipt. During a metered turn, `driver.tokens_before` shows the allowance at launch. A turn can exceed that amount. The final receipt and `pt resume` show any excess in `tokens_over`. If the total reaches the threshold, the driver starts no further process. Missing, invalid or ambiguous usage stops a metered launch even after a successful submission. Cached tokens, tools and other services can still cost money.

**Continue an existing allocation.** After a stop, inspect `pt resume lab`. Check the latest `driver.turn`, `turns_left`, and for metered runs `tokens_left`. Resolve uncertain work first. If still authorized, repeat your original command replacing `--turns N` with `--resume TURN_ID`. Omit all token flags. The remaining balance and both minimums carry over. A waiting submission goes to review first.

Use the same working directory, programme location, host arguments, scope, recovery setting and profile. Check the actual host, environment and permissions yourself. The driver compares invocation details, programme state and both local receipts. It cannot detect changes inside an executable or a full rollback of local files. A newer turn, edited programme, old receipt without this information or unknown metered balance prevents reuse. A fresh `--turns` starts a new allocation and needs separate authority.

Use Codex `--json` with a single final `turn.completed` or [Claude Code](https://code.claude.com/docs/en/headless) `-p --output-format json` with a single final `result`. For [Claude usage](https://platform.claude.com/docs/en/agent-sdk/cost-tracking), cache writes count as new input. Keep host diagnostics on stderr. Only complete JSON events on individual lines up to 8 MiB are supported. The driver trusts the host's counters.

**Leave room for review.** With a token budget, add `--min-work-tokens N` to skip new assignments below N tokens. Estimate N from the cost of a test and its review in this project. Set `--min-review-tokens M` separately to leave a submission pending when fewer than M tokens remain. Without that option a review can start with any positive balance. For example, if previous reviews took about 55,000 tokens, a minimum of 60,000 would defer a review with 36,000 remaining. A minimum is a check before launch. A single process can still exceed the balance.

**Recover a submission.** By default a failed host stops the driver for inspection. With `--recover-submissions` a surviving driver can accept a nonzero exit after the worker saved one complete submission and its local process group exited. The driver retains the exit code and records reconciliation. If a turn and budget remain, the next process reviews that same unit. Recovery never repeats the assignment or grants extra turns.

Use this only with a trusted host that waits for every worker and calculation. A process group cannot account for detached or remote jobs. A halt, operator interrupt, changed permissions, unresolved assignment or failed review still requires inspection. A lost supervisor needs manual recovery too.

## Stop, inspect, recover

- `pt halt lab` requests a stop at the next host boundary and prevents new dispatch. It leaves the running process alone. A host may then exit successfully without new work. A failed exit or unreturned assignment still requires inspection. To interrupt now, use the host's stop control. The foreground process needs a live terminal or an independently authorized job owner to stay running.
- The driver stops after an unrecovered error, a no-op, an unreturned assignment or a changed budget. A separate lock and private turn receipts protect against duplicate drivers. If a running receipt outlives its lock, resume reports an uncertain turn. Failed and uncertain turns block programme and path changes and exports. Inspection remains available. Check the actual process, path notebooks, private logs, remote jobs and side effects before trying anything else.
- Use `pt weigh lab --turn` to locate each assigned unit under `recovery`. Inspect its worker, prediction, earlier objection, last notebook checkpoint and pending tests. A checkpoint can predate the unit. Page across assigned paths with `--offset` and `--limit`. Each entry shows up to ten fresh IDs and ten pending tests, with running attempts first. For the full record inspect `paths/ID/research.json` and `paths/ID/private/runs/TEST`.
- A true `study_locked` means a local writer or calculation held the notebook when checked. A false value cannot establish that the worker or any remote job has stopped. Confirm all are idle before using `pt reconcile lab --confirmed-idle "What happened and what remains"`. It checks the host, coordinator and assigned notebook locks again and resolves only the host turn. If the supervisor died, it recovers usage only from a complete, unambiguous host report. The reserved turn stays spent.
- Continue the existing unit with its original `--unit N` after inspecting effects. Never repeat an uncertain calculation. If the recorder died with a test still marked `running`, confirm the attempt ended, inspect its logs and use `pt --unit N conclude lab/paths/ID TEST interrupted "What was checked"`. For `ran`, inspect and interpret the saved output. For `planned`, check whether work took place elsewhere before proceeding. [Return or interrupt the unit](programme.md) before launching another host.
- `pt pause lab "Exact next step"` checkpoints a settled programme. `pt restart lab "Why resume"` reopens it without launching a process. A further drive always needs an explicit command. The driver never installs itself, schedules jobs or wakes a machine after reboot.

Console logs under private/turns can contain confidential material. Keep them private. Only share a reviewed export.
