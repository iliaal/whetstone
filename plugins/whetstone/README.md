# Whetstone

AI-powered development tools that get smarter with every use. Make each unit of engineering work easier than the last.

## Components

| Component | Count |
|-----------|-------|
| Agents | 18 |
| Commands | 19 |
| Skills | 29 |
| Hooks | 4 |
| MCP Servers | 1 |

## Agents

All agent files live flat under `agents/`. Categories below are editorial: grouped by purpose for easier discovery, not by filesystem layout.

### Review (9)

| Agent | Description |
|-------|-------------|
| [`ia-accessibility-tester`](agents/ia-accessibility-tester.md) | WCAG 2.1/2.2 accessibility audit: keyboard, screen reader, contrast, ARIA, forms |
| [`ia-architecture-strategist`](agents/ia-architecture-strategist.md) | Architecture, design patterns, naming conventions, and structural integrity |
| [`ia-cloud-architect`](agents/ia-cloud-architect.md) | Cloud infrastructure review, cost optimization, DR, migration strategies |
| [`ia-code-simplicity-reviewer`](agents/ia-code-simplicity-reviewer.md) | Final pass for simplicity and minimalism |
| [`ia-database-guardian`](agents/ia-database-guardian.md) | Database schema, constraints, and migration code validation |
| [`ia-kieran-reviewer`](agents/ia-kieran-reviewer.md) | Python and TypeScript code review with strict conventions |
| [`ia-performance-oracle`](agents/ia-performance-oracle.md) | Performance analysis and optimization |
| [`ia-security-sentinel`](agents/ia-security-sentinel.md) | Security audits and vulnerability assessments |
| [`ia-spec-flow-analyzer`](agents/ia-spec-flow-analyzer.md) | Analyze user flows and identify gaps in specifications |

### Research (3)

| Agent | Description |
|-------|-------------|
| [`ia-best-practices-researcher`](agents/ia-best-practices-researcher.md) | Best practices, framework docs, and implementation patterns |
| [`ia-git-history-analyzer`](agents/ia-git-history-analyzer.md) | Analyze git history and code evolution |
| [`ia-repo-research-analyst`](agents/ia-repo-research-analyst.md) | Research repository structure and conventions |

### Design (2)

| Agent | Description |
|-------|-------------|
| [`ia-design-iterator`](agents/ia-design-iterator.md) | Iteratively refine UI through systematic design iterations |
| [`ia-figma-design-sync`](agents/ia-figma-design-sync.md) | Compare UI against Figma designs, report discrepancies, and optionally implement fixes |

### Workflow (4)

| Agent | Description |
|-------|-------------|
| [`ia-bug-reproduction-validator`](agents/ia-bug-reproduction-validator.md) | Systematically reproduce and validate bug reports |
| [`ia-deployment-verification-agent`](agents/ia-deployment-verification-agent.md) | Create Go/No-Go deployment checklists for risky data changes |
| [`ia-infrastructure-engineer`](agents/ia-infrastructure-engineer.md) | CI/CD pipelines, Docker containerization, observability, and incident management |
| [`ia-pr-comment-resolver`](agents/ia-pr-comment-resolver.md) | Address PR comments and implement fixes |

## Commands

### Workflow Commands

All workflow commands use the `ia-` prefix to avoid collisions with built-in commands:

| Command | Description |
|---------|-------------|
| `/ia-brainstorm` | Explore requirements and approaches before planning |
| `/ia-plan` | Create implementation plans |
| `/ia-review` | Run multi-agent code reviews |
| `/ia-work` | Execute work items systematically |
| `/ia-document-release` | Post-ship documentation sync across README/ARCHITECTURE/CONTRIBUTING/CHANGELOG |

### Utility Commands

