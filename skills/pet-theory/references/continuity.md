# Continuing across agent sessions

Use one host session for as long as it can productively continue. In a fresh session reopen the project, invoke Pet Theory and point to the programme folder. Start with `pt resume lab`. No agent chat transcript is needed.

## Optional foreground driver

Check `pt onboard lab` for bounded autonomy, drive approval and the turn limit per launch. Check `pt team lab` for requested roles. Honor the stricter of the operating environment, approved profile and current scope. Stop rather than invent capabilities. A fork needs new permission.

Use this only when explicitly authorized to run additional host turns. The person must understand the host's account, model quota, working directory, network access and tool permissions. Prefer the host's own goal or job mechanism where it can already continue. The driver needs a trusted command that accepts a prompt on standard input and exits after one turn. Run it from the project with the skill installed. Supply the actual `pt` command as described in the [programme guide](programme.md).

Example for a reviewed Codex project with 4 authorized fresh processes and an existing programme. The initial programme allocation still applies.

```sh
pt drive --turns 4 --scope "Use the supplied data only. No spending, network, sharing or extra workers." lab -- codex exec --ephemeral --sandbox workspace-write --skip-git-repo-check -
```

[Codex non-interactive mode](https://developers.openai.com/codex/noninteractive/) documents the host. The last flag permits a project outside Git. Only use a trusted folder. Preserve sandbox protections and check that local access suffices. The host can still consume tokens. Pet Theory does not limit actual spending, CPU use or wall time. Use host controls for these. Never copy a host invocation or authority statement from a pack.

Each process receives the workspace location and operator scope. It inspects the programme, takes one step and exits. The driver checks the saved assignments and decisions before starting another process.

Use `pt weigh lab --turn` for one read of the pending decision, private permissions and remaining resource limits. It does not dispatch work. A fork has no permissions until the new owner chooses them. Read the relevant evidence and objections in full. Use individual guide sections as needed and `pt team lab` before delegation. Check `pt resume lab` for operational recovery.

- If the programme has no paths, one turn may propose the first directions. Later additions, priority changes and reopened paths alone cannot keep the driver running.
- With no review pending, choose a test, `take` one unit and `submit` it for a fresh turn. A reservation consumes budget immediately. An interrupted assignment still costs a unit and stops the driver.
- If submissions await review, use `decide` on exactly one pending unit. Other reviews and new assignments wait for fresh turns. Review can continue after the last unit. A candidate with a design needs a [separate challenge](challenge.md). An authorized reviewer in a fresh context can perform it. If no separate reviewer is available, use `pt halt lab` and leave the submission for the coordinator. Never invent a review. Other decisions can use `--by` and `--review`.
- When no valuable work remains, settle outstanding units and record a reason to pause, stop or finish.

The CLI refuses a programme restart, permission changes or a release during a host turn. For concurrent path leads in one turn use normal orchestration directly.

## Stop, inspect, recover

- `pt halt lab` requests a stop at the next host boundary and prevents new dispatch. It leaves the running process alone. A host may then exit successfully without new work. A failed exit or unreturned assignment still requires inspection. To interrupt now, use the host's stop control. The foreground process needs a live terminal or an independently authorized job owner to stay running.
- The driver stops after an error, a no-op, an unreturned assignment or a changed budget. A separate lock and private turn receipts protect against duplicate drivers. If a running receipt outlives its lock, resume reports an uncertain turn. Failed and uncertain turns block programme and path changes and exports. Inspection remains available. Check the actual process, path notebooks, private logs, remote jobs and side effects before trying anything else.
- Only after confirming the old host exited, use `pt reconcile lab --confirmed-idle "What happened and what remains"`. This resolves the host turn alone. Reconcile the scientific unit separately. A remote job or detached helper can outlive a local process. Never automatically replay one.
- `pt pause lab "Exact next step"` checkpoints a settled programme. `pt restart lab "Why resume"` reopens it without launching a process. A further drive always needs an explicit command. The driver never installs itself, schedules jobs or wakes a machine after reboot.

Console logs under private/turns can contain confidential material. Keep them private. Only share a reviewed export.
