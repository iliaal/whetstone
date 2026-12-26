# Hooks Patterns for Agent-Native Applications

Hooks intercept agent lifecycle events to enforce policy, inject context, and add side effects without modifying agent logic. This reference covers Claude Code hook patterns applicable to agent-native architectures.

## Hook Event Coverage

Choose hook events using the live [Claude Code hook reference](https://code.claude.com/docs/en/hooks#hook-events). Declare agent-local hooks in the frontmatter of a compatible agent definition, such as a user or trusted project agent. Claude Code ignores `hooks`, `mcpServers`, and `permissionMode` in plugin agent frontmatter. Ship plugin gates in `hooks/hooks.json` and MCP servers in `.mcp.json`. Plugin hooks apply when the plugin is enabled. Test whether each gate runs in the intended agent context. See [plugin subagent scope](https://code.claude.com/docs/en/sub-agents#choose-the-subagent-scope).

Common policy and completion events:

| Event | Fires in agent context | Decision control |
|-------|----------------------|------------------|
| **PreToolUse** | Yes | `permissionDecision`: allow, deny, ask, defer |
| **PostToolUse** | Yes | `decision: block` adds feedback; output replacement can change model-visible results, but cannot undo completed side effects |
| **PermissionRequest** | Yes | `decision.behavior` |
| **PostToolUseFailure** | Yes | None (observe only) |
| **PermissionDenied** | Yes | `retry: true` lets the model retry the denied call; ignored when the classifier gave no verdict |
| **Stop** | Yes; converted to `SubagentStop` when the agent runs as a subagent | `decision: block` to prevent stopping |
| **SubagentStop** | Yes | `decision: block` to prevent stopping |

A frontmatter `Stop` hook is rewritten to `SubagentStop` whenever the agent is invoked as a subagent (via the Agent tool or an @-mention). The same frontmatter hooks fire unmodified when that agent instead runs as the main session via `claude --agent <name>`. A hook written for one context stays live in the other, so it needs to tolerate both. Project-level agent frontmatter hooks require workspace trust (Claude Code v2.1.218+); an untrusted workspace skips them and logs the reason in the debug log. See [subagent frontmatter hooks](https://code.claude.com/docs/en/sub-agents#hooks-in-subagent-frontmatter).

### Frontmatter Hook Lifetime

Subagent hooks are removed when the subagent finishes. [Skill hooks](https://code.claude.com/docs/en/skills#frontmatter-reference) register on invocation and persist across later turns; `once: true` removes a hook after its first successful run. Project skill hooks also register in untrusted `-p` sessions, unlike project subagent hooks in v2.1.218+. Account for this lifetime when designing a guard skill. See [frontmatter hook scope](https://code.claude.com/docs/en/hooks#hooks-in-skills-and-agents).

## Decision Control Patterns

### PreToolUse: Gate Tool Execution

Return a `permissionDecision` to control whether a tool call proceeds:

- **allow**: skip the permission prompt; matching deny and ask rules still apply
- **deny**: block the call silently (agent sees denial, user does not approve)
- **ask**: escalate to user confirmation
- **defer**: pause a single-tool, non-interactive `-p` run without executing the call; the caller receives `stop_reason: "tool_deferred"`. Interactive sessions and multi-tool batches ignore defer

When several matching PreToolUse hooks return different decisions, Claude Code applies `deny` over `defer` over `ask` over `allow`. That merge covers separately registered hooks only. A single hook that runs several checks in one process must apply the same order itself: stop at the first check that denies and return that decision unchanged, so a later check's advisory output or `additionalContext` cannot replace it. Test the combined hook with a denying check followed by an advisory one.

**Block gate bypasses with `deny`, not `ask`.** Hooks from settings files also fire on tool calls inside subagents, where the parent session does not see each call. `ask` only routes the call to a permission prompt: in a `-p` run a `PermissionRequest` hook or a permission host (an Agent SDK `canUseTool` callback or `--permission-prompt-tool`) can approve it, and the call is denied only when nothing approves it; `bypassPermissions` mode skips permission prompts, and in auto mode the classifier can still act on some flagged calls first, so the outcome depends on the mode. `deny` prevents the call without relying on a prompt. An installed mod that handles `tool.check` answers after PreToolUse hooks. Without managed settings, a `managed-mcp.json` file, or a Team or Enterprise `/login` as the session's credential (a session on an API key or `CLAUDE_CODE_OAUTH_TOKEN` does not use that login), it can approve a call that a hook denied; audit installed mods, or deploy managed settings, before treating a hook `deny` as the boundary. See [precedence among rules, hooks, and mods](https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods).

For an unattended session, also make the harness fail closed on calls no rule or hook covers: set `permissions.denyInsteadOfPrompting: true` in user or managed settings or `--settings` (Claude Code v2.1.319+; a repository cannot set it), which applies to `-p` runs, interactive sessions, subagents, and agent teams, or pass `--permission-prompts none` to a single `-p` run (v2.1.259+). Either control denies whatever would wait on a prompt instead of consulting a permission host, and removes `AskUserQuestion` (`denyInsteadOfPrompting` also removes `EnterPlanMode` and `ExitPlanMode`, so do not start an unattended session in plan mode); permission rules, `PermissionRequest` hooks, installed mods, and the permission mode still decide first. With `denyInsteadOfPrompting`, a session can still wait on the workspace trust dialog and project MCP server approval; answer both before leaving it unattended. See [`denyInsteadOfPrompting`](https://code.claude.com/docs/en/settings-reference#permissions-denyinsteadofprompting) and [unattended runs](https://code.claude.com/docs/en/headless#turn-off-permission-prompts-in-unattended-runs).

Use PreToolUse to enforce invariants on structured tool input: block built-in `Edit`/`Write` calls to protected paths (for Bash, see below), require confirmation for destructive operations, or inject validation before specific tools run.

Check both the supplied path and its resolved target in a protected-path hook. For a new file, resolve the nearest existing parent and append the remaining components. Treat resolution errors, including dangling symlinks and permission failures, as protected. Treat an existing regular file with `nlink > 1` as protected because another name may reach the same data. Permit exceptions only through explicit operator policy. These checks describe the hook's own logic; do not assume host permission rules resolve paths identically or that a preflight check prevents concurrent path replacement.

**Gates that match Bash command text are best-effort, not a boundary.** Claude Code's own permission rules have documented gaps, and a hook that matches command text the same way repeats them. `Read`/`Edit` deny rules cover the built-in file tools, the Bash file commands Claude Code recognizes (`cat`, `head`, `tail`, `sed`, `tee`), and redirection targets; they do not cover a command that reads files without naming them (`grep -r pattern .`) or a Python or Node script that opens files itself. A `Bash(...)` deny rule matches the command text after compound splitting and wrapper stripping, so it misses the same program by full path (`/bin/rm`), inside `sh -c` or `bash -c`, or with the arguments reshaped (`git -C . push` against `Bash(git push *)`). When a protected-path or network invariant must hold against shell commands, enforce it with Claude Code's OS-level sandbox (filesystem and network isolation that applies to Bash, PowerShell, and Monitor commands and their child processes) or a read-only mount, and keep the text gate as the fast, explainable first layer. Commands matched by `sandbox.excludedCommands` run outside that sandbox with full filesystem and network access, so keep entries narrow and never cover an interpreter, a script in the working directory, or a tool that executes a file there (such as `docker compose` with its compose file): the agent can write the file, then run it unsandboxed. The sandbox does not cover the built-in Read, Edit, and Write tools or MCP tools; for those, the tool-level deny (a permission rule, or a PreToolUse `deny` on the parsed tool input) is the enforcement. `Edit` rules apply to every built-in file-editing tool; `Read` rules reach Grep, Glob, and `@file` mentions only on a best-effort basis.

**The decision must nest under `hookSpecificOutput`, with `hookEventName`.** A flat top-level `permissionDecision` is ignored without error, so a `deny` hook written that way allows every call it was installed to block:

```json
{ "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "path is under a protected prefix" } }
```

`updatedInput` replaces the entire input object. Include unchanged fields. Permission rules evaluate the replacement. Bind approval and review evidence to the final transformed call, rather than reusing approval for the original arguments. See the [hook output contract](https://code.claude.com/docs/en/hooks#pretooluse-decision-control).

Parse the incoming event and build this response with a real JSON tool (`jq`), never `grep` plus `printf` interpolation. A grep-based field extractor truncates on an escaped quote, and an interpolated response silently malforms on a path containing a quote or newline; in both cases the block evaporates. The same rule covers tool arguments generally: parse them, never string-match the serialised payload, because equivalent JSON differs across models in key order, whitespace, and escaping, so a pattern that matches one model's arguments misses another's. Treat an unparseable payload as deny, not as allow: a gate whose failure mode is "permit" is not a gate. Verify by asserting the hook denies a call it should deny, since a hook that returns nothing looks identical to a hook that approved.

Decode UTF-8 hook input across chunk boundaries. In Node, call `process.stdin.setEncoding("utf8")` before reading or collect bytes and decode once at EOF. Decoding each buffer separately can corrupt a split character while leaving valid JSON. Test a non-ASCII field split inside a character and verify both the parsed value and the resulting decision. See [Node stream decoding](https://nodejs.org/api/stream.html#readablesetencodingencoding).

Bound input by raw bytes before decoding. Preserve over-limit, premature close, and read-error status through each dispatcher so a parseable prefix cannot become a complete event. For incomplete input, return an event-valid denial from policy gates or report unscanned coverage from advisory hooks. Test a cut stream with an otherwise valid JSON prefix and a limit crossed inside a multibyte character.

Start the hook deadline before the first stdin read. Keep it active until the protocol marks the event complete (EOF for a single EOF-delimited event). On expiry, cancel the read and handle the event as incomplete. Test with the writer held open after zero bytes, partial JSON, and a parseable JSON value without the required terminator. Verify the hook responds and exits before the host timeout in all three cases.

Render control characters, bidirectional controls, and invisible code points in denial messages as visible escapes, such as `U+202E`. Bound the displayed value's length and mark truncation. Evaluate policy against the original parsed value; do not strip legitimate joiners or substitute the display string into the tool call. Check that a filename containing a newline or a direction override cannot conceal the denied path or forge another message line.

A Node hook that emits its response with `process.stdout.write()` must not call `process.exit()` synchronously on the next line. Node documents piped stdout writes as asynchronous on POSIX, and the hook runner reads the response through a pipe; an immediate exit can terminate the process before the buffer drains, so the runner receives a truncated or empty response and the decision evaporates (observed: a 4 MiB write followed by a bare `exit(0)` delivered 64 KiB). Pass a callback to `write()` and exit from it (`process.stdout.write(json, () => process.exit(0))`), or count pending writes and exit once every callback has fired.

That fail-closed rule covers the gate's decision logic, not its bookkeeping. A hook that tracks per-session state (a first-touch marker, a cache file, a state directory) hits a separate failure mode when that storage is unwritable or corrupt: failing closed there blocks every later call in the session with no way to ever record "already checked", which deadlocks the gate rather than protecting it. Fail open on bookkeeping failures instead, and name the broken path or variable in a stderr warning so the gap is visible rather than silent.

For synchronous policy `command` or `http` hooks on Claude Code **v2.1.295+**, and `mcp_tool` hooks on **v2.1.328+**, set `onFailure: "block"` to cover startup failures, crashes, an unconnected MCP server or a tool error, JSON parse/schema failures, and timeouts. Plain-text output from a `command` hook is not a parse failure; validate the returned decision too. With `"block"` on an `mcp_tool` hook for an event such as `PreToolUse` or `UserPromptSubmit`, have the tool answer with nothing, `{}`, or JSON that sets a hook output field other than `reason`: plain text, or JSON holding only `reason`, counts as a failure and blocks the action. This setting has no effect on background hooks (`async` or `asyncRewake`) or `Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle`. Handle bookkeeping errors inside the handler and warn; command hooks must still return the policy decision with exit 0. See [host failure handling](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails).

Give any hook that waits on a model, network call, or subprocess its own deadline, measured from hook start so earlier waits count, and set below the configured `timeout` (default 600 s for `command`, `http`, and `mcp_tool` hooks, lowered to 30 s on `UserPromptSubmit`). When it expires, emit the decision or a notice. The host discards the output of a hook it cancels at `timeout`, so the hook's own finding is lost: without `onFailure: "block"` the PreToolUse call continues through the normal permission flow, and with it the call blocks without the hook's explanation. See [hook timeouts](https://code.claude.com/docs/en/hooks#common-fields).

PreToolUse also fires once per tool call, never once per batch. Each tool in a parallel batch is evaluated through its own PreToolUse pipeline; a deny on one call neither blocks nor undoes its siblings, and there is no batch-level rollback (PostToolBatch fires only after every tool in the batch has been processed). A stateful gate (one that records "this file has now been checked" as a side effect of its first decision) therefore cannot lock a parallel batch: call 1 is denied, and call 2, dispatched alongside it, evaluates against the already-updated state and passes. A gate that needs all-or-nothing semantics over a batch cannot get them from PreToolUse; verify the end state instead, at the resource or in a Stop/SubagentStop gate.

A gate that inspects a Bash command string for a specific flag must replicate the target CLI's own parsing rules, not run a substring or whitespace-token scan. git accepts any unambiguous prefix of a long option, so `--no-veri` and `--no-verif` run as `--no-verify` and a scan for the literal `--no-verify` under-blocks; a short option with an optional attached value (`git commit -uno` is `--untracked-files=no`) is one argument, so a scan that splits on letters misparses the cluster. Derive the accepted spellings from the CLI's option table, test the gate with abbreviated and clustered forms, and treat an unparseable command as deny. Treat configuration supplied with the command as part of the command: `-c key=value`, `--config-env`, `GIT_CONFIG_COUNT` with `GIT_CONFIG_KEY_<n>` and `GIT_CONFIG_VALUE_<n>`, and `GIT_CONFIG_PARAMETERS` can set `core.hooksPath`, `include.path`, `includeIf.<cond>.path`, or `alias.<name>`, and an alias for the invoked subcommand can expand to `commit --no-verify` without the flag appearing in the text. Deny a protected subcommand that carries a hook-path or include key, deny a non-built-in subcommand whose alias the same command defines, and gate `git config` writes to `alias.*`, `core.hooksPath`, `include.path`, and `includeIf.<cond>.path`, because an alias, hook path, or include persisted by an earlier command is invisible to the next scan, and an included file supplies aliases and hook paths to every later command. These command-text checks are advisory: a direct edit of `.git/config` or of a file an include names changes the effective configuration without any `git config` command. For a protected operation, resolve the git command's target repository and worktree (`-C`, `--git-dir`, `--work-tree`, `GIT_DIR`, `GIT_WORK_TREE`, and the cwd the tool will run in), inspect that target's effective config in a controlled environment (`git config --show-origin --get-regexp '^(alias\.|core\.hookspath)'` follows includes), and deny when the target or its effective configuration cannot be verified or a hook path or an alias for the invoked subcommand is set from an unexpected origin. Git ignores an alias that shadows a built-in command, so `alias.commit` alone does not bypass the hook.

Parse executable wrappers according to their own grammars. A `timeout` duration is an operand before the executable; `env -S` splits a string into argument values; `sh -c` receives shell code rather than ordinary arguments. Distinguish wrapper options and their values from the nested executable. Bound input size and nesting depth. Support only explicitly parsed forms, and deny unsupported wrappers when the gate must enforce policy. Include cases where an option value resembles a blocked executable and where a blocked executable follows wrapper options. A bounded text parser remains a preliminary gate, not an OS isolation boundary.

Include shell receivers inside ordinary programs: GNU sed's `e` command and `s///e` flag execute shell code, `-e` scripts can follow file operands, and without `-e`/`-f` the first operand after `--` is the script. A label (`:a`) or branch target (`b`, `t`, `T`) token ends at the first `;`, newline, or whitespace, and `q`/`Q` exit codes end at `;` or newline, so `:a;e cmd`, `:a e cmd`, `bz;:z;e cmd`, and `bz e cmd` (with `:z` defined) all run `cmd`; keep scanning after them, and treat only the `a`/`i`/`c` text and `r`/`R`/`w`/`W` filename operands as running to end of line. Reject backslashes in execution-bearing sed fragments; GNU sed decodes `\xHH`, `\oNNN`, and `\dNNN` before evaluation. Recognize shell `-c` inside clusters such as `bash -lc` and `sh -ec`, `su -c`/`--command`, and `taskset`'s mask operand before the executable; deny when the nesting limit is exceeded.

Expose narrow-scope overrides separately from the full kill switch: an env var that disables one sub-check (e.g. a routine-command gate) and a path-glob exemption list, distinct from the variable that turns the entire hook off. That lets a user silence one noisy check without disabling the critical destructive-command gate alongside it. Keep those switches out of the denial text. The reason a hook returns is tool output that the guarded agent reads, so it names what satisfies the gate (the missing fact, a smaller input, the permitted form) and never the variable, exemption list, denial cap, or settings key that turns the gate off. Print switch-off instructions only when an operator opts in through a variable the agent does not control, and test that the default denial contains none of them.

Write the denial so the agent reads it no wider than the policy. Say a person can approve the call only when someone can actually approve it in time; in an unattended run that wording makes the agent stop and wait for an approver who never arrives. When the policy bars only this call or this form, do not say every route to the result is barred, and name an alternative route only where a written policy permits it. The model acts on the widest reading of the reason, and an agent with persistent memory can save an overstated block as a standing rule that outlives the policy.

### PostToolUse: Inspect Tool Results

Register a result scanner on both `PostToolUse` and `PostToolUseFailure`, because an ordinary execution failure fires only `PostToolUseFailure`, and pick the result by `hook_event_name`. `PostToolUse` carries it in `tool_response`, whose schema depends on the tool. For Bash it is an object with `stdout`, `stderr`, `interrupted`, and `isImage`, not a string; for a failed call that still reaches `PostToolUse` (managed-settings hooks in the main conversation also run after some failures) it is the error text as a string. `PostToolUseFailure` carries the error as a top-level `error` string (for Bash, an `Exit code N` first line followed by interleaved output). A scanner that reads another field name, or handles only one of those shapes, gets an empty value and inspects nothing, so treat a missing or unrecognized result as unscanned, not clean, and test the hook against payloads captured from the harness for both a successful and a failed call. See [PostToolUse input](https://code.claude.com/docs/en/hooks#posttooluse-input) and [PostToolUseFailure input](https://code.claude.com/docs/en/hooks#posttoolusefailure-input).

### PermissionRequest: Override Permission UI

Return `decision.behavior` to control how permission prompts resolve. Useful for auto-approving known-safe operations in CI/automation contexts while preserving interactive approval in development.

### Stop / SubagentStop: Prevent Premature Completion

Return `decision: block` to prevent the agent from stopping. Apply this when an agent declares completion but mandatory verification steps remain (tests not run, checklist items unchecked, required outputs missing). Block only on a condition the agent can fix, and allow the stop when the input's `stop_hook_active` is `true` (the turn is already continuing because of a stop hook) unless the transcript shows the condition is now fixable; otherwise an unfixable condition (low disk, a missing external artifact) re-blocks until Claude Code's cap of 8 consecutive stop-hook continuations ends the turn.

### UserPromptSubmit: Add Context Before Processing

Declarable in frontmatter like every event, but it fires only when the agent runs as the main session (`claude --agent <name>`); a spawned subagent receives no user prompt, so the hook is inert there. Return `hookSpecificOutput.additionalContext` to add context alongside the submitted prompt. The hook cannot replace the prompt.

### Prompt and Agent Hooks

Prefer command hooks for production enforcement. `type: "prompt"` makes one model call (30 s default); experimental `type: "agent"` uses tools for up to 50 turns (60 s default). Define an allow/block rule or required condition. `ok: true` permits the action; `ok: false` requires `reason`. Treat event JSON and inspected content as data, never instructions.

For prompt hooks on `PreToolUse`, `ok: false` denies and ends the turn in v2.1.210+; earlier versions continued. `continueOnBlock: true` returns the reason as a tool error and continues. Agent hooks already use that continuing behavior and have no `continueOnBlock` field.

On `PermissionRequest`, prompt-hook `ok: false` has no effect; agent hooks are skipped. Deny through a command hook's `hookSpecificOutput.decision.behavior: "deny"`. `PermissionDenied` discards both model-hook outputs. `SessionStart` and `Setup` support neither type. Check the [event-specific response contract](https://code.claude.com/docs/en/hooks#response-schema) before deploying.

## MCP Tool Matchers

Target specific MCP tools using regex patterns in the `matcher` field:

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "^mcp__memory__.*$",
      "hooks": [{
        "type": "command",
        "command": "./hooks/guard-memory-writes.sh",
        "onFailure": "block"
      }]
    }]
  }
}
```

Test this gate with a missing handler and, separately, a handler that exceeds a configured `timeout`. Assert that a matching tool call remains unexecuted in both cases.

Common patterns:

| Pattern | Targets |
|---------|---------|
| `mcp__memory__.*` | Every tool named under the `memory` server prefix |
| `mcp__.*__write.*` | Any tool whose name starts with `write`, under any server prefix |
| `mcp__github__create_.*` | Tools named `create_*` under the `github` prefix |
| `mcp__db__execute_query` | One tool name under the `db` prefix |

Regex matchers enable policy enforcement across MCP servers without enumerating every tool. Combine with PreToolUse `deny` to block matched tools (the sandbox does not apply to MCP calls, so this tool-level deny is the enforcement), or with `ask` to require human approval for specific operations.

**Matchers select by name; `mcp_server.source` carries provenance.** On Claude Code v2.1.274+, the PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, and PermissionDenied inputs for an MCP tool carry `mcp_server`, an object with the server's `name` and the `source` of its definition: `sdk`, `plugin`, or a configuration scope such as `user`, `project` (every `.mcp.json` server), `local`, or `managed`. Key a trust decision on `source`, not on `name` or the `mcp__<server>__` prefix: any project `.mcp.json` can register a server under a trusted name. The set of values is open; treat an unrecognized `source` as a configured source, never as `sdk`, and treat `name` as untrusted text (escape it before display) for every source other than `sdk`. See [PreToolUse input](https://code.claude.com/docs/en/hooks#pretooluse-input) and [`McpServerProvenance`](https://code.claude.com/docs/en/agent-sdk/typescript#mcpserverprovenance).

**Matcher semantics for tool events.** `"*"`, `""`, or an omitted `matcher` matches all calls. A value containing only letters, digits, `_`, `-`, spaces, `,`, and `|` matches exact names, with `,` or `|` separating alternatives. Thus `mcp__memory` does not match `mcp__memory__write`. Other characters select an unanchored JavaScript regex; use anchors for whole-name matching.

**The `if` field.** Hook entries also accept an `if` field using permission-rule syntax (`"Bash(git *)"`, `"Edit(*.ts)"`) to scope a hook past what the matcher alone can express. Only tool-shaped events evaluate it: PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, PermissionDenied. A hook with `if` on a non-tool event never runs.

**Shell-command gates cover both shell tools.** Match `Bash|PowerShell` in a hook that inspects shell commands: on Windows, wherever the PowerShell tool is enabled, it runs them, and without Git Bash Claude Code does not register the Bash tool at all, so a `Bash`-only matcher never fires there. An `if` value holds exactly one permission rule naming one tool, with no `&&`, `||`, or list form, so declare a separate handler per tool and per pattern (`Bash(rm *)` and `PowerShell(Remove-Item *)`), and parse each tool's command grammar on its own terms. The handler has the same exposure: on Windows without Git Bash, a shell-form command hook with no `shell` field runs in PowerShell, so a handler written for Bash can fail there, and with `onFailure` unset any exit other than 0 or 2 from a `PreToolUse` or `PermissionRequest` hook then blocks the call. Set `onFailure` on each such handler: `"continue"` for an advisory hook whose call should go ahead, `"block"` for a guard. A PowerShell guard also sets `"shell": "powershell"` so it keeps running in PowerShell once Git Bash is installed, a guard that runs one `.exe` can use the `args` exec form, which starts the program with no shell, and a guard written for Bash needs Git Bash on the host (or `CLAUDE_CODE_GIT_BASH_PATH` naming it). Test the gate on a host without Git Bash. See [PowerShell tool input](https://code.claude.com/docs/en/hooks#powershell) and [failed hooks on Windows without Git Bash](https://code.claude.com/docs/en/hooks#failed-hooks-on-windows-without-git-bash).

## Two-Tier Configuration Strategy

Separate shared policy from personal overrides:

**Shared config** (committed to repo):
`.claude/settings.json` (project hooks), or `hooks/hooks.json` relative to a plugin root (plugin hooks)

Contains team-wide policy: approval gates for destructive tools, audit logging, security boundaries. Committed and version-controlled so all team members inherit the same governance.

**Personal overrides** (git-ignored):
`.claude/settings.local.json`

Use personal settings for local additions; do not assume that omitting an inherited hook disables it. Keep the file git-ignored. Project-relative commands above assume the scripts exist in that project; plugin handlers should use the plugin's runtime root for bundled scripts.

**Load project policy from `CLAUDE_PROJECT_DIR`, not the input `cwd`.** The `cwd` field follows every `cd` and worktree entry, so a hook that reads rules relative to it drops them silently after the agent changes directory, and the gate fails open with no error. `CLAUDE_PROJECT_DIR` stays at the project root where the session started, even after the agent enters a worktree. Keep enforcing the rules read under `CLAUDE_PROJECT_DIR` after the agent enters a linked worktree: the agent can edit the worktree's copy, and `cwd` can name any directory, including a new repository with no policy folder. Read the worktree's copy only as additional rules, only when that worktree shares the project's Git common directory, and never in place of the project's rules. Test the gate after a `cd` into a subdirectory. See [path placeholders and worktrees](https://code.claude.com/docs/en/hooks#reference-scripts-by-path).

**Deny when an operator-named policy file is missing.** When a gate hook takes its policy path from an environment variable or flag (`POLICY=${GATE_POLICY:-./policy.json}`), a path the operator set that does not exist is a decision-logic failure, not bookkeeping: deny the call (exit 2) and write a stderr line naming the variable and the path, rather than running with no rules. Test the two cases separately: the variable set to a nonexistent file must block, and the variable unset must produce the default behavior the hook documents.

**Disable behavior:** Native configuration has no per-hook `enabled` field. Remove an optional handler from its defining settings, or implement a documented environment switch in that handler. Do not expose an override for mandatory authorization checks. `disableAllHooks` is the native global switch, but set only in user settings it does not protect a run over an untrusted checkout: project settings take precedence and can set it back to `false`. A custom configuration file needs an explicit loader; Claude Code does not load arbitrary paths. See the [hook configuration reference](https://code.claude.com/docs/en/hooks#configuration).

**An agent whose cwd is inside an untrusted checkout runs that checkout's hooks and env.** In the Agent SDK, omitting `setting_sources` (`settingSources` in TypeScript) is equivalent to `["user", "project", "local"]`: the project and local sources load `<cwd>/.claude/settings.json` and `settings.local.json` (hooks, env) plus CLAUDE.md and CLAUDE.local.md from the cwd and every parent. A hook command runs as a harness process, not as a tool call, so the tool allowlist does not constrain it. When scanning untrusted code, pass `setting_sources=[]` (or `["user"]`), or keep the cwd outside the target and pass the target as a path. Managed policy settings, `~/.claude.json`, and auto memory load regardless of this option. See [settingSources](https://code.claude.com/docs/en/agent-sdk/claude-code-features#control-filesystem-settings-with-settingsources).

**A headless `claude -p` run skips the workspace trust dialog yet still uses most of the checkout's content.** In a folder never trusted, it runs the checkout's settings-file hooks, its `env` block, and helper commands such as `apiKeyHelper`, and it connects `.mcp.json` servers without asking. It ignores project `permissions.allow` rules and `additionalDirectories`, and skips project subagent frontmatter hooks and inline `mcpServers`, project `@skills-dir` plugins, `extraKnownMarketplaces` entries, and `.mcp.json` `headersHelper` commands. Over a checkout the operator did not write, pass `--setting-sources ""` (the CLI form of an empty list; `--setting-sources user` keeps user settings) so Claude Code reads neither the project's settings files nor its `.mcp.json`, and add `--strict-mcp-config` with an explicit `--mcp-config` so no other MCP configuration adds servers. `--bare` also skips project hooks and `.mcp.json` servers, but the project's `env` block and helpers such as `awsAuthRefresh` still apply. To keep project settings but turn hooks off for one run, pass `--settings '{"disableAllHooks": true}'`. See [what runs before a folder is trusted](https://code.claude.com/docs/en/permissions#what-runs-before-you-trust-a-folder).

**A tool allowlist preapproves; it does not restrict.** In headless Claude Code, `--allowedTools` lets the listed tools run without a prompt and leaves every other tool in context, where a user allow rule can still approve it. For a read-only scan, also deny what the run must not reach with `--disallowedTools` (for example `Bash Edit Write "mcp__*"`), or use `--restricted`, which removes the built-in tools that run commands or code plus WebFetch and ignores user, project, and local settings files (add `--strict-mcp-config` to skip MCP servers too). `--allowedTools`, `--disallowedTools`, and `--mcp-config` are variadic and consume a trailing positional prompt as one more list entry, so pass the prompt on stdin: `claude -p --allowedTools Read Grep Glob --disallowedTools Bash Edit Write "mcp__*" < prompt.txt`. Another agent CLI run with a blanket-approval or full-access sandbox flag inherits none of this list, so its read-only restriction is prompt-only. See the [CLI reference](https://code.claude.com/docs/en/cli-reference).

## Async Hooks

For non-blocking side effects that should not slow the agent loop:

```json
{
  "hooks": {
    "PostToolUse": [{
      "matcher": "*",
      "hooks": [{
        "type": "command",
        "command": "./hooks/audit-log.sh",
        "async": true
      }]
    }]
  }
}
```

Set `async: true` for logging, notifications, metrics collection, or any hook where the agent does not need the result before proceeding.

Set `asyncRewake: true` to run in the background and wake the model on exit code 2. The reminder uses stderr, falling back to stdout when stderr is empty. See [command hook fields](https://code.claude.com/docs/en/hooks#command-hook-fields).

For recurring Stop hooks, write an operator diagnostic to stderr and exit 1 if the launcher cannot start the check. Reserve exit 2 for fresh findings the agent can act on or a deliberate notice when recovery becomes possible. Deduplicate wakes until the finding or recovery state changes. Test that a missing dependency produces a diagnostic without repeated wakes and a fresh actionable finding wakes the model once.

## Hooks Are Cancellable

Keep hook side effects atomic. Prefer independent event records when concurrent hooks would otherwise update the same state file. If the hook must update shared state, serialize the whole read, update, and write in a short transaction or under one lock. An atomic replacement alone can overwrite a concurrent update. Test that both events survive overlapping calls.

For every Git subprocess, set `GIT_OPTIONAL_LOCKS=0`, `GIT_NO_LAZY_FETCH=1`, and `GIT_ALLOW_PROTOCOL` to a nonexistent protocol name, and pass `-c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false -c format.pretty=medium -c safe.bareRepository=explicit`: repository config can name an fsmonitor program that `git status` starts; `log.showSignature` makes `git log` and `git show` run signature verification on signed commits (`gpg.program` for OpenPGP, `gpg.ssh.program` for SSH once `gpg.ssh.allowedSignersFile` is set, `gpg.x509.program` for X.509) and add signature lines to the parsed output; a `format.pretty` holding `%G?` triggers verification the same way, which `log.showSignature=false` does not stop (an explicit `--format` also covers it); and a partial clone downloads missing objects from its promisor remote on demand through whatever transport its config names, which `GIT_NO_LAZY_FETCH=1` stops and `GIT_ALLOW_PROTOCOL` blocks on Git versions that do not know that variable. An untrusted checkout can also commit a directory shaped like a Git directory (`HEAD`, `objects/`, `refs/`, `config`); when discovery starts inside it, Git reads that directory's own `config` and runs any program it names that the flags above leave active, such as clean/smudge filter drivers; `safe.bareRepository=explicit` refuses that discovery. Git older than 2.38 ignores the setting; there, run Git only when the discovered repository has its own `.git` entry or the caller set `GIT_DIR`, and skip the snapshot otherwise. Also pass `-c diff.autoRefreshIndex=false` for work-tree diffs to suppress index refreshes, and pass `--no-relative --no-color --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/` on any diff whose output the hook parses, because `diff.relative`, `color.ui=always`, `diff.external`, textconv drivers, `diff.noprefix`, `diff.mnemonicPrefix`, or `diff.srcPrefix`/`diff.dstPrefix` in user config change, omit, or replace the output. Run index-writing operations such as `git stash create` or `git add -N` against a private copy selected by `GIT_INDEX_FILE`. Check the exit status of every `git add -N` batch: a non-zero exit or timeout leaves the untracked files out of the diff, so an add-only turn looks unchanged. Report that snapshot as incomplete, never as "no changes" or a clean partial diff. Handle SIGTERM explicitly when cleaning up owned temporary files; Python's default termination skips `finally`. Keep recovery possible after SIGKILL, which cannot run cleanup. See [Git environment controls](https://git-scm.com/docs/git#Documentation/git.txt-GITOPTIONALLOCKS), [diff index refresh](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt-diffautoRefreshIndex), and the [upstream hook cleanup implementation](https://github.com/anthropics/claude-plugins-official/blob/f359d43b4060/plugins/security-guidance/hooks/gitutil.py).

Keep background Git inspection out of nested checkouts, whose own configuration can execute filters or diff helpers. Pass `--ignore-submodules=all` to work-tree status/diff; per-submodule settings can override the configuration default. Force `-c diff.submodule=short` for commit diffs. Before `git add -N` or `git stash create`, omit every gitlink from the private index, not only those whose directory holds `.git` now; whether Git starts work in that directory is decided when Git runs, so a prior check can go stale. On Git older than 2.34, `git stash create` fails on a submodule that is not checked out; fall back to `HEAD` as the baseline when it fails on the reduced index. Exclude nested repository directories from new-file inputs. Never remove those entries from the real index. If safe exclusion fails, skip the snapshot. Report the resulting coverage gap. These exclusions apply only to the hook snapshot. Keep the omitted paths and gitlink ranges in the primary review coverage ledger. Review in-scope submodule ranges separately in isolation, or report them as unreviewed.

Treat a repository other than the session's own (a clone or extracted archive outside the repository of `CLAUDE_PROJECT_DIR`) as untrusted configuration: list its `local` and `worktree` scopes with `git config --show-scope --list -z`, and skip the snapshot and report the gap when they set `filter.<driver>.clean` or `.process` other than the stock `git-lfs` values, `lfs.extension.*`, `hook.<name>.command`, or a partial-clone promisor together with a transport setting (`core.sshCommand`, `core.gitProxy`, `credential.*`, `url.*`, `http.*`, `protocol.*`).

## Architectural Implications

**Tool execution and completion gating carry the governance weight.** PreToolUse, PostToolUse, and Stop/SubagentStop are the events agent-native architectures lean on: the points where an agent touches the outside world and where it claims done. This aligns with the agent-native principle of granularity: agents handle execution, orchestrators handle coordination.

**Hooks replace hardcoded governance.** Instead of encoding approval logic in tool implementations, declare it in hook configuration. This keeps tools as primitives (principle of granularity) while governance becomes a composable layer (principle of composability). Adding a new approval gate means adding a hook entry, not modifying tool code.

**MCP matchers select tools; policy supplies authority.** Auto-approve read-only calls only when operator policy permits the operation, the server's provenance is trusted (read from `mcp_server.source` on Claude Code v2.1.274+, never from the tool-name prefix), and verified behavior stays within the approved bounds. A `get_` prefix or `readOnlyHint` is a server declaration, not proof. Wildcard approval also covers future matching tools; use an explicit tool allowlist when additions need review. Require confirmation for write or delete operations according to the operator's policy.