| Command | Description |
|---------|-------------|
| `/ia-lfg` | Full autonomous engineering workflow (plan, build, review, ship). Use `--swarm` for parallel execution |
| `/ia-agent-native-audit` | Assess structural coverage and behavioral evidence for agent-native principles |
| `/ia-deepen-plan` | Enhance plans with parallel research agents for each section |
| `/ia-changelog` | Create engaging changelogs for recent merges |
| `/ia-report-bug` | Report a bug in the plugin |
| `/ia-reproduce-bug` | Reproduce bugs using logs and console |
| `/ia-setup` | Configure which review agents run for your project (auto-detects stack) |
| `/ia-test-browser` | Run browser tests on PR-affected pages |
| `/ia-feature-video` | Record video walkthroughs and add to PR description |
| `/ia-adr` | Create Architecture Decision Records with format selection and lifecycle management |
| `/ia-refine-prompt` | Transform vague prompts into precise instructions |
| `/ia-ideate` | Generate ranked improvement ideas by scanning the codebase |
| `/ia-resolve-pr` | Batch-resolve PR review comments via parallel subagents |
| `/ia-verify` | Pre-PR verification pipeline (build, types, lint, tests, security) |

## Skills

### Architecture & Design

| Skill | Description |
|-------|-------------|
| [`ia-agent-native-architecture`](skills/ia-agent-native-architecture/SKILL.md) | Build AI agents using prompt-native architecture |
| [`ia-frontend-design`](skills/ia-frontend-design/SKILL.md) | Create production-grade frontend interfaces |
| [`ia-react-frontend`](skills/ia-react-frontend/SKILL.md) | React, TypeScript, Next.js patterns, Vitest/RTL testing |
| [`ia-simplifying-code`](skills/ia-simplifying-code/SKILL.md) | Simplify, polish, and declutter code |

### Language & Framework

| Skill | Description |
|-------|-------------|
| [`ia-c-systems`](skills/ia-c-systems/SKILL.md) | C11+ systems code, memory safety, sanitizers, native extensions |
| [`ia-cpp-systems`](skills/ia-cpp-systems/SKILL.md) | C++17+ RAII and ownership, API/ABI boundaries, CMake tooling |
| [`ia-nodejs-backend`](skills/ia-nodejs-backend/SKILL.md) | Node.js backend patterns: Express/Fastify, TypeScript, validation |
| [`ia-php-laravel`](skills/ia-php-laravel/SKILL.md) | Modern PHP 8.4 and Laravel patterns, PHPUnit testing |
| [`ia-python-services`](skills/ia-python-services/SKILL.md) | Python CLI tools, async parallelism, FastAPI services |
| [`ia-rust-systems`](skills/ia-rust-systems/SKILL.md) | Rust CLI tools, axum services, async concurrency, and Cargo workspaces |
| [`ia-terraform`](skills/ia-terraform/SKILL.md) | Terraform/OpenTofu configuration, modules, testing, state |
| [`ia-postgresql`](skills/ia-postgresql/SKILL.md) | PostgreSQL schema design, query optimization, indexing |
| [`ia-pinescript`](skills/ia-pinescript/SKILL.md) | Pine Script v6 patterns for TradingView |
| [`ia-linux-bash-scripting`](skills/ia-linux-bash-scripting/SKILL.md) | Defensive Bash scripting for Linux |

### Testing

| Skill | Description |
|-------|-------------|
| [`ia-writing-tests`](skills/ia-writing-tests/SKILL.md) | Generic test discipline: quality, anti-patterns, rationalization resistance |
| [`ia-test-audit`](skills/ia-test-audit/SKILL.md) | Audit whether existing tests catch regressions in the behavior they claim to protect |

### Code Quality & Review

| Skill | Description |
|-------|-------------|
| [`ia-code-review`](skills/ia-code-review/SKILL.md) | Two-stage code reviews with severity-ranked findings |
| [`ia-receiving-code-review`](skills/ia-receiving-code-review/SKILL.md) | Process review feedback critically: verify, push back, no blind agreement |
| [`ia-debugging`](skills/ia-debugging/SKILL.md) | Systematic root-cause debugging with anti-rationalization patterns |
| [`ia-verification-before-completion`](skills/ia-verification-before-completion/SKILL.md) | Fresh verification evidence before any completion claim |
| [`ia-planning`](skills/ia-planning/SKILL.md) | Software implementation planning with file persistence |

### Content & Workflow

