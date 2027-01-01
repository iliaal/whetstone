# Whetstone

[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-Plugin-blue?logo=anthropic&logoColor=white)](https://code.claude.com/docs/en/plugins)
[![Version](https://img.shields.io/github/v/release/iliaal/whetstone)](https://github.com/iliaal/whetstone/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Follow @iliaa](https://img.shields.io/badge/Follow-@iliaa-000000?style=flat&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=iliaa)

![Whetstone](images/whetstone-hero.jpg)

A Claude Code plugin that makes AI coding agents follow engineering discipline. Plan before coding. Verify before claiming done. Find root cause before patching. Review before merge. Skills activate based on file type and task signals, not manual toggling.

Bundles agents, skills, workflow commands, and a skill distillery for PHP, Python, TypeScript, React, and infrastructure workflows.

## Who this is for

**Teams using Claude Code for real work.** You build with PHP, Python, TypeScript, or React and want the agent to plan before building, verify before shipping, and debug from evidence.

**Solo developers who want consistency.** Bash tasks receive guidance on strict mode and ShellCheck; Laravel tasks receive strict-type and thin-controller patterns. Skills guide the agent; only checks actually run can establish compliance.

**Anyone building with AI agents.** Includes skills for multi-agent orchestration, agent-native architecture design, and a distillery that mines session logs to measure skill injection, validates every component, and regression-tests trigger patterns.

## The problem

AI coding agents skip planning, claim "done" without verifying, patch symptoms over root causes, and forget what they learned when context resets. The output looks polished even when the process behind it is missing.

The long-form argument is at [AI Agents Don't Lack Capability. They Lack Process.](https://ilia.ws/blog/ai-agents-dont-lack-capability-they-lack-process). This plugin supplies that process as instructions and supporting tools.

## 🚀 Install

### Claude Code (recommended)

```bash
/plugin marketplace add https://github.com/iliaal/whetstone
/plugin install whetstone@iliaal-marketplace
/reload-plugins
```

### Standalone skills (any AI coding agent)

Individual skills work with Claude Code, Cursor, Codex, Gemini CLI, Copilot CLI, OpenCode, and [35+ other agents](https://agentskills.io) via the [ai-skills](https://github.com/iliaal/ai-skills) repo:

```bash
# All skills
npx skills add iliaal/ai-skills

# Single skill
npx skills add iliaal/ai-skills -s code-review

# Target a specific agent
npx skills add iliaal/ai-skills -a cursor
```

### Codex

Install Whetstone's portable skills and Context7 integration through the repository's native Codex marketplace:

```bash
git clone https://github.com/iliaal/whetstone
cd whetstone
bash scripts/install-codex-plugin.sh
```

Start a new Codex thread after installation or update. The native package includes Whetstone's cross-harness skills and Context7 MCP server. Claude-specific agents, slash commands, and hooks remain available only through the Claude Code plugin.

No shipped skill carries Claude's `disable-model-invocation` flag or its Codex twin, `allow_implicit_invocation: false` in `agents/openai.yaml`. Commands reach skills through explicit `Skill()` tool calls, which the harness treats as model invocation, so either flag makes that call fail. Trigger control lives in each skill's `description`. `scripts/test-codex-plugin.sh` asserts the set of flagged skills stays empty.

Normal Whetstone releases refresh the local Codex plugin before publication when `codex` is on `PATH`. For source edits between releases, use the wrapper that applies a temporary cachebuster, reinstalls, and restores the tracked release version:

```bash
bash scripts/refresh-codex-plugin.sh
```

The legacy converter remains available for OpenCode and other non-plugin targets.

When it converts or syncs MCP servers for Codex, a reference to an environment variable is written as the variable's name where Codex has a setting for it: an `env` entry that repeats a variable under its own name (`env_vars`), an `Authorization` header of `Bearer ${VAR}` (`bearer_token_env_var`), and a header that is only `${VAR}` (`env_http_headers`). If the variable is unset, Codex leaves the entry out, and it does not start a server whose bearer token is unset or empty. Other references are copied as text with a warning, including, for remote servers, credentials that Claude Code withholds from them, such as `NPM_TOKEN`.

In this checkout, Codex also discovers the 6 repository commands through `.agents/skills/`. Invoke them as `$release`, `$audit-plugin`, or `$write-skill`, with arguments after the name. Command wrappers read the maintained `.claude/commands/` sources. If an existing session has not refreshed its skill list, start a new Codex session. These repository workflows are separate from the distributed plugin skills.

### OpenCode

OpenCode reads skills from its per-project config. The converter translates the plugin's `SKILL.md` format into OpenCode's expected shape and writes output into the current project (override with `--output <dir>`).

Command-based `PreToolUse` and `PostToolUse` hooks use a bundled adapter. Hooks for OpenCode's `bash`, `read`, `write`, `edit`, `grep`, `glob`, `webfetch`, `websearch`, `skill`, `todowrite`, and `task` tools see the Claude Code tool name and argument names (`Write` with `file_path`), and matchers follow Claude Code's rules. Other tools, including MCP tools and the `apply_patch` tool that OpenCode gives some GPT models in place of `edit` and `write`, keep their OpenCode names, so an `Edit|Write` matcher does not cover them. Conversion skips `SubagentStart` with a warning because the adapter has no equivalent event; it also skips Whetstone's paired recorder so prompts are not queued without a consumer. Automatic per-task skill context is therefore available only in Claude Code; converted skills remain available to OpenCode. Other unsupported hook events and types cause conversion to fail.

An agent's `tools` and `disallowedTools` become OpenCode denials for `bash`, `read`, `edit`, `grep`, `glob`, `webfetch`, `websearch` and `task`, so a reviewer that lists only `Read, Grep, Glob, Bash` is not offered OpenCode's `edit` and `write` tools. Three limits do not carry over: OpenCode checks `Edit` and `Write` as one permission, so an agent that may use either gets both; MCP and other OpenCode tools stay available; and skills stay available unless `disallowedTools` names `Skill`. The converter writes only denials, so your own OpenCode permissions still apply to everything else.

MCP servers keep their environment references: `${VAR}` becomes OpenCode's `{env:VAR}`, which reads an unset variable as empty. An `env` entry that only repeats a variable under its own name is left out, because OpenCode passes its environment to local servers. Other references are copied as text with a warning: `${VAR:-default}`, the `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA` and `CLAUDE_PROJECT_DIR` variables, a variable whose value at conversion time contains a double quote, backslash or control character, and, for remote servers, credentials that Claude Code withholds from them, such as `NPM_TOKEN`.

Converted command hooks require Bash on PATH and retain any script-specific dependencies. The installed bundle includes its scripts and skill files, so it does not depend on the source checkout. Codex conversion also warns when skipping `SubagentStart`; it installs skills and prompts without executing Claude hooks.

```bash
bun run src/index.ts install ./plugins/whetstone --to opencode
```

Cleanup for OpenCode (and other targets) uses the same command:

```bash
bun run src/index.ts cleanup --target opencode
bun run src/index.ts cleanup --target kilocode
bun run src/index.ts cleanup --target agents
```

Use `cleanup --target opencode --output <dir>` for a custom installation. Default OpenCode cleanup checks the current project and legacy global locations. Cleanup backs up individually identified Whetstone artifacts and preserves unrelated or customized files; files whose ownership cannot be established require manual review.

### Additional targets (symlink-based)

For tools that read skills directly from `~/.agents/skills` or `~/.kilocode/skills`, `scripts/sync-to-tools.sh` symlinks the plugin's skill directory into each path so edits land immediately without re-conversion. It removes legacy Whetstone-owned links from `~/.codex/skills` and adds managed Codex exclusions for the same skills discovered through `~/.agents/skills`; the native plugin remains Codex's single source. Stale symlink cleanup only removes links whose resolved targets are inside the checkout's skills directory. If the checkout's skills source is missing or is not a directory, both sync and dry run stop before inspecting or changing local destinations.

```bash
bash scripts/sync-to-tools.sh              # symlink into shared non-Codex tool dirs
bash scripts/sync-to-tools.sh --dry-run    # preview changes
```

## 🔗 Works well with

- **[codesage](https://github.com/iliaal/codesage)** adds structural code intelligence (find symbols, references, dependencies, blast-radius analysis) as an MCP server. Whetstone supplies process guidance; CodeSage supplies codebase structure for applying it.
- **[ai-skills](https://github.com/iliaal/ai-skills)** is the read-only mirror of this plugin's skills for agents without native Whetstone plugin support.

## 🛠️ The workflow

The core workflow is to explore the problem, plan the solution, build it, and review it.

| Command | What it does |
|---------|-------------|
| `/ia-brainstorm` | Interviews you one question at a time to surface hidden requirements. Produces 2-3 named approaches with trade-offs. No code until a design doc is approved. |
| `/ia-plan` | Turns a brainstorm or feature idea into a file-based plan with atomic tasks, specific file paths, and phased delivery in vertical slices. |
| `/ia-work` | Executes a plan with task tracking, worktree isolation, and verification gates. Each task runs through build/test before marking complete. |
| `/ia-review` | Multi-agent code review: scope-drift detection, spec compliance, code quality, security, performance. Auto-escalates to deep mode on complex diffs. |

Each command also works on its own: `/ia-review` as a pre-merge check, `/ia-plan` for scoping.

![Without the plugin vs with the plugin](images/compound-before-after.png)

## ✨ Skills

Skills are instructions selected for the task. They guide procedures and identify anti-patterns; they are not runtime enforcement of the agent's decisions.

### Architecture & design

| Skill | Description |
|-------|------------|
| [ia-agent-native-architecture](plugins/whetstone/skills/ia-agent-native-architecture/SKILL.md) | Core principles, architecture review checklist, and 25 references covering 15 topics for systems where AI agents are primary actors: tool design, execution patterns, context injection, approval gates, audit trails. For designing agent systems or MCP tools. |
| [ia-frontend-design](plugins/whetstone/skills/ia-frontend-design/SKILL.md) | Requires a design philosophy statement before code, detects existing design systems to match, and bans AI design cliches (purple-to-blue gradients, Space Grotesk, three-card hero layouts). Calibrates output via variance, motion, and density parameters. For work where visual identity matters. |
| [ia-simplifying-code](plugins/whetstone/skills/ia-simplifying-code/SKILL.md) | Declutters code without changing behavior. Targets AI slop: redundant comments, unnecessary defensive checks, over-abstraction, verbose stdlib reimplementations. Applies changes in priority order and stops before touching public APIs. For cleanup after AI generation or accumulated complexity. |

### Language & framework

| Skill | Description |
|-------|------------|
| [ia-react-frontend](plugins/whetstone/skills/ia-react-frontend/SKILL.md) | The React failures that types and unit tests miss: a stored choice that outlives a refetch, late answers, two submissions at once, loading/failed/empty as three states, dates, cache keys, focus, and Server Actions as public endpoints. For React, Next.js, Tailwind classes, and locale files. |
| [ia-nodejs-backend](plugins/whetstone/skills/ia-nodejs-backend/SKILL.md) | The server failures a plain read misses: who may call an endpoint, outcomes that are unknown rather than failed, repeated requests, conditional writes, coercion, limits, and shutdown. For HTTP APIs, Lambda handlers, workers, Express, Fastify, Hono, NestJS, tRPC, or Bun. |
| [ia-python-services](plugins/whetstone/skills/ia-python-services/SKILL.md) | The Python failures a plain read misses: patterns and prompts against real input, results dropped after the first one, cleanup that throws, async cancellation, retries, and step order. For services, workers, CLIs, asyncio, FastAPI, parsers, and LLM pipelines. |
| [ia-php-laravel](plugins/whetstone/skills/ia-php-laravel/SKILL.md) | `declare(strict_types=1)` everywhere, PHPStan level 8+, fat models / thin controllers, Form Requests with `toDto()`, event-driven side effects. Prevents N+1 by disabling lazy loading in dev. Defaults to feature tests through the full HTTP stack. For Laravel codebases. |
| [ia-rust-systems](plugins/whetstone/skills/ia-rust-systems/SKILL.md) | The traps that compile and pass clippy: `unsafe` contracts, `Send`/`Sync` bounds, environment variables in edition 2024, eager arguments, blocking calls in async code. References for Tokio, axum services, CLIs, CI, and performance. For applications, services, and libraries. |
| [ia-c-systems](plugins/whetstone/skills/ia-c-systems/SKILL.md) | Repo conventions outrank the skill, so it defers on tabs, `goto cleanup`, and macros that return. Names the traps that survive a green sanitizer run, with separate references for memory safety, correctness, ABI, build proof, and PHP extension C. For C11 and later, native extensions, and systems code. |
| [ia-cpp-systems](plugins/whetstone/skills/ia-cpp-systems/SKILL.md) | Rule of zero by default and rule of five once a destructor appears, since a user-declared destructor silently suppresses moves. `unique_ptr` first and `shared_ptr` third. API rules that break callers when ignored: decide `explicit` at introduction, keep the narrow overload, delete rather than silently ignore. Separate references for ABI boundaries (exceptions must not cross `extern "C"`, PIMPL, visibility) and CMake tooling. For C++17 and later libraries and services. |
| [ia-pinescript](plugins/whetstone/skills/ia-pinescript/SKILL.md) | Pine Script v6 syntax traps, repainting checks, and platform limits. Distinguishes chart-bar confirmation from requested higher-timeframe values and live reload checks from historical `value[1]` indexing. For `.pine` indicators and strategies. |

### Infrastructure

| Skill | Description |
|-------|------------|
| [ia-postgresql](plugins/whetstone/skills/ia-postgresql/SKILL.md) | Data-migration rollback provenance, side-by-side rollout compatibility, and `BYTEA` for verbatim payloads. References cover FK indexes (with an unindexed-FK detection query), `EXPLAIN`/`EXPLAIN (ANALYZE, BUFFERS)`, RLS, concurrency, and partitioning. For schema design, query tuning, RLS, or partitioning. |
| [ia-terraform](plugins/whetstone/skills/ia-terraform/SKILL.md) | The failures that `validate` and a clean plan miss: values changed outside Terraform, replacements, apply order, colliding names, silent alarms, access, and secrets in state. Applies only a reviewed, approved, saved plan. For Terraform or OpenTofu. |
| [ia-linux-bash-scripting](plugins/whetstone/skills/ia-linux-bash-scripting/SKILL.md) | `set -Eeuo pipefail` as foundation, EXIT traps for cleanup, `printf` over `echo`, arrays over eval, `local` separated from assignment. Production templates for atomic writes, retry with backoff, and script locking. For any Bash script meant for production. |

### Testing & quality

| Skill | Description |
|-------|------------|
| [ia-writing-tests](plugins/whetstone/skills/ia-writing-tests/SKILL.md) | Writing tests and auditing existing ones with one question: which plausible wrong implementation would still pass? A table of inputs that hide a bug, rules for replacing dependencies, and what CI really enforces. Ships stdlib-only detector scripts for auditing a whole suite. |
| [ia-code-review](plugins/whetstone/skills/ia-code-review/SKILL.md) | Looks for the defects a change introduces: reads past the diff and asks of each changed rule, value, and call about second state, other writers, real input, half-done steps, access, and tests. Reports severity-ranked findings with a trigger and changes nothing. A deep multi-agent mode runs on request or through `/ia-review`. |
| [ia-receiving-code-review](plugins/whetstone/skills/ia-receiving-code-review/SKILL.md) | Treats each review comment as a claim to check in the code. Fixes what is right one at a time with a test, declines what is wrong with the line or caller that shows it, and replies to every comment. A comment authorizes nothing. |
| [ia-debugging](plugins/whetstone/skills/ia-debugging/SKILL.md) | Reproduces the reported failure, proves the cause with an observation that could have refuted it, fixes the cause, and looks for the same mistake elsewhere. A question about the cause gets a diagnosis, not an edit. Stops after 3 failed fixes. |
| [ia-verification-before-completion](plugins/whetstone/skills/ia-verification-before-completion/SKILL.md) | Claims only what a run after the last change has shown: the user's own entry point, executed counts instead of exit codes, a search after every "everywhere", and proof before a failure is called old. |
| [ia-planning](plugins/whetstone/skills/ia-planning/SKILL.md) | Writes the smallest plan that lets the work go right, using a durable plan (`docs/plans/` or `.plan/task_plan.md`) only for dependent phases or work that must survive a break. Verifies ticked items against code before resuming and pairs each phase with runnable outcomes and tests. |

### Content & workflow

| Skill | Description |
|-------|------------|
| [ia-brainstorming](plugins/whetstone/skills/ia-brainstorming/SKILL.md) | Explores what to build before coding. Grounds in existing code first, interviews to clarify open requirements, compares 2-3 alternatives only for open questions (skipping alternatives when the choice is settled), and produces either a short summary or a saved design doc in `docs/brainstorms/`. For vague requirements or multiple valid interpretations. |
| [ia-document-review](plugins/whetstone/skills/ia-document-review/SKILL.md) | Checks a plan, spec, or ADR against the code and against itself: false claims, contradictions, arithmetic, failure cases, and hidden decisions. Reports findings with a verdict and leaves decisions to the user. |
| [ia-writing](plugins/whetstone/skills/ia-writing/SKILL.md) | Three references and nothing else: PR and MR descriptions, changelogs and READMEs, and text that a model reads (prompts, tool descriptions, skill instructions). |
| [ia-git-worktree](plugins/whetstone/skills/ia-git-worktree/SKILL.md) | Creates and removes worktrees from a fresh base without touching the user's checkout, with rules for untrusted branches and for the stash, index, and refs that all worktrees share. Includes a manager script for several sessions in one repository. |

### AI & prompting

| Skill | Description |
|-------|------------|
| [ia-meta-prompting](plugins/whetstone/skills/ia-meta-prompting/SKILL.md) | Short commands that ask for one kind of scrutiny: `/verify` tests the claim and its premises, `/adversarial` argues the other side, `/edge` finds breaking inputs, `/confidence` separates observed from inferred and guessed. Used when you ask for it. |
| [ia-reflect](plugins/whetstone/skills/ia-reflect/SKILL.md) | Extracts reusable session lessons (most useful first) citing the moment in the record, its cost, and one concrete change—preferring read access or CI checks over new rules, and quoting wrong skill advice for edits. Asks before saving memory unless authorized or user-authored `remember:`. |

### Multi-agent orchestration

| Skill | Description |
|-------|------------|
| [ia-orchestrating-swarms](plugins/whetstone/skills/ia-orchestrating-swarms/SKILL.md) | Coordinates independent agents with explicit scope, file ownership, and verification assignments. Uses worktrees or a shared-tree workflow with exclusive writes and parent-owned integration. Defines worker recovery, independent review, and four status signals. |

## 🤖 Agents

Specialized subagents dispatched by the main agent or by workflow commands. Each runs in isolation with its own tools and context.

### Review

| Agent | Description |
|-------|------------|
| [ia-accessibility-tester](plugins/whetstone/agents/ia-accessibility-tester.md) | WCAG 2.1/2.2 audit across keyboard navigation, screen reader compatibility, contrast ratios, ARIA attributes, and form accessibility. For compliance checks before launch. |
| [ia-architecture-strategist](plugins/whetstone/agents/ia-architecture-strategist.md) | Evaluates architectural soundness, design pattern compliance, and structural consistency. For service additions, refactors, or codebase pattern audits. |
| [ia-cloud-architect](plugins/whetstone/agents/ia-cloud-architect.md) | Analyzes infrastructure against Well-Architected Framework principles: cost optimization, scalability, disaster recovery across AWS, Azure, and GCP. |
| [ia-code-simplicity-reviewer](plugins/whetstone/agents/ia-code-simplicity-reviewer.md) | Produces a simplification report (no code changes) identifying YAGNI violations and over-engineering. For post-implementation analysis. |
| [ia-database-guardian](plugins/whetstone/agents/ia-database-guardian.md) | Validates migration safety, referential constraints, and data integrity. For PRs touching migrations, backfills, or data transformations. |
| [ia-kieran-reviewer](plugins/whetstone/agents/ia-kieran-reviewer.md) | Opinionated Python and TypeScript review with a high bar for type safety, naming clarity, and modern patterns. |
| [ia-performance-oracle](plugins/whetstone/agents/ia-performance-oracle.md) | Identifies bottlenecks in algorithmic complexity, database queries, memory usage, and scalability limits. |
| [ia-security-sentinel](plugins/whetstone/agents/ia-security-sentinel.md) | Threat modeling and vulnerability scanning across authentication, input validation, secrets management, and OWASP categories. |
| [ia-spec-flow-analyzer](plugins/whetstone/agents/ia-spec-flow-analyzer.md) | Maps user flows through specifications to surface edge cases, missing clarifications, and completeness gaps before implementation. |

### Research

| Agent | Description |
|-------|------------|
| [ia-best-practices-researcher](plugins/whetstone/agents/ia-best-practices-researcher.md) | Gathers official framework docs, version-specific best practices, and industry standards for any technology. |
| [ia-git-history-analyzer](plugins/whetstone/agents/ia-git-history-analyzer.md) | Excavates git history to explain code evolution: traces commits, authors, and context around decisions. |
| [ia-repo-research-analyst](plugins/whetstone/agents/ia-repo-research-analyst.md) | Analyzes repository architecture, naming conventions, and implementation patterns. For onboarding or understanding project conventions. |

### Design

| Agent | Description |
|-------|------------|
| [ia-design-iterator](plugins/whetstone/agents/ia-design-iterator.md) | Iterative UI refinement through screenshot-analyze-improve cycles. For when initial design changes produce mediocre results. |
| [ia-figma-design-sync](plugins/whetstone/agents/ia-figma-design-sync.md) | Compares implemented UI against Figma designs, reports discrepancies, and optionally applies fixes. |

### Workflow

| Agent | Description |
|-------|------------|
| [ia-bug-reproduction-validator](plugins/whetstone/agents/ia-bug-reproduction-validator.md) | Reproduces bug reports and identifies root causes without applying fixes. Validates whether reports are genuine bugs before engineers invest. |
| [ia-deployment-verification-agent](plugins/whetstone/agents/ia-deployment-verification-agent.md) | Generates Go/No-Go deployment runbooks with SQL verification queries, rollback procedures, and monitoring plans for high-risk changes, including plans needed before final migration approval. |
| [ia-infrastructure-engineer](plugins/whetstone/agents/ia-infrastructure-engineer.md) | Full deployment-lifecycle coverage: CI/CD pipelines (blue-green, canary, rolling, feature flags), Docker and containerization, observability stacks (metrics/logs/traces), and incident management. Not for DB migration verification (use deployment-verification-agent). |
| [ia-pr-comment-resolver](plugins/whetstone/agents/ia-pr-comment-resolver.md) | Implements a single pre-triaged PR comment where the action is already agreed on. For mechanical fixes, not judgment calls. |

## ⚡ Commands

All commands carry the `ia-` prefix to avoid collisions with Claude Code built-ins and sibling plugins.

### Workflow commands

| Command | Description |
|---------|------------|
| `/ia-brainstorm` | Explore requirements and approaches through one-at-a-time interviews before planning. |
| `/ia-plan` | Turn feature ideas into file-based implementation plans with atomic tasks and vertical slices. |
| `/ia-work` | Execute plans with task tracking, worktree isolation, and verification gates. |
| `/ia-review` | Multi-agent code review: scope-drift detection, spec compliance, code quality, security, performance. |
| `/ia-document-release` | Post-ship documentation sync across README, ARCHITECTURE, CONTRIBUTING, and CHANGELOG. |

### Utility commands

| Command | Description |
|---------|------------|
| `/ia-lfg` | Full autonomous workflow: plan, build, review, ship. Use `--swarm` for parallel execution. |
| `/ia-verify` | Pre-PR verification pipeline: build, types, lint, tests, security scan, diff review. |
| `/ia-resolve-pr` | Batch-resolve PR review comments via cluster analysis and parallel agents. |
| `/ia-deepen-plan` | Enhance an existing plan with parallel research agents for each section. |
| `/ia-ideate` | Generate ranked improvement ideas by scanning the codebase, then divergent ideation and adversarial critique. |
| `/ia-setup` | Auto-detect project stack and configure which review agents run. |
| `/ia-adr` | Create Architecture Decision Records with format selection and lifecycle management. |
| `/ia-refine-prompt` | Rewrite a vague prompt into specification language against a six-element checklist, within 0.75x-1.5x of the original length. |
| `/ia-test-browser` | Run browser tests on pages affected by the current PR or branch. |
| `/ia-feature-video` | Record a video walkthrough of a feature and add it to the PR description. |
| `/ia-changelog` | Build changelogs from recent merges. |
| `/ia-reproduce-bug` | Reproduce bugs using logs and console output. |
| `/ia-report-bug` | Report a bug in the plugin. |
| `/ia-agent-native-audit` | Assess structural coverage and behavioral evidence for agent-native principles. |

## Design

Every token a skill spends is one the agent can't use on your code, so the skills are kept short:

- **Aim below 1K body tokens; 2K hard cap.** Generated and shipped skill validators use the same budget estimator (`cl100k_base`, or characters/4 when unavailable). Keep operative scope and verification rules inline; move detailed topic guidance to conditionally loaded `references/` files.
- **Front-loaded.** Critical rules come first because model attention drops off with length.
- **Actions, not explanations.** Tell the agent what to do, not what things are. Skip anything the model already knows.
- **Every "don't" has a "do instead."** Bare prohibitions leave the agent guessing. Alternatives give it a clear path.
- **Keyword-rich descriptions.** Only the description loads at startup. The agent uses it to decide whether to activate a skill, so it carries the phrases developers type. The body loads when the skill triggers.

## Distillery

The `distillery/` directory holds the plugin's maintenance tooling. It validates every component, regression-tests trigger patterns, mines session logs to see where skills fire and which references are opened, and runs tasks with and without a skill to see whether the skill helps.

```bash
python3 distillery/scripts/distiller.py harvest-sessions    # Mine session logs
python3 distillery/scripts/distiller.py analyze-misfires    # Find skills injected where they don't apply
python3 distillery/scripts/distiller.py validate-plugin     # Validate all plugin components
python3 distillery/scripts/distiller.py test-triggers       # Regression test trigger patterns
python3 distillery/scripts/distiller.py value-check <skill> # Compare answers with and without the skill
python3 distillery/scripts/distiller.py fact-check          # Prove the statements in new text
python3 distillery/scripts/distiller.py reference-use       # Find references no session opens
```

## Repository structure

```
whetstone/
├── plugins/whetstone/   # The plugin
│   ├── agents/                     # 18 specialized subagents
│   ├── commands/                   # 19 slash commands
│   ├── skills/                     # 28 skills
│   ├── hooks/                      # Skill injection into subagents
│   └── README.md                   # Full component reference
├── distillery/                     # Validation, trigger tests, value and fact checks, session mining
│   ├── scripts/                    # distiller.py + tests
│   └── tests/fixtures/             # Trigger fixtures and value-check tasks
├── scripts/                        # Repo maintenance
└── src/                            # Bun/TS CLI for OpenCode/Codex conversion
```

## Acknowledgements

Two projects informed the shape of this plugin:

- **[EveryInc/compound-engineering-plugin](https://github.com/EveryInc/compound-engineering-plugin)**: the original "compound engineering" framing (each unit of engineering work should make the next one easier), the brainstorm > plan > work > review > compound loop, and the multi-target install model for Codex / OpenCode / Copilot / Gemini / Kiro / Pi.
- **[ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills)**: curated catalog of Claude skills that served as early inspiration.

## License

MIT

---

[Follow @iliaa on X](https://x.com/iliaa) • [Blog](https://ilia.ws) • If this improved your AI workflow, ⭐ star it!