| Skill | Description |
|-------|-------------|
| [`ia-brainstorming`](skills/ia-brainstorming/SKILL.md) | Explore requirements and approaches through dialogue |
| [`ia-document-review`](skills/ia-document-review/SKILL.md) | Improve documents through structured self-review |
| [`ia-git-worktree`](skills/ia-git-worktree/SKILL.md) | Manage Git worktrees for parallel development |
| [`ia-md-docs`](skills/ia-md-docs/SKILL.md) | Manages project documentation: AGENTS.md, README.md |
| [`ia-writing`](skills/ia-writing/SKILL.md) | Prose editing, rewriting, and humanizing text |

### AI & Prompting

| Skill | Description |
|-------|-------------|
| [`ia-meta-prompting`](skills/ia-meta-prompting/SKILL.md) | Enhanced reasoning patterns via slash commands |
| [`ia-reflect`](skills/ia-reflect/SKILL.md) | Session retrospective and skill audit |

### Multi-Agent Orchestration

| Skill | Description |
|-------|-------------|
| [`ia-orchestrating-swarms`](skills/ia-orchestrating-swarms/SKILL.md) | Multi-agent swarm orchestration |


## Hooks

| Hook | Event | Description |
|------|-------|-------------|
| `inject-skills` | PreToolUse (Task or Agent) | Briefly records the subagent prompt and its matching skill names in a private local queue; emits no output |
| `subagent-start` | SubagentStart | Claims the queued task and adds matching skill paths to the subagent's starting context |
| `discard-subagent` | PostToolUseFailure or PermissionDenied (Task or Agent) | Removes any unclaimed record for the exact session and tool-call ID |

Before a Task or Agent call, `inject-skills.sh` matches the prompt against `skill-patterns.sh` (through `skill-matcher.sh`) and records the prompt, agent type, and matched skill names without changing the tool input or deciding permissions. When the subagent starts, `subagent-start.sh` claims the queued task for that session and agent type, and `match-skills.sh` suggests the recorded `SKILL.md` paths; a record without stored matches is matched at start instead. The recipient must check these suggestions, including Jev suggestions, against its actual task before following them.

The hooks use `subagent-queue.sh` to keep prompts briefly in `${TMPDIR:-/tmp}/whetstone-subagent-queue-<uid>/<session_id>/`. Directories have mode `0700` and files have mode `0600`. Each hook run removes prompt records older than 15 minutes, including those from abandoned sessions. Without another run, expired records remain until the next run or system temp cleanup. Each session holds at most 64 queued tasks, dropping the oldest when full. The hooks log prompts only in the queue. When `SubagentStart` supplies an agent ID, the queue records that ID without prompt text so a repeated start cannot claim a later task. These IDs survive prompt expiry and remain until cleanup removes the session directory.

Whetstone's namespaced and bare agent names compare equally. SubagentStart supplies no tool-call ID or prompt, so when more than one task of the same agent type is queued for a session, each agent's first start receives the union of the group's matched skills. Each recipient checks the suggestions against its own task. The group's records stay until its last pending record is claimed. `discard-subagent.sh` removes unclaimed records by session and tool-call ID on `PostToolUseFailure` or `PermissionDenied`. Under the [documented hook contract](https://code.claude.com/docs/en/hooks#permissiondenied), `PermissionDenied` covers auto-mode denials only; manual denials, blocking pre-tool hooks, and deny rules do not emit it. Calls without a correlated cleanup event can leave an entry until expiry; a later start of the same agent type then receives that entry's matches alongside its own. Context is capped defensively at 8,000 characters.

Skills are matched using a 3-tier priority system:
1. **Methodology** (planning, debugging, code-review, etc.): process skills, matched first
2. **Domain** (php-laravel, react-frontend, terraform, etc.): language/framework skills
3. **Supporting** (writing, md-docs, reflect, etc.): workflow skills

Up to 5 matching skills are injected per subagent call, prioritized by tier. Subagent types without file read access (e.g., Bash) are skipped.

**Requirements:** Bash 4.4+, `jq`, `flock`, GNU coreutils, and GNU findutils on PATH. On Windows, use WSL with these dependencies installed. Internal hook failures exit quietly with status 0; subagents then run without matching skill context. The optional Jev path also runs `jev-skills.py` through Python 3 and your configured `jev` CLI, as described below.

### Optional Jev suggestions

You can let Jev add at most one missed skill when keyword matching left a gap.
This is disabled by default: installing Whetstone does not require Jev, run
Python, or send prompts to TypeSafe. Unused slots stay empty; Jev does not pad
the five-skill cap.

To enable it, install and configure the shared `jev` judgment CLI, verify that
`jev judge --help` works, and start Claude Code with:

```bash
export WHETSTONE_JEV=1
claude
```

To try an unreleased checkout for one session, add
`--plugin-dir /path/to/whetstone/plugins/whetstone` to that command.

You also need `python3` on PATH. Configure your API credential through the Jev
CLI; Whetstone does not read or store it. If the executable is elsewhere, set
`WHETSTONE_JEV_COMMAND` to its path (one executable, without shell arguments).
Set `WHETSTONE_JEV_THRESHOLD` to a number from `0` to `1` to adjust the minimum
relevance score; the default is `0.90`. A high score is judge output, not a
trust decision: the subagent still checks that a suggested skill applies before
following it.

When enabled, the hook sends the subagent task prompt, already-selected skill
names, and eligible skill descriptions to the configured CLI for hosted
evaluation. Enable it only for tasks you intend to send to that service. It
keeps every keyword-selected skill in its original order, respects language and
maintenance exclusions, and adds a suggestion only when a need check and a
per-skill score both meet the threshold. The hook consults Jev whenever the
keyword pass leaves room under the five-skill cap, which is almost always; it
skips Jev only in the rare case that the cap is already full. A missing
executable, missing credential, invalid result, or deadline miss leaves the
keyword result intact. Unset `WHETSTONE_JEV` or set it to `0` to disable the
feature.

The CLI contract is `jev judge --timeout 2`. The helper waits three seconds so
a timely reply is not dropped; the hook timeout remains five seconds. One JSON
request on stdin: `{"state":{"request":"task prompt","already_selected":["ia-python-services"]},"questions":{"__need__":{"type":"noul",...},"skill-name":{"type":"noul","instructions":"scope"}}}`.
Successful stdout has `schema_version: 1`, `status: "ok"`, and an `answers`
object containing `__need__` and every requested skill with
`{"type":"noul","noul":0.95}`, using a `model` in the `jev-1.` family (for
example `jev-1.13.0`).
Failures exit nonzero. This hook runs in Claude Code; the skills-only Codex
distribution does not run it.

## MCP Servers

| Server | Description |
|--------|-------------|
| `context7` | Up-to-date framework and library documentation lookup via Context7 |

### Context7

**Tools provided:**
- `resolve-library-id` - Resolve a library/framework name to a Context7 library ID
- `query-docs` - Fetch current documentation for a library ID, scoped to a query/topic

Up-to-date, versioned docs for thousands of libraries. No API key required for the hosted endpoint.

MCP servers start automatically when the plugin is enabled.

## Installation

```bash
claude /plugin install whetstone
```

## Known Issues

### MCP Server Setup

**Issue:** The bundled Context7 MCP server may not load automatically when the plugin is installed.

**Setup:** From your project root, register Context7:

```bash
claude mcp add --transport http --scope project context7 https://mcp.context7.com/mcp
```

This writes the configuration to your project's `.mcp.json`. For a user-wide registration across all projects, use `--scope user` instead. See [MCP configuration scopes](https://code.claude.com/docs/en/mcp#project-scope).

No API key required. Free tier includes 1,000 requests/month.

## Privacy

Whetstone collects no telemetry and runs no service of its own. Data leaves your machine only through these components:

- **Context7 MCP server**: documentation search queries go to `mcp.context7.com`, operated by Upstash.
- **GitHub commands** (`/ia-resolve-pr` and others): API requests go to GitHub through your own `gh` login.
- **`/ia-feature-video` upload**: recordings go to the rclone remote you configure, only when you authorize the upload.
- **Optional Jev suggestions**: subagent prompts go to the service configured in your `jev` CLI, only when you set `WHETSTONE_JEV=1`.

See [PRIVACY.md](PRIVACY.md) for the full privacy policy.

## Version History

See [CHANGELOG.md](../../CHANGELOG.md) for detailed version history.

## License

MIT
