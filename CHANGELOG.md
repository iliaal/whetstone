# Changelog

All notable changes to the whetstone plugin will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- `ia-writing` is only a pointer to its references for pull request descriptions, changelogs and READMEs, and text that a model reads. Writing and rewriting those still load it; it no longer covers rewriting other text, proofreading, signs of AI text, posts, emails, or commit messages.

### Fixed

- `/ia-resolve-pr`'s feedback script reads a GitHub Enterprise checkout from its own host when no repository is named. A `name[bot]` entry in `PR_COMMENT_TRUSTED_LOGINS` no longer also trusts a user account called `name`.
- `/ia-feature-video`, `/ia-reproduce-bug`, and `/ia-test-browser` find the framework's default port in projects with very long dependency lists.
- `ia-rust-systems` loads for prompts whose only Rust term is `JoinSet`.
- `ia-writing-tests`' `duplicate_tests.py` no longer groups tests that differ in a loop's `else`, in `#[should_panic]`, in the function called inside a `for...of` loop, or in the property they destructure. It reads awaited `expect` calls as assertions, and it finds tests after an apostrophe in JSX text, with a TypeScript return type, or directly after `<?php`. A character such as `²` no longer stops the run.
- `ia-writing-tests`' `weak_negatives.py` no longer reports `.not.toThrow()`, `!x.is_err()`, `.code == 200`, or a `raises` block followed by a check of the message. `it.skip` and other modified tests count on their own.
- `ia-writing-tests`' reach probe keeps writing to one file when a test changes the directory or the environment.

## [6.0.1] - 2026-12-26

Patch: seven more skills are shorter, wrong statements in the reference files were corrected, and several scripts were fixed. 86 commits. Component counts stay at 28 skills, 18 agents, and 19 commands.

### Changed

- `ia-planning` scales the plan to the job: a small, clear change gets a few lines, and a plan file is written only for dependent phases or work that must survive a break. A resumed plan has its ticked items checked against the code.
- `ia-reflect` returns a short list of reusable lessons instead of scored tables. Lines you mark with `remember:` are still saved directly.
- `ia-pinescript` covers Pine Script v6 syntax traps, repainting, and platform limits. The performance, debugging, backtesting, visualization, and publishing sections are gone.
- `ia-postgresql` keeps three migration rules in the skill itself and links the reference files for everything else.
- `ia-agent-native-architecture` has one short table of its references.
- `ia-brainstorming` compares alternatives only for choices you left open.
- `ia-md-docs` no longer leaves `.backup.*` files in the repository. It asks before it overwrites a file that Git cannot restore.
- `ia-writing` is a shorter guide to rewriting, proofreading, and signs of AI text.
- `ia-code-review` puts the verdict first and leaves out lists of what was checked. Private keys and service credentials are checked before anything goes to an external reviewer.
- `ia-receiving-code-review` declines comments that are only a matter of taste.
- `ia-php-laravel` adds two rules: normalize input before validating it, and make jobs a person waits for unique, with a visible final failure.
- `ia-git-worktree` puts new worktrees beside the checkout, not inside it.
- `ia-debugging` reads the comments, tests, and callers of similar code before changing it, and reports deliberate differences instead of removing them.
- `ia-writing-tests` counts a test as good when it fails without the behavior in its name, even if a contrived change could get past it.
- `/ia-resolve-pr` and `ia-receiving-code-review` check that the pull request is still open. On a closed or merged one, `/ia-resolve-pr` changes nothing and replies only when you allow it.
- `ia-design-iterator` makes the one or two changes with the most effect per pass, not all candidates.
- `ia-security-sentinel` falls back to the OWASP Top 10 of 2025.

### Fixed

- `ia-writing` no longer starts on review, parser, and plan prompts that only mention a pull request description.
- `ia-writing-tests` detector scripts find Vitest `.for` tables, `unittest` `assertRaises`, statement-form `raises`, and Rust tests with `pub`, nested brackets, or quoted cases. They report correct Pest line numbers and reject unknown `--kind` values, and `weak_negatives.py` says that it needs Python 3.11.
- `ia-git-worktree`'s manager script starts new branches from the repository's default branch instead of a branch named `main`. Its reference commands run outside the skill file and in other shells.
- `/ia-feature-video` records outside the repository.
- `/ia-feature-video`, `/ia-reproduce-bug`, and `/ia-test-browser` find development ports in quoted and nested launcher commands.
- `/ia-setup` checks for `agent-browser` instead of `edge-cdp`.
- `ia-php-laravel` names the exact Laravel versions in which a form field can hide an uploaded file, and the versions that escape the action text in notification mails.
- `ia-c-systems` and `ia-rust-systems` correct the statements on FMA contraction, float conversion, `with_state` errors, and what `cargo-audit` covers.
- `ia-debugging` and `ia-verification-before-completion` correct the statements on checking out a baseline with local changes, `LD_PRELOAD` allocators, `sed -i` on symlinks, and empty `node --test` runs.
- `ia-react-frontend`, `ia-nodejs-backend`, and `ia-terraform` narrow statements on focus after DOM moves, failed conditional writes, and `ignore_changes`.
- `ia-agent-native-architecture` adds `--no-relative` to the Git diffs that hooks parse, so a personal Git setting cannot hide files.
- Agents and commands name the skills and reference files that exist, with their `ia-` prefix.

### Removed

- Reference files `execution-handoff.md`, `goal-definition.md`, and `operational-patterns.md` of `ia-planning`, and `capture-and-routing.md` of `ia-reflect`.

### For contributors

- `value-check` measures whether a skill helps by running tasks with and without it, `fact-check` looks for false statements, and `reference-use` counts which reference files sessions open.
- `validate-plugin` follows links between reference files, and session harvesting survives malformed lines.

## [6.0.0] - 2026-12-24

Major: fifteen skills are much shorter, `ia-test-audit` was folded into `ia-writing-tests`, and wrong statements in the reference files were corrected. 44 commits. Component counts go from 29 skills to 28, with 18 agents and 19 commands.

### Changed

- `ia-react-frontend`, `ia-nodejs-backend`, `ia-python-services`, and `ia-terraform` are each one page of cases to follow through the changed code. Their reference files are gone, including the Tailwind and Playwright notes.
- `ia-react-frontend` now loads by path only for `.tsx` and `.jsx` files, and `ia-nodejs-backend` only for `.mjs` and `.cjs`. For `.ts` and `.js` both rely on the description and the prompt hook. `ia-python-services` no longer matches `ruff.toml` or `uv.lock`; `ia-terraform` adds `*.tftest.hcl`.
- `ia-debugging` asks you to reproduce, prove the cause, fix it, and search the repository for the same mistake. The seven-field report and the postmortem template are gone.
- `ia-writing-tests` covers writing and auditing tests in one skill.
- `ia-verification-before-completion`, `ia-writing`, `ia-git-worktree`, `ia-c-systems`, and `ia-rust-systems` have shorter instructions. `ia-git-worktree` uses plain `git worktree`; the manager script is for several sessions in one repository.
- `ia-code-review` is about half as long. The report template and nine reference files are gone, among them action routing and the review traps catalog, and the multi-agent review runs only on request or through `/ia-review`.
- `ia-document-review` reports findings and a verdict, without scores or repeated passes.
- `ia-receiving-code-review` keeps the checking procedure and the GitHub reply reference. Without a user, each comment comes back as fix, decline, or needs a decision.
- `ia-meta-prompting` is a table of commands used on request. `/analyze`, `/trade`, `/constrain`, and `/budget` are gone, as is applying a command you did not ask for.
- `ia-php-laravel` names PHP 8.5 and its `array_first()`, `clone` with properties, pipe, and `#[\NoDiscard]` additions.
- `/ia-review` links the scope, coverage, trust boundary, and stack routing references and states the spec-first gate itself. `ia-kieran-reviewer`, `ia-bug-reproduction-validator`, and `ia-infrastructure-engineer` no longer point at text that the shorter skills dropped.

### Fixed

- `ia-c-systems` corrects the statements on `const int` bounds, FMA reproduction, float conversion, GD memory accounting, and the locale grep.
- `ia-rust-systems` corrects `block_on`, macro, regex, `Send`, `TimeoutLayer`, rate limit, `sqlx::test`, and compiler error statements.
- `ia-git-worktree` states what the manager script does without input, with `origin/` bases, and with `.env` files.
- `ia-debugging` diagnostics print "detached" on a detached HEAD, and the skill no longer treats a silent `LD_PRELOAD` shim as proof.
- `ia-verification-before-completion` corrects rebase comparison and empty-suite exit codes and no longer advises stashing the user's changes.
- `ia-writing-tests` lists the detector scripts' blind spots. Its scripts keep each test's data source in duplicate signatures, find Python tests in `weak_negatives`, report unparsable Python files, and keep Rust panic attributes across comments.
- `ia-terraform` notes that OpenTofu still supports `dynamodb_table`. `ia-writing` states that GitHub links `#123` anywhere in a conversation.
- `ia-php-laravel` points its pitfall links at the list that exists and reconciles the three-usage-sites rule with the Action class rule.

### Removed

- `ia-test-audit` skill. Its audit triggers, detector scripts, and stack and detector references moved to `ia-writing-tests`.
- 55 reference files of `ia-code-review`, `ia-react-frontend`, `ia-nodejs-backend`, `ia-python-services`, `ia-terraform`, `ia-writing`, `ia-writing-tests`, `ia-receiving-code-review`, `ia-verification-before-completion`, `ia-debugging`, `ia-document-review`, and `ia-test-audit`.

### For contributors

- Distillery and repository comparison keep reports, baselines, and catalogs intact on malformed rows or incomplete writes, and several of their scans are faster.

## [5.1.11] - 2026-12-19

This patch bundles 23 commits that protect unfinished plans, narrow skill triggers, and improve review and verification across worktrees.

### Changed

- `ia-git-worktree` separates checkout creation from dependency setup and checks the destination branch, merge result, and commit ancestry before cleanup. `ia-verification-before-completion` preserves the scratch directory if checkout removal fails.
- `ia-code-review` carries read restrictions into delegated reviews and checks both sides of renames before splitting diffs. `ia-receiving-code-review` escalates feedback that falls outside automatic decisions. `/ia-resolve-pr` verifies each resolved thread by ID.
- `/ia-verify` checks which workspaces and consumers actually ran their gates. `/ia-lfg` distinguishes a passing CI job from evidence that the reviewer ran. `/ia-feature-video` requires continuous footage for timing claims.
- `ia-agent-native-architecture` persists budget reservations before paid calls, reconciles interrupted attempts, and reports truncated output as partial. `ia-debugging` explains how to reconcile conflicting totals and report incomplete telemetry.
- `ia-writing-tests` covers stale outputs and independent rate-limit buckets. `ia-linux-bash-scripting` tests the actual shell steps in workflow files. `ia-writing` preserves required PR fields even on small changes.

### Fixed

- `ia-planning` protects unchecked tasks in ordered lists and lists using alternate bullets or spacing. `/ia-deepen-plan` preserves uncommitted and untracked input when reverting edits. `ia-md-docs` keeps migrated project instructions intact.
- Trigger rules for `ia-reflect`, `ia-meta-prompting`, `ia-document-review`, and `ia-simplifying-code` avoid false matches on filenames, URL paths, and unrelated editing requests. Added 25 regression cases.
- `ia-test-audit` recognizes indented Rust panic tests and limits duplicate-test traversal to AST fields that can contain nodes.
- `ia-php-laravel` covers lost enum keys and all-zero binary identifiers. `ia-nodejs-backend` distinguishes raw string validation from coercion. `ia-react-frontend` matches browser responses to the requested search, and `ia-frontend-design` checks heading breaks across screen sizes.
- `ia-c-systems`, `ia-cpp-systems`, and `ia-rust-systems` correct examples for PHP return macros, lock lifetimes, shared Axum state, and shutdown deadlines. `ia-python-services` targets individual dependency upgrades. `ia-terraform` applies the exact destruction plan reviewed by the operator.
- Distillery respects the selected Claude profile, preserves unattributed examples during scoped harvests, and ranks outcomes and misfires before rounding. Repository comparisons retain cached inventories and explicit checkouts.
- Codex conversion rewrites only commands with matching prompts. OpenCode conversion preserves literal colons in Bash permissions. Markdown parsing preserves content after empty frontmatter.

## [5.1.10] - 2026-12-12

Review, Git, browser, and skill-trigger fixes.

This patch bundles 22 commits. Review and browser evidence now follow the exact candidate through publication. Git checks preserve existing work, and the skill hooks distinguish new subagents and explicit review requests. The plugin includes 29 skills, 18 agents, and 19 commands.

### Changed

- `/ia-review`, `/ia-work`, and `/ia-lfg` bind review results to the frozen candidate and approved criteria. Each required criterion needs evidence, and an incomplete review or browser run blocks readiness even when it reports no findings. `ia-code-review` requires external reviewers to work within the approved packet.
- `/ia-resolve-pr` and `ia-receiving-code-review` share a reply procedure that verifies the GitHub host, PR, thread, and approved body. `/ia-document-release` verifies the exact PR edit and checks project documentation gates. `/ia-plan` publishes a separate approved issue draft, and `/ia-changelog` verifies Discord receipts.
- `ia-planning` carries the chosen plan through execution and resumption, checks that scratch files stay untracked and ignored, and protects existing formal plans. `ia-orchestrating-swarms` requires fencing or verified quiescence before taking over expired work. `ia-agent-native-architecture` preserves reconciliation evidence and grades agent actions against the applicable policy.
- `ia-postgresql` clarifies replica replay, JSON update triggers, and concurrent indexes. `ia-php-laravel` ties migrations and conflict recovery to the database contract. `ia-terraform` documents which outputs can expose sensitive values and how to fail a gate on Trivy findings.
- `ia-nodejs-backend`, `ia-python-services`, `ia-rust-systems`, `ia-c-systems`, `ia-cpp-systems`, and `ia-linux-bash-scripting` correct examples for streaming, errors, FFI, formatting, and test gates. `ia-md-docs` explains the scope of native `AGENTS.md` loading.

### Fixed

- `ia-git-worktree` rechecks worktree identity before removal and verifies that rollback restores the expected tree, including submodule entries. `ia-verification-before-completion` preserves the caller’s index during isolated verification. `/ia-work` branches from the exact fetched default branch without moving its local tip.
- `/ia-test-browser` can reuse an authorized server or start one under the repository’s documented setup. It separates navigation errors from later action errors. `/ia-feature-video` stops when capture prerequisites fail, and `ia-react-frontend` binds Playwright authentication fixtures to the verified test environment. `/ia-verify` includes relevant accessibility checks for CSS-only changes.
- Subagent starts with the same ID claim a task only once. Trigger tests use the same regex dialect and byte rules as the hooks. `ia-code-review` recognizes explicit review requests and skips fix-only requests that mention an earlier review.
- `ia-test-audit` attributes JUnit results to the reported file, accepts qualified path spellings, and rejects other XML report types. Its duplicate detector separates skipped and expected-failure cases from active tests. `ia-writing-tests` improves the ordering and single-flight examples, and `ia-debugging` reports diagnostic environment key presence without values.
- The converter preserves URL hosts and paths and reports malformed hook arrays as configuration errors. Shared skill sync preserves unrelated symlinks.

### For contributors

- Distillery publishes complete harvest snapshots atomically, retains top-level transcripts, and applies consistent staleness rules. Reports and catalog comparisons reuse prior calculations and stream numeric samples.
- Validation rejects recognizable credential strings in published files. CI checks for redefined test names, and regression coverage exercises reply destinations, JUnit attribution, trigger paraphrases, and worktree cleanup.

## [5.1.9] - 2026-12-06

Patch release with 24 commits. A reference-repository sync and its follow-up audit added security, framework, and agent-shell guidance; the CLI reported malformed configs instead of crashing; and a new Claude plugin directory edition shipped without hooks, scripts, or MCP servers. The plugin includes 29 skills, 18 agents, and 19 commands.

### Added

- A Claude plugin directory edition at `claude-directory/whetstone/`: a Markdown-and-JSON copy of the plugin without hooks, bundled scripts, the MCP server, `/ia-resolve-pr`, or non-standard frontmatter. Its README lists the external services the plugin uses.

### Changed

- `ia-code-review` added security-review rows for empty or default signing keys, keyed hashes used as MACs, algorithm allowlists built from the token's own `alg`, SSH host-key auto-accept and disabled Rust TLS verification, webhook signatures checked without a replay window, and redactors that miss symbol keys or encoded secrets. It also flagged caps the bounded actor can raise itself, prefix-only `parseFloat` on money strings, index flags that hide edits from a clean-checkout check, and external review failures reported only in the JSONL event stream.
- `ia-php-laravel` recorded Laravel regressions fixed in v13.45.0: `trustProxies(at: '*')` trusted every hop from v13.20.0 through v13.44.1, and through v13.44.1 and every 12.x release through v12.74.0, `dimensions` passed any SVG, `not_in` accepted equivalent strings such as `"01"`, and `enforceSameOrigin()` judged `https://evil.com\@app.test` same-origin.
- `ia-rust-systems` added FFI export checks (`catch_unwind` at every `extern "C"` boundary, memory freed through the crate's own free function) and bound rules for `unsafe impl Send` and `Sync`. The axum shutdown example started its drain budget when the signal fires.
- `ia-linux-bash-scripting` and `ia-verification-before-completion` stopped relying on `set -e` for commands an agent runs through its shell tool, where the harness can ignore errexit. `/ia-resolve-pr` chained its preview steps with `&&`.
- `ia-nodejs-backend` covered NestJS `ValidationPipe` passing the unconverted input to handlers, Express status errors from body parsing, messages that fail deserialization and are never settled, and keep-alive connections that outlast the shutdown budget.
- `ia-agent-native-architecture` executed tool calls only when the stop reason is tool use, and returned partial results for truncated tool calls and empty replies. Its hook guidance denied when an operator-named policy file is missing, and intervention evaluation added leave-one-out arms and transcript-verified exposure.
- `ia-orchestrating-swarms` sized extraction workers by input density, asked for an agent budget before input-scaled fan-out, and merged re-run results by rule. `ia-git-worktree` weighed harness-supplied worktrees, `ia-md-docs` scoped approval rules by action and resolved Codex `AGENTS.override.md`, `ia-frontend-design` added a motion frequency budget and interaction timing, and `ia-writing` kept customer data and secrets out of PR descriptions.
- `/ia-test-browser` classified expected behavior against existing tests, recommended regression tests, and checked that images loaded and animations settled before the signoff capture. `/ia-review` and `/ia-verify` checked the frozen head before testing a local checkout, `/ia-lfg` reported jobs GitHub refused to start as infrastructure blockers, and the infrastructure engineer proved each CI gate fails on a known violation.
- `ia-code-review` activated on "reviewing", "reviewed", and "reviews", and took over "deep review" requests about code from `ia-meta-prompting`.

### Fixed

- `ia-planning`'s `init-plan.sh` dropped GNU-only `mv -T`, and the plan format stated its Bash 4.1 requirement. `/ia-plan` named one template owner per plan type.
- `ia-test-audit`'s JUnit census matched rootdir-relative report paths instead of reporting collected files as never run.
- `/ia-reproduce-bug` and `/ia-feature-video` stopped depending on shell variables surviving between tool calls. `/ia-verify` reports could show an ERROR state, and `/ia-resolve-pr` treated raw comment bodies as untrusted.
- `whetstone convert`, `install`, and `sync` skipped null MCP server entries, rejected unknown `--agentMode` values and `Object.prototype` names as targets, reported malformed hook configs as config errors, warned when OpenCode sync copied secret-looking MCP headers, and kept the first `PORT` setting in generated env files.

### Removed

- Unused repository maintenance tooling: SkillOpt, the benchmarks, the skills.sh distillation pipeline, `evolve.py`, 16 `distiller.py` subcommands, and six repository-only commands for evolving, evaluating, and diagnosing components. No plugin component changed.

### For contributors

- Session readers kept running past malformed JSONL envelopes and text blocks, misfire reports streamed harvested sessions, and comparison and mirror scripts rejected invalid paths and dry-run arguments before scanning. Validation reported every broken reference before failing, and duplicate Markdown heading numbering resumed at the next suffix.

## [5.1.8] - 2026-11-28

Patch release with six commits. Concurrent planning preserves open work, verification uses a single revision, and PR commands check their target before publication. The plugin includes 29 skills, 18 agents, and 19 commands.

### Changed

- `/ia-review`, `ia-code-review`, and `ia-verification-before-completion` tied evidence to the reviewed source and build. `/ia-verify` used the same candidate for gates, tests, and scans, and checked disposable database targets before stateful gates. `/ia-test-browser` inspected target build commands before launch and scoped network evidence to each observed state.
- `/ia-resolve-pr` pinned the host, repository, PR number, and head through review and publication. `/ia-document-release` required authorization for the exact destination and commit. `/ia-feature-video` checked the PR head before upload and refused to overwrite a changed PR body.
- `/ia-plan`, `/ia-deepen-plan`, and `/ia-work` returned unresolved choices to the parent during unattended runs. Proposed ADRs stayed pending until accepted, and final acceptance checked the criteria saved at intake. `ia-orchestrating-swarms` checked complete write scopes and waited for a worker to stop before reassigning its files.
- `ia-agent-native-architecture` checked permissions at external tool and publication boundaries, hashed exact UTF-8 file bytes for revisions, and persisted acceptance evidence with terminal checkpoints. `ia-debugging` checked report-supplied commands before running them, and `ia-writing` reserved issue-closing references for fully verified fixes.
- `ia-postgresql` corrected online backfill, WAL retry, failover, row-locking, and index cleanup guidance. `ia-php-laravel` distinguished atomic migration recovery from partial nontransactional retries. `ia-terraform` routed refresh-only changes and replacements through saved, reviewed plans.
- `ia-c-systems` corrected buffer bounds, callback reentry, and Zend teardown guidance. `ia-cpp-systems` made UBSan diagnostics fail the documented CTest run. `ia-rust-systems` corrected an Axum tracing example and bounded Tokio task admission.
- `ia-nodejs-backend` and `ia-python-services` used project-declared verification commands. `ia-pinescript` scoped backtesting to strategies. `ia-react-frontend` preserved empty cached results after a failed refetch and kept browser auth state out of version control. `ia-linux-bash-scripting` corrected the sourceable starter and daemon readiness example.

### Fixed

- `ia-planning` serialized and atomically published new plans so competing initializers could not erase open work. `ia-git-worktree` suppressed checkout hooks for untrusted revisions and used a local Git exclude for scratch paths.
- `ia-test-audit` excluded skipped JavaScript tests as replacements for active tests, reported ambiguous JUnit file matches, and preserved subprocess results when probe logging failed. Guard detection recognized asserted message templates in order, and relative test paths resolved from their test file. `ia-writing-tests` checked patch equivalence at one base and protected shared services from test resets.
- `ia-postgresql` stopped activating on generic upsert requests. `ia-code-review` stopped activating on incidental reviewer and hyphenated identifier mentions. A delayed optional Jev call could no longer consume the time reserved for sending keyword matches.
- `/ia-setup` checked the Bash version used by the hooks and assigned JavaScript reviewer defaults. Browser commands resolved the selected launcher port, `/ia-changelog` read every page of merged PRs for the requested period, and `whetstone --version` reported the CLI package version.

### For contributors

- Cross-reference validation checked more Markdown link shapes and reported broken destinations at their source.

## [5.1.7] - 2026-11-21

Patch: a reference-repository sync, its follow-up audit, and three rounds of independent pre-release review tightened PR-comment trust, the Tier-1 injection scanner, framework pitfalls, and agent authority boundaries. 18 commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `/ia-resolve-pr` trusts a commenter only with `write` or `admin` permission from the collaborator permission endpoint; `author_association` alone no longer grants trust, and a failed lookup leaves the author untrusted. `get-pr-comments` now takes author and quoted text from GitHub's rendered `bodyHTML`, so text GitHub hides, quotes, or strikes through never counts as the reviewer's request. Missing or malformed HTML marks the comment untrusted. Stop or hold requests in any field pause only that item and go to the user. Merges must match the approved head SHA (`--match-head-commit`).
- `ia-debugging` fixes every site that repeats the root-cause mistake inside the authorized scope in the same run, reports sites outside it, and edits them only after approval. The sweep also looks for code resting on the same wrong assumption. `ia-orchestrating-swarms`, `ia-receiving-code-review`, `ia-code-review`, the code simplicity reviewer, and `/ia-verify` follow the same rule.
- `ia-php-laravel` records the v13.43.0 and v12.73.0 releases of four fixes previously listed as untagged, and adds Forge and Vapor host headers that make every proxy trusted (including all 11.x releases from v11.45.2), `$guarded` bypasses through alternate key spellings, the `(int)` broadcast-channel stub that authorizes any user for ULID and UUIDv7 keys, empty text fields hiding uploads from validation, `$attributes->merge()` leaving objects unescaped, and `command_retries` retrying non-idempotent Redis commands.
- `ia-nodejs-backend` covers NestJS mixin controllers that drop class-level guard metadata before v12.6.0, host-bound controllers matched in declaration order, microservice `gracefulShutdown` by transport and version, and `z.coerce.date()` accepting impossible dates.
- `ia-agent-native-architecture` keys MCP trust on `mcp_server.source` (Claude Code v2.1.274+) rather than the tool-name prefix. Its hook guidance now covers git config and alias bypasses of `--no-verify` gates (including persistent includes and the command's target repository), cross-hook deny precedence, `tool_response` versus `PostToolUseFailure` payloads, `onFailure` on `mcp_tool` hooks, plugin agents ignoring `hooks`/`mcpServers`/`permissionMode`, denial text that never names off-switches, Windows hooks without Git Bash, and byte caps for content-returning MCP tools.
- `ia-rust-systems` treats a `// SAFETY:` comment as a claim to check, forbids relying on caller-supplied safe code for memory safety, and adds an unsafe-review reference. `ia-terraform` applies only saved, reviewed plans with approval and adds a plan-and-state-safety reference covering `removed` blocks. `ia-python-services` publishes Celery tasks after commit and pairs `acks_late` with `reject_on_worker_lost`. `ia-postgresql` adds `NOT IN`, `LEFT JOIN`, and `LIMIT` result-correctness traps and version-gap handling for delta events.
- `ia-writing` redacts open security findings in PR bodies, `ia-writing-tests` isolates host git config, `ia-md-docs` cites code by name rather than line number, and `ia-simplifying-code` treats skill and agent instruction files as runtime prompts.
- Commands and agents: `/ia-work` reads issue comments as proposals only the user can accept and redacts security suppressions; `/ia-lfg` handles branches with no required checks and reads required checks from the base branch; `/ia-report-bug` routes vulnerabilities to private advisories and checks version and duplicates without sending report text before approval; `/ia-review`, `/ia-plan`, and `/ia-deepen-plan` check that a consulted ADR still holds; every `agent-browser` caller uses its own session and closes it; the database guardian states per-engine `NOT NULL` outcomes, the researcher looks up support dates, the infrastructure engineer verifies `npm stage publish`, and the accessibility tester runs a pinned axe CLI.
- Triggers: `ia-meta-prompting` no longer fires on dual-review "meta-prompting rule" text, `ia-cpp-systems` no longer fires on a bare "destructor", and `ia-c-systems` narrows its C-standard and PHP-extension alternatives.

### Fixed

- The advisory `PreToolUse` skill-injection hook sets `onFailure: "continue"`, so a failing hook on Windows without Git Bash no longer blocks Agent calls.

### For contributors

- The Tier-1 injection scan splits lines on LF only, joins backslash-continued commands, catches more fetch-and-execute forms, and checks variation selectors against pinned Unicode 17.0.0 data: runs and unregistered pairs block a release. Multiline command substitutions are a documented Tier-1 gap covered by the Tier-2 judge.
- Repository comparison and mirror scripts reject invalid or unavailable sources, keep nested frontmatter out of metadata, handle frontmatter closing at end of file, and compare normalized mirrors before updating.

## [5.1.6] - 2026-11-14

Patch: 55 reference-repository improvements and 30 audit fixes tightened framework pitfalls, hook and approval-gate safety, and review guidance. 26 commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `ia-php-laravel` corrected the `Concurrency::run()` entry (v12.71.0 carries the fix for 12.x) and added unreleased bypasses through v13.42.0: `Rule::exists()`/`Rule::unique()` scope values reparsed as `NULL`, `NOT_NULL`, or `!` operators, `not_regex` passing when `preg_match()` errors, a JSON `0` matching any non-numeric code through `exists` on MySQL, and unescaped bound attributes on `<x-dynamic-component>`. It also covered transaction retries whose `save()` writes nothing, after-response job exceptions swallowed from v13.41.0, PostgreSQL queue workers wedged by a lost `COMMIT`, signed URLs that never expire, and scheduler lock expiry.
- `ia-nodejs-backend` covered NestJS guards, interceptors, and pipes silently dropped before v12.5.0, route middleware skipped by percent-encoding and case folding, shared-port gateways losing handshake checks, v12.5.0 default size limits, multer options lost to `undefined`, and Fastify's default Ajv options stripping unknown keys and coercing `null`. It corrected two 2026-11-07 passages: per-chunk serialization from v12.5.0 is HTTP-only, and `@Inject()` restores injection but not `ValidationPipe`.
- `ia-agent-native-architecture` added `-c safe.bareRepository=explicit` to hook Git calls, because a committed bare-repo layout in an untrusted checkout runs its own filter programs under the existing flags. Hook guidance also covers `Bash|PowerShell` matchers, policy loaded from `CLAUDE_PROJECT_DIR` rather than an editable worktree copy, `permissions.denyInsteadOfPrompting`, installed mods that can approve a call a hook denied, and executing only the tools offered in the same request.
- `ia-code-review` reviews a single commit against its first parent (a merge commit's `git show` hides cleanly merged files), checks path refusals by file identity, lists ML deserialization sinks with a `torch.load` 2.6.0 floor (CVE-2025-32434), requires a `VERDICT:` last line from external reviewers, and passes user-stated limits to every specialist. The standard pass no longer suggests a split on size alone, and its trigger now matches "look over this PR".
- `ia-orchestrating-swarms` replaced polling in team examples with message-driven wake-ups, accepts a shape-only reformat only when every id and outcome field matches the original, and keeps a unit open when a worker reports a refused, held, or unverified step. Approval gates in `ia-orchestrating-swarms`, `ia-git-worktree`, and `ia-code-review` treat a question that auto-continued on idle as no answer.
- `ia-debugging` requires repeated model runs on old and new text to verify a fix to a prompt or skill, and names what an early return bypasses. `ia-reflect` tries removal before additive remedies and confirms a cause still exists on the current tree. `ia-verification-before-completion` takes report figures from command output and forbids adding tooling only to verify.
- `ia-writing` edits only failing spans and adds rules for PR titles and commit subjects. `ia-simplifying-code` differential-tests parallel validators before merging them, treats runtime LLM prompts as behavior, and documents null-check collapse semantics. `ia-postgresql` added version-guarded upserts for replayed events, `ia-linux-bash-scripting` per-PID `wait` with child cleanup, `ia-terraform` write-only secrets, `ia-c-systems` release hardening flags and the FORTIFY `-O0` trap, and `ia-writing-tests` crash-recovery tests that kill a child process.
- Commands and agents: `/ia-verify` hashes untracked file content through a throwaway intent-to-add index and fails the build when the snapshot cannot complete; `/ia-test-browser` requires state-specific selectors and clean API traffic before a screenshot counts, and stubs empty and error states; `/ia-resolve-pr` and `/ia-report-bug` do not treat an idle auto-continued answer as approval; the accessibility tester checks composite-widget keyboard models.

### Fixed

- `ia-test-audit` reporters reject negative row limits.
- The bundled OpenCode CLI hook runtime runs again, and converted OpenCode and Codex permission lists keep commas and parentheses inside `allowed-tools` patterns.

### For contributors

- The distiller validates workload and selection limits before reading or dispatching, ignores commented trigger assignments, inventories skill bundles once per manifest, and requires a frontmatter opener in column zero; block-scalar descriptions survive frontmatter parsing, spec generation, and repository catalogs.
- The repository comparison CLI discovers agent archives correctly, keeps repository-relative paths and same-named repository matches, and short-circuits matched components.
- `publish-clawhub.sh` counts already-published versions as skipped on rerun.

## [5.1.5] - 2026-11-07

Patch: 39 reference-repository improvements, 16 audit fixes, and 38 distilled rules tightened framework pitfalls, headless Claude Code safety, and review guidance. 9 commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `ia-php-laravel` flagged `Concurrency::run()` result forgery through task stdout from v12.55.0 through v13.39.0 (fixed in v13.40.0, with no 12.x fix), batch callbacks skipped for jobs whose model was deleted, `cursor()` never arming lazy-loading prevention, and the v13.40.0 commit-id API for cross-request read-your-writes. Distilled rules added Eloquent, fake, and upsert pitfalls and corrected the claim that `Mail::fake()` replaces the transport.
- `ia-nodejs-backend` covered NestJS v12.4.0 streamed and `Response` bodies bypassing the serializer, missing decorator metadata under tsx and esbuild, the v12.3.3-only `forRoutes()` middleware drop, RPC requests hitting HTTP exception filters, lifecycle-hook order before v12.3.3, and entry-point detection through symlinked bins.
- `ia-agent-native-architecture` documented that headless `claude -p` skips the trust dialog and still runs a checkout's hooks, `env`, and `.mcp.json` servers, named `--setting-sources ""` and `--strict-mcp-config` for untrusted checkouts, and noted that `--allowedTools` preapproves without restricting. Hook guidance added git `-c` overrides for fsmonitor, hooks, and signature checks, gitlink exclusion from private indexes, and hook-owned deadlines.
- `ia-code-review` added lifecycle-state writer checks, a Node template-engine row for EJS, Nunjucks, and LiquidJS (including passing request objects as render data), tooling and platform fit, and a deep-review suggestion when a standard pass traces a money, access, or data-loss failure. PR sizing now treats line count as a review-cost signal and suggests a split only for a named gate.
- `ia-git-worktree` warns that `git worktree prune` follows symlinks planted in the worktrees directory and deletes their targets. `ia-orchestrating-swarms` carries mode, authority, and accepted decisions in handoffs and limits untrusted-text scouts to typed returns plus a bounded Trust Boundary field.
- `ia-frontend-design` requires a pause control for automatic motion longer than 5 seconds (WCAG 2.2.2), checks reduced-motion end states, and bans success messages for forms with no endpoint. `ia-brainstorming` allows options with a recommendation when the evidence already names the choices. `ia-postgresql` excludes lost-connection COMMITs from blind retries. `ia-debugging` checks provider status before blaming local setup and proposes an always-on signal after a deep investigation. `ia-document-review` judges its Security lens by what named code does.
- Distilled rules also extended `ia-c-systems` (sanitizers, allocators, ABI floors), `ia-writing-tests`, `ia-linux-bash-scripting`, `ia-rust-systems`, `ia-python-services`, and `ia-md-docs`.
- Shared security references now require dependency evidence (source, version-matched docs, or a reproduction) before filing a missing-limit finding, and count monitoring-only controls as monitoring except for repudiation threats.
- Commands and agents: `/ia-test-browser` records the server's data backend and reports automation-detection branches; `/ia-document-release` checks every post-review doc claim against source; the security sentinel checks nginx `add_header` inheritance per block; the accessibility tester requires live regions, including alerts, to exist before their text changes; the simplicity reviewer gained a structural lens.

### Fixed

- `ia-planning`'s `init-plan.sh` resolved `.plan/` against the current directory, so a rerun from a subdirectory created a second plan and skipped the overwrite guard, and a run from a skill installed inside a git checkout wrote to that checkout's root. It now anchors to the repository root and refuses to run from the skill directory, with regression tests.
- Codex configuration is read and dry-run output written as UTF-8.

### For contributors

- The repository comparison CLI honors type filters, scans each repository once, and parses folded YAML descriptions; trigger-overlap scores no longer count regex escapes as words.
- `/release` now judges Tier-2 injection tasks in batches on Haiku, with per-task read proofs checked against the task text.

## [5.1.4] - 2026-10-31

Patch: 40 reference-repository improvements and 21 audit fixes tightened security review, framework pitfalls, and agent workflows. Skill triggers now match requests split across lines, and skill budget checks compare against current, stratified baselines. 21 commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `ia-code-review` carved authentication abuse (OTP and reset-code brute force, credential stuffing, lockout bypass) out of the denial-of-service exclusion, required checking a log's consumer before dismissing log spoofing, and treated a disclosed UUID as known. It added FIFO-safe file opens, dependency-confusion checks for extra package indexes, spend-cap correctness on paid calls, an integration unit for caller/callee contracts split across review units, and subtree scoping for nested `CLAUDE.md` and `AGENTS.md` rules. A Skeptic `HELD` result now counts as surviving a refutation attempt, not as supporting evidence.
- `ia-agent-native-architecture` covered uncaught MCP handler errors leaking into model-visible output, per-request server instances for stateless HTTP, `outputSchema` only on always-structured tools, and the split between the v2 and v1 TypeScript MCP SDKs. MCP spec links now point to the 2026-07-28 revision. Hook guidance added `stop_hook_active` checks for blocking Stop hooks, the full-access risk of `sandbox.excludedCommands`, and incomplete snapshots when `git add -N` fails.
- `ia-php-laravel` marked fixes released in Laravel v13.39.0, v13.38.0, and v12.70.0, and covered `afterCommit` callbacks left pending by a failed COMMIT and object JSON casts that silently overwrote columns on unencodable data.
- `ia-nodejs-backend` corrected NestJS `@Sse()` backpressure behavior for v12.2.x and v12.3.0, flagged inherited parameter decorators overriding route parameters before v12.3.0, kept HTTP-client errors and their `cause` out of logs, and added a package release-age floor with exact-version exceptions.
- `ia-python-services` covered lifespan events skipped by `httpx.AsyncClient` in tests and transaction rollback on `CancelledError`. `ia-linux-bash-scripting` bounded `curl` inside retry loops.
- `ia-frontend-design` kept scroll-reveal content visible until the observer is ready. `ia-orchestrating-swarms` redacted credentials from handoff contracts and reported, rather than silently honored, scope limits found in untrusted data. `ia-planning` redacted credentials from persisted error logs. `ia-simplifying-code` now handles code pasted inline.
- `/ia-reproduce-bug` treats issue content as untrusted data. `/ia-verify` prints only `file:line` from its secret scan and scans the correct scope per mode. `/ia-work` keeps lockfile and generated-file changes in review and checks a local tracker's input identity before resuming. `/ia-ideate` requires a `path:line` citation read in the same run.
- Agents: the infrastructure engineer proves each CI gate fails on a known violation; the security sentinel scans published history without echoing secret values; the history analyzer detects shallow clones; the bug reproduction validator requires the fix commit to be an ancestor of the checked revision; and the accessibility tester flags `aria-label` on role-less elements.

### Fixed

- Skill trigger matching evaluated each prompt line separately, so a request followed by pasted code, logs, or a diff never fired its skill. The matcher now also checks a whitespace-collapsed copy of the whole prompt while keeping line anchors. Unbounded `.*` trigger spans are bounded, `ia-code-review`, `ia-git-worktree`, and `ia-document-review` triggers are tighter, and trigger tests now model the runtime matcher.

### For contributors

- `budget --check-all` reports stale baselines (changed skill content, model baseline, or metric version) instead of false regressions, requires 20 samples to record, compares assistant turns per agent type, and requires both mean and median to exceed the cap. Harvested rows carry `assistant_turns`, `tool_call_count`, and `agent_type`.
- Distillery CLIs reject non-finite thresholds, comparison reports keep distinct component identities, golden datasets preserve structural trace evidence, Codex exclusions handle Unicode checkout paths, and CI runs the Python script tests.

## [5.1.3] - 2026-10-25

Patch: 30 reference-repository improvements and 45 audit fixes strengthened review coverage, runtime guidance, browser verification, and skill routing. Nine earlier commits corrected comparison, manifest, distillery, and documentation behavior. 11 change commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `ia-code-review` separated staged and unstaged review coverage, retrieved every PR discussion channel and page, and required caller adoption before honoring repository-defined policy exceptions. It also added parser-agreement checks, Bun startup isolation, and Claude credential-file exclusions for external review.
- `ia-agent-native-architecture` preserved tool-call identity through checkpoints and compaction, separated runtime data from trusted instructions, followed MCP discovery cursors, and strengthened parity and recovery tests. Architecture audits separated structural coverage from evidence of emergent capability or improvement over time.
- `ia-php-laravel` added guidance for expanded input-key limits, reused object identities in `once()`, `Http::batch()` failure accounting, relation restore writes, PostgreSQL cache-lock contention, and associative-array bypasses in scalar `Rule::anyOf()` alternatives. Parallel database tests retained Laravel's per-worker isolation.
- `ia-nodejs-backend` covered client-safe transport errors and incomplete-download signaling. `ia-postgresql` required whole-transaction retries and accounted for PostgreSQL 18 skip scans. `ia-python-services` isolated user-level uv settings while preserving repository configuration.
- `ia-verification-before-completion` required final frontend checks against a fresh production build.
- `ia-md-docs` recognized effective Codex override files and nested guidance. `ia-reflect` deduplicated inherited evidence by originating incident.
- `/ia-test-browser` retained console evidence and distinct captures, verified submitted record identities, and exercised virtualized collections beyond the initial viewport. `/ia-feature-video` checked the encoded MP4 and GIF before local handoff or upload.
- `/ia-work` supported local tracking when task tools were unavailable and reconciled interrupted mutations before replay.

### Fixed

- `ia-git-worktree` supported bare repositories while retaining ownership and cleanup safeguards. Its manager and `ia-planning` preserved existing ignore entries when `.gitignore` lacked a trailing newline.
- `ia-c-systems` corrected claims about function-specific optimization and what a clean sanitizer run proves. `ia-rust-systems` corrected CORS ordering, tracing field exposure, capacity errors, and retry boundaries.
- `ia-react-frontend` corrected asynchronous-effect tests and Tailwind class-order configuration. `ia-test-audit` required a failing control to establish that type assertions run; `ia-writing-tests` preserved the tested command's exit status before matching output.
- Skill routing narrowed unrelated matches for `ia-php-laravel`, `ia-planning`, `ia-simplifying-code`, and `ia-reflect`, and expanded missed requests for debugging, frontend design, review feedback, verification, shell scripting, agent architecture, and writing. Added 155 trigger regression cases.
- Migration review ran initial database analysis, deployment planning, and final database assessment in order. Historical analysis stayed pinned to the requested revision, and Figma review could discover its configured MCP tools.
- Setup checks detected missing `flock` and distinguished install commands from manual instructions. Browser helpers corrected Astro and Nuxt ports, handled plugin paths containing spaces, and rejected failed or redirected artifact URLs.

### For contributors

- Comparison tooling recognized agents-only Git repositories, kept differently typed names distinct in gap reports, and followed CommonMark dependencies when snapshotting skills.
- Skill evolution preserved complete frontmatter, token counting accepted literal tokenizer markers, and manifest generation retained trigger-removal history.
- SPEC generation handled folded descriptions without a chomping indicator and retained its executable entry point. README tables and counts matched shipped components and the current workflow.

## [5.1.2] - 2026-10-19

Patch: a reference-repo sync and its follow-up audit corrected or added guidance in 23 skills, 4 agents, and 3 commands, session harvesting reads SubagentStart skill injections again, and five converter and script fixes landed. 15 change commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Added

- `ia-verification-before-completion` gained a performance-measurement reference covering completed work, error rates, load-generator limits, comparison objectives, scale checks, and attribution limits; `ia-debugging` routes to it.

### Changed

- `ia-code-review` grades config-level CORS wildcards with credentials (Starlette/FastAPI `allow_origins=["*"]`, npm `cors({ origin: true })`) as origin reflection, flags trailing-newline anchors in Python and PHP validators, hidden code in comment-only hunks (U+2028, a `//` comment ending in `\`, bidi controls), and multer's unbounded `fieldNestingDepth` (2.2.0+) and `fieldArrayIndexLimit` (2.3.0+). External reviews that report coverage gaps are incomplete, not clean, and get one re-run before the loop stops. Gitlink bumps report the imported range, and settle flows need a kind-by-action test matrix.
- `ia-nodejs-backend` rewrites the NestJS scoped-enhancer rule with exact version boundaries through v12.2.0, warns that a scoped `APP_FILTER` misses middleware and body-parse errors on every version, and covers the SSE error bypass and `ValidationPipe` input echo.
- `ia-php-laravel` explains how a failed queue push strands a `ShouldBeUnique` lock, requires a finite `uniqueFor`, notes synchronous Mercure publishing from v13.36.0, and marks fixes that shipped in v13.35.0 and v13.36.0 as released.
- `ia-debugging` adds a legitimacy test: when the triggering state is valid, the code that broke on it is the root cause.
- `ia-writing-tests` adds contract tests against the shared schema, single-fault invalid-input cases, and order-preserving bisection for test polluters. `ia-test-audit` sets a bar for deleting a test.
- `ia-receiving-code-review` asks all clarifications first and continues only clear items that no reading of an unclear item could touch.
- `ia-writing` gains a proofread and point-edit mode that changes only clear errors or the named span.
- `ia-frontend-design` checks H1 line count at phone width, adds dashboard delta rules, keeps group boundaries in data-dense UIs, and lists conflicts between a supplied mockup and an existing token system before writing styles.
- `ia-brainstorming` asks open interview questions as plain chat and keeps the question tool for choices with two to four real options; `/ia-brainstorm` and `/ia-plan` follow it.
- `ia-agent-native-architecture` corrects its sed command-gate rule (label and branch-target tokens also end at whitespace), pins every parsed `git diff` against user config, and adds side-effect state and non-TTY rules for agent-facing CLIs. `ia-git-worktree` and `ia-verification-before-completion` pin their patch recipes the same way.
- `ia-orchestrating-swarms` resumes a crashed agent once before relaunching and treats an orchestrator message as not user consent. `ia-reflect` counts recurrence only from user and tool records that do not reproduce instruction files, and exempts explicit reusable user corrections. `ia-planning` derives unresolved interface contracts from caller interactions. `ia-rust-systems` gives every OpenTelemetry exporter its own filter. `ia-linux-bash-scripting` covers coordinated reads of shared state.
- `ia-python-services` no longer triggers on prompts that only mention `python` near an unrelated `cli` path.
- The database guardian, bug-reproduction validator, best-practices researcher, code-simplicity reviewer, and git-history analyzer agents gained data-repair, per-claim outcome, evidence-labelling, needless-dependency, and recorded-intent rules. `/ia-work` finishes independent tasks before asking a blocking question, and `/ia-feature-video` reviews every frame for private values before upload.
- Codex shows Whetstone's hooks by name.

### Fixed

- Session harvesting reads SubagentStart `hook_additional_context` records, so harvest, misfire, outcome, and budget metrics include 5.1.x sessions again; batched injections that cannot be attributed are excluded.
- The distiller judge parser treats missing or non-numeric scores and blank notes as parse failures instead of scoring them 0.
- The converter expands home-relative source paths, keeps email addresses intact during Codex agent-reference conversion, and preserves backups when timestamps collide.
- `check-trigger-overlap.py` counts every overlap before limiting the displayed pairs, and `generate-spec.py` preserves inline separators.

## [5.1.1] - 2026-10-12

Patch: fixes for 8 high, 6 medium, and 6 correctness findings from an external security scan of v5.1.0, plus a converter fix for unreadable Claude settings. 2 change commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Changed

- `ia-git-worktree` copies `.env` files only when the base is the default branch or a local branch that already contains the fetched commit, fetches branch bases as `refs/heads` so a same-named tag cannot replace them, never follows a symlink while copying env files, and tells agents to skip install scripts and plugins in untrusted trees.
- `/ia-resolve-pr` records each comment's `authorAssociation`. Comments from untrusted authors are report-only, and commits and pushes wait for approval of the exact diff.
- Parallel subagent starts of one agent type each receive the labelled union of the group's skill suggestions. Matching runs when the task is recorded, and discarding an entry takes the queue lock.

### Fixed

- Codex `install`, `convert`, and `sync` merge into `config.toml` between paired managed markers instead of overwriting it, so user settings such as `approval_policy` and `sandbox_mode` survive.
- The converter validates plugin component names, keeps every write inside the output root, refuses to follow symlinks or a symlinked project `.codex`, and requires source paths to resolve inside the plugin. Config files are written `0600`, TOML keys are quoted safely, and `__proto__` keys stay real entries. `convert` defaults `--permissions` to `none`, matching `install`, and js-yaml moves to 4.3.2.
- Sync and conversion now fail on an unreadable or invalid Claude `settings.json` instead of treating it as having no MCP servers; only a missing file means none.

### For contributors

- The distiller validates `skillId` and `source` before any `npx` call, source-qualifies staging keys, records each fetched skill's scan verdict, and fails a record when the scanner errors. `npx skills` is pinned to 1.7.0, and `validate-plugin` requires tiktoken.
- SkillOpt grades in a fresh directory built from a pre-launch snapshot, ignores planted test and config files, flags fixture mutation, requires the JUnit report to list every expected test, and treats a missing pytest as an infrastructure error.
- `release.sh` requires `master`, pushes the exact release SHA, and verifies it on the remote. ClawHub change detection hashes the whole skill bundle, so this release republishes every skill once. The clawhub CLI is pinned to 0.23.3.

## [5.1.0] - 2026-10-11

Minor: skill injection moved from rewriting subagent prompts to adding context at subagent start, which clears the plugin directory's `HOOK_GRANTS_PERMISSION` finding. A full reference-repo sync and a scoped audit corrected about 200 recipes, rules, and examples. 20 change commits. Component counts remain at 29 skills, 18 agents, and 19 commands; the hook configuration now declares 4 hook entries.

### Added

- `ia-agent-native-architecture` gained an intervention-evaluation reference for testing whether a hook, prompt rule, or skill changes outcomes: off, real, and placebo arms; pre-registered sample size; paired exact tests; and controls the intervention cannot reach.
- `ia-frontend-design` gained an inline SVG reference covering per-instance IDs, token inheritance, decorative accessibility, and `preserveAspectRatio` choices.
- `ia-code-review` gained review profiles for agent packages (`SKILL.md`, hooks, `.mcp.json`, settings) and for MCP server package pins.
- The plugin package now ships an icon and a privacy policy, and the README lists every data destination.

### Changed

- The skill-injection hook no longer edits `Agent` or `Task` input. A `PreToolUse` recorder queues the subagent prompt privately and prints nothing; `SubagentStart` claims the matching entry and adds the matched skills as context the subagent checks against its actual task. Failed or denied calls prune their queue entry, and the OpenCode and Codex converters skip the new events with a visible note.
- `ia-code-review` security guidance now pins SSRF connections to validated addresses and rechecks every redirect, parses URLs before redirect checks, scopes XXE findings to parser versions and enabling flags, and adds rows for OAuth callbacks, forwarded-header trust, localhost token authentication, prototype pollution, script-context JSON, and GitHub Actions comment, artifact, cache, and runner risks. Repository rationale no longer suppresses a finding without caller authority.
- `ia-agent-native-architecture` replaced all Swift examples with TypeScript and corrected hook semantics, prompt and agent hooks, MCP long-running calls, mobile cost caps, cache-preserving context refreshes, and trust tiers for user messages.
- `ia-writing` now checks that numbers, conditions, caveats, and claim certainty survive an edit, and no longer recommends inventing sources, actors, or voice.
- `ia-frontend-design` and `ia-react-frontend` dropped fabricated window chrome and round-number heuristics, added reference-fidelity work from supplied mockups, preserved metadata and accessibility during redesigns, and corrected `dvh`, font loading, contrast, `revalidateTag`, and metadata-streaming guidance.
- `ia-php-laravel`, `ia-nodejs-backend`, `ia-rust-systems`, `ia-linux-bash-scripting`, `ia-postgresql`, and `ia-pinescript` corrected Markdown mail link injection, cursor pagination ordering, sticky replica reads, NestJS transient global guards, shutdown and readiness, tracing secrets, `select!` termination, doctests, build profiles that broke stable Rust, secret prompts, producer status, and history-dependent Pine calls.
- `ia-orchestrating-swarms`, `ia-verification-before-completion`, `ia-debugging`, `ia-receiving-code-review`, `ia-brainstorming`, `ia-reflect`, `ia-simplifying-code`, and `ia-git-worktree` aligned triage, verification proof, delivery-state claims, worktree isolation, accepted-risk dispositions, open-ended interviewing, memory capture safety, and dead-code proof.
- Agents and commands gained file-coverage accounting in the security sentinel, measured index and N+1 rules in the performance oracle, WCAG 2.2 form and reflow criteria in the accessibility tester, review of fix commits in `/ia-lfg`, acceptance-edit detection in `/ia-work`, index-scoped pre-commit checks in `/ia-verify`, and version-source detection in `/ia-document-release`.

### Fixed

- Triggers for `ia-document-review`, `ia-python-services`, and `ia-meta-prompting` no longer fire on unrelated tasks that previously misfired 23 to 32 percent of the time; new negative fixtures cover the observed cases.
- Session-eval tooling again counts current-model sessions; a stale model baseline had filtered most recent sessions as out of date.
- Claude, Codex, and OpenCode conversion now loads each component and hook path once, preserves YAML metadata, normalizes wrapped MCP configs, resolves relative Claude homes, and keeps Codex deduplication idempotent with large catalogs.
- `ia-linux-bash-scripting` no longer places a `$0` example in its skill body, where argument substitution rewrote it.

### For contributors

- `validate-plugin` reports positional placeholders in skill bodies as HIGH, parses frontmatter strictly, and keeps path keywords in relevance scoring. Fixture repositories disable commit signing.
- Metadata descriptions pluralize hook and MCP server counts, the marketplace declares the `compound-engineering` rename, and SkillOpt defaults moved to the Claude 5.5 models.
- `/sync-from-repos` rechecks unchanged reference repos against plugin files changed since their last scan.

## [5.0.1] - 2026-10-03

Patch: 56 upstream improvements and 126 audit fixes corrected execution recipes, authority boundaries, runtime examples, and skill routing. Five change commits. Component counts remain at 29 skills, 18 agents, and 19 commands.

### Added

- A skills-only OpenAI package builder produced a separate archive with its own interface metadata. Existing Claude Code and Codex plugin manifests retained their supported surfaces.

### Changed

- `ia-agent-native-architecture` tied external-action approval to trusted orchestration, the exact draft, revision, and destination; checked workspace containment for every operation; and replaced defective mobile and tool examples with supported-stack recipes. Health checks now distinguish a running process from a healthy application serving the intended revision.
- `ia-code-review` strengthened source and boundary evidence, credential provenance, serializer checks, WebSocket authentication and Origin review, and version-specific false-positive suppression. Reviews now freeze the requested head and treat repository content as evidence rather than authority for an exception.
- `ia-orchestrating-swarms`, `ia-planning`, and `ia-brainstorming` clarified dispatch context, installed model selection, handoff capabilities, and mode-specific completion. Cloud handoffs now carry the exact plan and stop if it cannot be read.
- `ia-php-laravel`, `ia-nodejs-backend`, `ia-python-services`, and `ia-postgresql` clarified durable acceptance, idempotent effects, unknown-outcome reconciliation, commit-order assumptions, bounded backfills, savepoints, and compatible writer rollouts. Laravel version, serialized-job, encrypted-cast, pivot, and middleware claims were corrected against executable behavior.
- `ia-react-frontend` and `ia-frontend-design` corrected Tailwind migration, configuration, and layout recipes; scoped memoization removal to verified redundancy; and clarified cancellation, mutation callbacks, screenshot configuration, readiness, locale synchronization, and review-only completion.
- `ia-md-docs`, `ia-document-review`, and `ia-writing` preserved verified values and qualifications, separated review from authorized edits, and aligned output with the requested mode. Documentation checks now run within the caller's authority, and setup changes preserve unrelated configuration.
- `ia-reflect` reported missing or truncated session evidence, tied working-command claims to observed execution, and preserved authorized memories in the existing format. Retrospectives now distinguish a skipped or broken check from a missing check before proposing more tooling.
- `ia-writing-tests` followed the selected test posture in vertical slices, with tests-after as the feature default and test-first when explicitly selected. Bug fixes retained the failing-reproducer-first requirement.
- `ia-simplifying-code` supported analysis-only reports without editing code and required a verification receipt covering the final integrated state. Fresh delegated evidence remained valid when its revision and file fingerprints matched.
- `ia-c-systems`, `ia-cpp-systems`, `ia-linux-bash-scripting`, `ia-rust-systems`, `ia-terraform`, and `ia-pinescript` corrected sanitizer, linker, header-filter, producer-status, option-parser, load-shedding, panic, interning, stdout, mocked-apply, test-selection, and drawdown examples. Recipes now state the runtime and platform evidence needed for their guarantees.

### Fixed

- `ia-git-worktree` fetched into an invocation-owned ref instead of relying on shared FETCH_HEAD, preserved complete commit ownership, and recorded the full integrated range for rollback. `ia-verification-before-completion` now materializes the selected base-to-owned change and verifies its bytes without including caller-owned hunks or files.
- `ia-debugging` sanitized credential-bearing Git remotes before printing or recording diagnostics. Behavioral tests cover redaction and the published isolated-verification recipe, including mixed ownership and an outside-manifest rejection.
- Triggers for `ia-python-services`, `ia-nodejs-backend`, `ia-react-frontend`, `ia-writing`, and `ia-md-docs` gained bounded context and negative controls. Added 35 regression cases for uv, Node middleware, frontend locales, prose editing, and DOCS.md; all 694 trigger cases passed.
- `/ia-report-bug`, `/ia-feature-video`, and `/ia-changelog` now write payloads without shell evaluation. Reports and browser artifacts use invocation-owned paths, and external publication requires authority for the exact outgoing content.
- `ia-receiving-code-review` and `/ia-resolve-pr` verified submitted reply bodies and required an authorized push containing fixes before resolving threads. The command distinguished partial or unavailable retrieval from complete review-thread data. Browser and video workflows now report the served revision, actual capture bounds, collected errors, and observed publication status.

### For contributors

- Markdown reference validation gained a shared parser and regression coverage for local links and fragments. OpenAI package tests verify the separate archive's contents.
- SkillOpt's offline fixtures and reward handling clarified the deterministic floor, soft process score, execution provenance, and held-out comparison limits.

## [5.0.0] - 2026-09-26

Major: four skills, one agent, and four commands with little organic use were removed or folded into neighbors, the new `ia-test-audit` skill audits whether tests actually catch regressions, and a cross-repo sync plus two audits corrected rule conflicts and several claims that failed when tested. Six commits. Component counts go from 32 skills, 19 agents, and 22 commands to 29 skills, 18 agents, and 19 commands.

### Added

- **`ia-test-audit` skill.** Audits whether existing tests fail when the behavior they claim to protect breaks: mocked-away subjects, weak or circular assertions, fixtures that cannot tell a right answer from a wrong one, swallowed failures, and tests missing from a blocking gate. Each finding names the surviving regression and an evidence status (source-confirmed, inferred, or execution-confirmed), with an optional scratch-copy mutation probe to confirm it. Ships five standard-library detector scripts as discovery aids; their output never bounds the review. Adapted from the OpenClaw test-audit skill (MIT).
- `ia-code-review` has a new eval case that measures whether the skill fires on a pasted diff when the prompt never names it; every earlier positive case named the skill, so natural routing was never measured.

### Removed

- **`ia-file-todos` skill and the `/ia-triage` and `/ia-resolve-todo-parallel` commands.** `/ia-review` now reports findings in its summary as `CR-NNN` IDs instead of writing todo files, and `/ia-lfg` fixes accepted findings directly.
- **`ia-compound-docs` skill, the `/ia-compound` and `/ia-compound-refresh` commands, and the `ia-learnings-researcher` agent.** `/ia-plan`, `/ia-deepen-plan`, and `/ia-review` check AGENTS.md, ADRs, and solution notes inline instead.
- **`ia-tailwind-css` skill**, folded into `ia-react-frontend` as `references/tailwind*.md` with its trigger terms, fixtures, and file globs.
- **`ia-refine-prompt` skill**, now a user-invoked `/ia-refine-prompt` command. Its machine-parsed-text rules moved to `ia-writing/references/machine-parsed-text.md` so they still apply on every harness.

### Changed

- **`ia-code-review` no longer lets a diff approve its own exception.** A documented override (CLAUDE.md, AGENTS.md, a threat model or ADR, an inline "we allow X because Y" comment) counts only if it exists at the review's base revision; one the diff adds or widens is reported as a finding labeled "override proposed in this diff". A standards-file change that loosens a rule suppresses nothing in the same diff.
- `ia-code-review` decides "pre-existing" by whether the change takes part in the failing path, not by whether the buggy line is new, and anchors such a finding at the changed line so path and hunk filters keep it. Genuinely older flaws go to a single "predates change" list.
- `ia-code-review` gained command and argument injection patterns for PHP, Python, and Node, archive extraction traversal, credentials forwarded across redirects, and integrity checks that fail open. A reviewer's own `python3 -c` calls inside the reviewed tree now run with `-I`, since a repository file that shadows a standard-library module otherwise executes.
- `ia-postgresql` replaces its row-level security example: a session-level `SET` leaks the user ID across tenants under the transaction-mode pooling the same file recommends, so the example now sets the value transaction-locally. `SECURITY DEFINER` helpers gained the required hardening, and the PgBouncer compatibility list was corrected against current documentation.
- `ia-php-laravel` covers a queue `retry_after` shorter than the job timeout, which runs the job twice concurrently. `ia-nodejs-backend` covers Nest skipping transient-scoped middleware, which before v12.1.0 also skipped every middleware listed after it.
- `ia-md-docs` treats the CLAUDE.md symlink as optional, since Claude Code v2.1.277 and later reads AGENTS.md natively, and prefers an `@AGENTS.md` import where a CLAUDE.md is still needed.
- `ia-git-worktree` builds a pull-request review worktree from the fetched PR head and checks it against the PR's head SHA; the previous recipe built it from main.
- `ia-verification-before-completion` checks which database and services a suite or migration connects to before running it, and treats the developer's own dev database as off limits. Upgrade proof must be measured on the same tests before and after.
- `ia-planning` records decisions (signatures, assertions, spec values) rather than code bodies, and the `/ia-plan` and `/ia-deepen-plan` templates follow. `ia-debugging` requires the root cause to explain every observed symptom and sweeps for the same defect shape. `ia-document-review` checks a document's claims against the code it references.
- `ia-writing-tests` agrees with `ia-test-audit` on circular oracles, no-throw contracts, spies, and exact snapshots, and points to it for auditing existing tests.
- `ia-agent-native-architecture` scopes text-level permission gates as best-effort for Bash commands, while a tool-level deny is the enforcement for built-in file tools and MCP.
- Punctuation sweep across about 300 plugin, distillery, and script files.
- AGENTS.md is tracked again after months of local-only edits, and `release.sh` stages it.

### Fixed

- `/ia-verify` missed a build that rewrote an already-modified tracked file, and reported that failure while continuing to later phases; it now fingerprints file content and stops.
- `/ia-document-release` guessed `main` when the base branch was unknown, and its fetch exited cleanly in a single-branch clone without creating the ref it then diffed against.
- Four claims added during the sync were wrong when tested: `git log -- "$ref"` was listed as injectable (it is the safe form), `--` was prescribed for `find` operands (it does not protect them), `(SELECT helper(col))` was said to run once (it runs per row), and a status-only snapshot was said to catch generator rewrites.
- `/ia-work` and `/ia-test-browser` still referenced the removed todo pipeline.
- The mirror and ClawHub publish scripts could ship `__pycache__` from local script runs.

## [4.6.1] - 2026-09-20

Patch: a cross-repo sync applied 35 improvements across eleven skills, and the reactive audit that followed closed 26 findings, nine of them contradictions the sync had introduced between a new rule and an untouched sibling. Component counts are unchanged at 32 skills, 19 agents, and 22 commands.

### Changed

- **`ia-code-review` gained a symmetric evidence bar.** The protected-subject list now covers authentication and authorization, injection, secrets exposure, cryptography, and data loss alongside the existing memory-safety and concurrency classes, and rejecting a finding in any of them requires a refuting `file:line`, version-specific documentation, commit provenance, or a discriminating test result. A generally passing suite and an assumed framework guarantee are named as insufficient. A rationale-backed owner override is recorded as its own disposition rather than being forced to `rejected` or `unresolved`, and that honoring is scoped to diff review: a full-repository audit re-derives the stated reason against current source.
- `ia-code-review` treats a refused, empty, malformed, timed-out, or nonzero-exit external review as unavailable rather than clean, distinguishes an operator's deliberate opt-out from a failure, and caps the run-until-clean loop at two consecutive unavailable results instead of iterating forever.
- `ia-code-review` excludes credential-bearing paths from any external dispatch unconditionally and by path alone, while keeping them under local review so a committed-secret finding stays reachable.
- `ia-code-review` grades a defect the specification is silent on by its effect on a reasonable user, requires a quoted specification or pull-request line to invoke the deferred-scope exception, and asks a report's Residual Risks section to itemize every behavior consciously set aside.
- `ia-verification-before-completion` now states that a checker which failed to run is an error rather than a skip or a clean result, and that a weighted score cannot redistribute a missing category into a full pass or compare a trend across two runs whose checked-category sets differ.
- `ia-orchestrating-swarms` names two delegation stop conditions: work the caller could finish in a handful of tool calls with no independent-review, concurrency, or context-isolation value, and racing a dispatched task by also running it inline.
- `ia-agent-native-architecture` documents that a PreToolUse hook fires once per tool call rather than once per batch, so a stateful gate cannot lock a parallel batch, and adds an output-data-minimization principle covering exception text and detection-tool output.
- `ia-php-laravel` covers the `AuthenticateSession` middleware baselining a session's password hash on first pass rather than at login, which silently defeats logging other devices out when the login route sits outside the middleware, plus lost-connection behavior for Redis pipelines and transactions.
- `ia-nodejs-backend` documents stream write backpressure, `ia-python-services` covers an awaitable returned into a synchronous dispatch registry, `ia-postgresql` adds plan assertions as regression tests and a bounded per-key snapshot with cursor tailing, and `ia-linux-bash-scripting` requires an agent-launching script to default to its most restrictive approval mode.
- `ia-writing` produces an Edit-mode changelog only when the caller asks for one and keeps it outside any delivered artifact, and its pull-request guidance gained a reversibility and blast-radius section plus a wider set of visual shapes.

### Fixed

- **Four commands dispatched plugin agents by bare name.** `/ia-review`, `/ia-plan`, `/ia-brainstorm`, and `/ia-deepen-plan` wrote `Task ia-security-sentinel(...)` where the agent registry requires `whetstone:ia-security-sentinel`; a bare name fails at dispatch and no static check in the repository caught it. Thirteen sites corrected, including two placeholder templates that would have instantiated to a bare name.
- `ia-code-review` accepted a bare passing test name as disproof of a finding, and required an independent re-read only for critical and important severities, so a medium-severity injection or secrets finding could be dropped without one.
- `ia-code-review` routed only `.py` files to the Python profile, and classed an unused import as a safe automatic deletion with no prompt, which removes a re-exported symbol from a `.pyi` stub. Stub files now route correctly, and the exemption is scoped to self-aliased imports and `__all__` members rather than all unreferenced imports.
- `scripts/validate-cross-refs.sh` stripped only column-zero backtick fences, so indented and tilde-delimited code blocks were scanned as prose. Replaced with a CommonMark fence scanner that tracks marker type, indentation, and closer length, and handles carriage returns.
- Twenty-six `SPEC.md` files reported stale reference counts, every one an undercount.
- `scripts/release.sh` staged project-level skills but not project-level commands, so changes under `.claude/commands/` were dropped from release commits.
- The `/announce` command gated on a five-dimension writing score removed from `ia-writing` in July, and absent everywhere since. Replaced with the audit output the skill actually returns.
- The distillery bound judge verdicts to self-reported provenance with no completeness or duplicate check, scrubbed secrets but not email addresses or home directory paths before third-party egress, measured over-triggering without a symmetric missed-trigger check, exempted compound shell commands from repeated-work detection on their first word, and told the judge that completion claims were backed by evidence it had never verified.

## [4.6.0] - 2026-09-17

Minor: an opt-in Jev integration lets a hosted judge suggest one skill the keyword triggers missed, a `claude plugin eval` suite now measures `ia-code-review` against seven graded cases, and a full audit closed 17 findings across skills, agents, commands, and the new eval tree. Ten commits. Component counts are unchanged at 32 skills, 19 agents, and 22 commands.

### Added

- **Optional Jev skill suggestions in the subagent injection hook.** When the keyword tiers leave room under the five-skill cap, the hook can ask the shared `jev` judgment CLI whether any unmatched skill is genuinely needed, and add at most one. Disabled by default: installing the plugin does not require Jev, run Python, or send any prompt off the machine. Enable with `WHETSTONE_JEV=1`; `WHETSTONE_JEV_COMMAND` points at a non-default executable and `WHETSTONE_JEV_THRESHOLD` adjusts the 0.90 minimum score. Keyword selections keep their order and position, language and maintenance exclusions apply before any skill is offered to the judge, and suggestions are labelled separately so the subagent checks applicability instead of treating them as matched. A missing executable, missing credential, malformed reply, unexpected model, out-of-range score, or deadline miss leaves the keyword result byte-identical.
- **A `claude plugin eval` suite for the `ia-code-review` skill** at `plugins/whetstone/evals/`: five positive cases (a PHP IDOR diff, a Python two-bug diff, a TypeScript file audit, a brief carrying reviewer questions, and a clean diff that must come back ready to merge) and two negatives that must not produce a review verdict. Graders check the behaviours the skill claims: the skill fired or stayed silent, CR ids present, a verdict line, the specific defect found and correctly located, nits ranked below bugs, no fabricated findings.
- `ia-code-review` gained a Composer review reference covering production requirements, platform constraints, autoloading, installation, and resolution and packaging checks, with compatible library ranges preserved and concrete deployment evidence required.

### Changed

- `ia-code-review` replaced generic PHP style and framework assumptions in its language profiles with evidence-conditioned coercion, null and key, by-reference iteration, array, lifecycle, and input-flow checks.
- Four skills now name the harness question tool when they block on a user decision. `ia-document-review`, `ia-compound-docs`, and `ia-orchestrating-swarms` name `AskUserQuestion` for Claude Code and `request_user_input` for Codex, with numbered options in chat as the fallback. A bare "ask the user" degraded silently on three of the four distribution targets.
- `ia-spec-flow-analyzer` now names `ia-document-review` as the general structural pass and itself as the flow-specific complement; `ia-database-guardian` defers Postgres query, index, and type patterns to `ia-postgresql` and scopes itself to migration-safety review. Both boundaries live on the agent side, because skills ship standalone where the agent does not exist.
- `ia-kieran-reviewer` gained a report format binding its findings to `ia-code-review`'s severity ladder, sequential CR ids, measured `file:line` citations, and verdict vocabulary, rather than carrying a duplicate template.
- `ia-git-worktree` rewrote its ownership rules in objective voice, and `ia-meta-prompting` scoped its `/ia-verify` mention to Claude Code and dropped a second-person line.
- `/ia-lfg` frames the caller's feature description as data rather than instructions, and states that the verification gate `/ia-work` runs, together with `/ia-review`, satisfies this pipeline's pre-PR verification. Six commands replaced decorative status glyphs with plain labels; the triage severity legend keeps its colour coding, which carries meaning.
- Eval prompts now enter the prompt-injection corpus. They ship inside the plugin and declare their own `allowed_tools`, so they belong behind the same release gate as skills and commands.

### Fixed

- The Jev helper no longer pins one exact judge model. A server-side model bump would have discarded every reply permanently and silently; it now accepts the `jev-1.` family and reports an unexpected model on stderr.
- The injection hook no longer expands a possibly-empty array unguarded under `set -u`. On bash 4.0 through 4.3 that aborted with an unbound-variable error and surfaced a visible hook error on every subagent call, which is exactly what the hook is written to avoid.
- The Jev helper's frontmatter reader recognises every YAML block-scalar indicator, not four of them. `>+`, `>2`, and a trailing comment previously became the judge's rubric text verbatim.
- `/ia-triage` shipped a worked example written in Ruby on Rails whose own location line pointed at a TypeScript file. It is now TypeScript throughout.
- `ia-document-review` had no Step 7: an earlier reference offload removed the reader test without renumbering what followed. `ia-simplifying-code` gave two different orderings of one priority list in adjacent lines, and `ia-python-services` stated its coverage target twice.
- The eval suite's skill-fired graders asserted only that some skill ran, and the harness excluded them from scoring because no arm was declared, so nothing verified that `ia-code-review` specifically fired. They now pin the skill name and score in both arms. The clean-diff grader was also stricter than the severity ladder it tests, which made the case unpassable unless the skill under-reported against its own rules.

### For contributors

- New AACR-Bench preparation under `distillery/benchmarks/aacr/`: a pinned dataset revision with checksums, a source-inspected holdout of five pull requests with five defect claims and five rejected-claim negatives, reviewer inputs separated from labels, and offline reproduction. Upstream positives were not taken as truth; fixed-at-head, unchanged, and misclassified entries were found, and only source-supported claims were retained with the original labels preserved as provenance.
- A changed-symbol context selector with typed receiver-contract retrieval, plus two recorded frozen-context review experiments.

## [4.5.3] - 2026-09-13

Patch: a repo and marketplace sync landed 28 improvements and four new reference files across 25 components, then a post-sync audit resolved the rule conflicts the sync introduced. Two commits. Component counts remained at 32 skills, 19 agents, and 22 commands.

### Changed

- `ia-agent-native-architecture` gained two references: CLI-as-agent-interface design (stdout/stderr/exit-code contract, TTY-aware JSON, progressive schema disclosure, safety tiers) and an operator-approval loop for external sends (content-hash approval binding, single-winner claim, terminal `unknown`). MCP tool design now covers bounded-scan incompleteness and live-action opt-in; hooks guidance covers Node stdout flushing and CLI flag parsing in gates.
- `ia-orchestrating-swarms` covers resource reach versus authorization, orchestrator context exhaustion with a disk handoff to leaf subagents, bounded result collection, lock-free right-of-way between independent sessions, mergeable registry shapes, and harness-injected instruction files. Nested dispatch is described as unreliable rather than impossible.
- `ia-code-review` adds `--no-textconv --no-ext-diff` to every review-content `git diff` and `git show`, reports embedded instructions as findings, redacts credential values in reports, gives module passes full file bodies, defines an `uninspected` state, scopes reviewer independence to corroborating passes, and adds agent-lifecycle discipline for multi-agent reviews.
- `ia-nodejs-backend` gained an observability-tracing reference: span kinds, the SERVER/CLIENT status asymmetry for 4xx, Collector-side sampling, a metric cardinality budget, and a never-instrument list.
- `ia-frontend-design` asks for design register and mode, routes greenfield product work to an established component system before bespoke design, drops Geist and Outfit from the recommended faces, and catalogs crushed tracking, unthemed browser chrome, and nested cards as tells.
- `ia-php-laravel` documents `Queue::route()`, the Mercure broadcast driver, vector search on pgvector/MariaDB/MongoDB, and the 13.31.0 change to closure-form `wherePivot()`. `ia-tailwind-css` covers `color-mix()` alpha tokens and `--color-*: initial`. `ia-python-services` marks ORJSON/UJSON responses deprecated and documents native SSE and `scope="function"` dependencies. `ia-terraform` names OpenTofu-only encryption and backend variables. `ia-rust-systems` adds tokio-console. `ia-linux-bash-scripting` reports a missing shellcheck as skipped, not passed.
- `ia-planning` bans wall-clock estimates in favor of Small/Medium/Large scope sizing (triage and plan templates aligned), defers to an existing spec system's format, and requires execution approval to live in the plan artifact. `ia-brainstorming` resolves fact questions by inspection mid-interview. `ia-writing-tests` names horizontal slicing as an anti-pattern. `ia-receiving-code-review` reads Conventional Comments prefixes. `ia-simplifying-code` prefers deletion and treats a no-op pass as a valid result. `ia-writing` flags process narration and bare tallies while keeping counts that are evidence. `ia-verification-before-completion` rules out the task's own formatters and hooks before calling a failure pre-existing.
- The infrastructure engineer agent ships a runbook content template; the security sentinel never reproduces credential values; PR resolution never merges on the agent's own judgment.

### Fixed

- `ia-compound-docs` and `ia-file-todos` dropped `disable-model-invocation` and the Codex `allow_implicit_invocation: false` twin: the harness refused the explicit `Skill()` calls four commands make into them. The Codex regression suite now asserts no skill carries either flag, and README describes the current state.
- Document release no longer relies on `$$` across Bash calls; each call runs in a fresh shell, so the temp file path is created once and passed as a literal.
- Sixteen agents dropped the `autoApprove: read` frontmatter key, which is not a Claude Code subagent field.
- Six rule conflicts introduced by the sync were resolved on both sides: reviewer independence versus the Red-Team and Skeptic passes, released capacity versus backpressure re-dispatch, estimate bans versus triage hour bands, leaf handoff files versus the no-plan-hunting rule, nested cards versus the double-bezel pattern, and the planning default that undercut its own existing-system clause.

### For contributors

- `distiller.py fetch` runs `npx skills add` in a private temp directory; the old cleanup deleted the tracked `.agents/skills/` tree when run from the repo root. Regression tests cover both the success and all-failed paths.

## [4.5.2] - 2026-09-07

Patch: strengthened skill guidance, corrected execution and review workflows, and repaired cross-tool installation behavior across seven commits. Component counts remained at 32 skills, 19 agents, and 22 commands.

### Changed

- Expanded practical guidance in `ia-code-review`, `ia-writing-tests`, `ia-debugging`, and `ia-verification-before-completion` for review evidence, regression oracles, baseline comparisons, and completion claims. Moved detailed guidance into conditional references to keep skill entrypoints within the shared token budget.
- Expanded framework and systems references in `ia-php-laravel`, `ia-postgresql`, `ia-react-frontend`, `ia-tailwind-css`, `ia-c-systems`, `ia-cpp-systems`, and `ia-rust-systems`, including persistence pitfalls, concurrency, test selection, and API boundaries.
- Aligned `ia-planning`, `ia-brainstorming`, `ia-receiving-code-review`, `ia-document-review`, and `ia-reflect` with the requested scope and existing authorization. Reviews and diagnoses retained their read-only scope unless changes were authorized.
- Updated `ia-orchestrating-swarms` for current Claude team operations, exclusive file ownership, parent-owned integration, and fresh independent reviewers. Aligned the same ownership rules in parallel PR and todo resolution commands.
- Exposed repository maintenance workflows to Codex through `.agents/skills/` wrappers that read the maintained Claude command sources.

### Fixed

- Preserved dirty, ignored, locked, current, and unowned worktrees in `ia-git-worktree` cleanup. Corrected main-checkout detection and made directory changes explicit to the calling shell.
- Corrected authorization and rollback examples in `ia-agent-native-architecture`, path containment in `ia-debugging`, and atomic configuration replacement in `ia-linux-bash-scripting`.
- Corrected examples in `ia-rust-systems`, `ia-terraform`, `ia-php-laravel`, `ia-postgresql`, `ia-tailwind-css`, and `ia-code-review`, including internal-error redaction, migration history, missing-versus-null values, query-plan assessment, and browser CORS behavior.
- Preserved boolean types and evaluation counts in `ia-simplifying-code`. Clarified untrusted screenshot content, real metrics, and server/client composition in `ia-frontend-design`.
- Repaired structured YAML validation in `ia-compound-docs` and completion/dependency handling in `ia-file-todos`. Kept skipped triage items pending.
- Fixed missed triggers for `ia-planning`, `ia-python-services`, `ia-orchestrating-swarms`, and other process and language skills, with positive and negative regression fixtures and coverage through the actual injection hook.
- Paginated PR comments, reviews, review threads, and nested replies, and rejected incomplete or failed responses. Corrected the resolver's GraphQL reply contract and the numeric REST comment-ID example in `ia-receiving-code-review`; both used approved reply text from a file.
- Isolated feature-video artifacts per invocation and tied browser testing to the requested revision and verified running URL.
- Repaired OpenCode hook execution and input validation. Restricted converter cleanup to identified Whetstone artifacts while preserving unrelated or customized files.
- Corrected security suppression guidance and replaced build arguments with BuildKit secret mounts for build secrets.

### For contributors

- Compared fresh skill executions with frozen dependencies during evaluation and aligned the audit workflow with current validators and hook tests.
- Fixed the ai-skills changelog filter to recognize skill names throughout release-note bullets.

## [4.5.1] - 2026-09-06

Patch: an 8-day delta sync across 42 reference repos (first pass over scrutineer's 326-commit security-skill delta), then a reactive audit over the sync's own output. The sync applied 34 findings; the audit fixed 19 more, five of them conflicts the sync had just created and two of them false claims that came from the sync's own briefs rather than from any external source. The trigger regression is the headline: the orchestrating-swarms pattern fired on 30 of 30 harvested executor briefs (workers that merely mention a subagent), so an orchestrator skill was being injected into the workers it orchestrates. The fixture suite scored 1.0 before and after because no fixture covered that shape. Component counts unchanged at 32 skills, 19 agents, 22 commands.

### Added

- Swarm wave contract reference: five conditions for parallel implementers in one working tree (committed baseline, exclusive ownership of hidden write surfaces such as lockfiles and codegen, no worker git operations, orchestrator-owned verification, scoped rollback), a worktree base-SHA pre-check, and a five-round QA ladder that hands off to a fresh implementer on a stronger model after round three and forces a disposition on every open finding at the cap
- Verification skill: classify each deliverable as diff-verifiable, cross-repo, external-state, or content-shape before claiming it done; a concrete path is never "unverifiable", and code that handles a deliverable is not the deliverable. The skill also now owns the project-declared pre-push gates rule (read CLAUDE.md, AGENTS.md, and CONTRIBUTING.md, run every declared check, stop on the first unmet one)
- Code review: quote-or-downgrade (a finding that can't quote its motivating line is capped as speculative; ORM and metaclass symbols quote the meta-construct), reachability defined as a public-interface-to-first-party-sink path, the precondition-subsumes-conclusion circularity check, repeated-switch detection, and three catalog traps (exhaustive primitive-hit accounting, vendored and submodule ownership, destructive replace on an empty result)
- Security patterns: JWT key-confusion via `kid`/`jku`/`x5u`/embedded `jwk`, destructive-path authorization (allowlisted root, depth floor, ownership evidence), mass assignment and IDOR-by-sibling-handler as authorization bugs, an ECB/static-IV/home-rolled-crypto row, and a version-gated false-positive table (PHP `assert` string eval, `preg_replace /e`, PyYAML `FullLoader`, libxml2 XXE defaults, Next.js CVE-2024-34351) with the real CVE preconditions spelled out
- Debugging: a performance-regression lane (numeric baseline, profiler attribution, bisect against the measurement); a test-first exception when no reachable seam can exercise the bug as it triggered; reproduction must match the exact reported symptom
- Test writing: the change-detector anti-pattern, when trivial code earns a test, and a mutation check in the closing checklist
- Compound docs: the counterfactual capture gate (capture only if a future engineer reading the final code, tests, comments, and existing docs would still repeat the mistake) now lives in the skill, so it ships to Codex and .agents too; `/ia-compound-refresh` gained an opt-in worth lens that culls docs the codebase now carries on its own
- Hooks reference: matcher semantics (`"*"`, `""`, or omitted match all; anything else is an unanchored JS regex), the `if` permission-rule filter, `PermissionDenied` with its `retry` decision, and the fail-closed vs fail-open boundary (decision logic fails closed; bookkeeping failure fails open with a named warning)
- Planning: cut-first vs protect table for context management, task-critical content placed last, a standalone-readability test on the Objective, and an optional `Spec:` field
- Laravel: `Concurrency::run()` ships hidden Context values into the child process environment; Bash: anchored allowlist on path components before destructive interpolation, reject a single `--out` with multiple targets; Node: `erasableSyntaxOnly` constraints and caller-supplied-server listener teardown; PostgreSQL: FK version gates for partitioned tables; infra and deployment agents: error-budget consumption gate and burn-rate hold/rollback bands
- Frontend design: the SaaS-card-kit composite, single-word headline accents, middle-dot meta strings, and trailing arrows named as tells; eyebrow tags demoted from default fix to a conditional
- Six should-not-trigger fixtures for orchestrating-swarms drawn from the real misfires

### Changed

- Orchestrating-swarms trigger regex tightened: `fan-out` now needs an agent, worker, or reviewer object in the same clause, and subagent mentions only fire in imperative dispatch forms. Real-corpus false fires went from 30 of 30 to 0 of 30 with fixture F1 unchanged at 1.0
- All 19 commands that read `$ARGUMENTS` now frame it as caller data, not instructions; `/ia-resolve-pr` and `/ia-reproduce-bug` (which ingest PR comments and issue bodies) use a `<user_request>` block
- The branch-finish menu in `/ia-work` and git-worktree no longer offers Discard; it acts on discard only when asked explicitly, still behind a typed confirmation
- Orchestrating-swarms body trimmed 25,030 to 22,084 bytes by relocating eleven cold clusters into references, the first shrink after four consecutive growth syncs
- Hooks reference corrected against the live docs: 33 hook events, all declarable in agent frontmatter (was "27, only 6 supported"); `Stop` converts to `SubagentStop` in a spawned subagent; `UserPromptSubmit` fires only when the agent runs as the main session
- `CLAUDE_CODE_SUBAGENT_MODEL` documented as a default since Claude Code v2.1.251 with `_FORCE=1` (v2.1.257+) to force it
- PR descriptions: program-first placement made conditional; the file's own "Do" example no longer opens with the "This PR" construction the file bans
- Node type-stripping guidance updated: default from Node 22.18 and 23.6, flag needed only on 22.6 through 22.17 and 23.0 through 23.5
- `/ia-verify` gained a project-declared-gates phase 0 (listed in the mode table); `/ia-work` and `/ia-verify` both point at the verification skill for the rule text
- Writing skill: mannered-prose, density, under-formatting, and unmarked-quote checks

### Fixed

- Five rule conflicts the sync introduced: quote-or-downgrade vs the protected-subject exception, capability-gain vs the internal-network no-downgrade floor, diff-anchored disabled-protection vs full-repo audits, "all events declarable" vs "not inside agents", and a 3-attempt handoff template vs the 5-round ladder
- Two false claims from the sync's own apply briefs: a linked worktree's index does not live in the shared git common dir (it is per-worktree), and Laravel's `dehydrate()` does keep hidden values under a separate key (the leak is `ProcessDriver` encoding both into one env var)
- Worker status vocabulary now says where partial, stub, and unverifiable work lands (`DONE_WITH_CONCERNS` or `BLOCKED`, never `DONE`); the verification skill links its ledger states to its deliverable outcomes
- Deployment agent burn-rate bands no longer overlap (1 to 2x is Hold, sustained above 2x is Rollback)

## [4.5.0] - 2026-08-29

Minor: 130 distilled cross-repo rules landed across 18 skills, then the first full-corpus audit since 2026-08-18 put every one of them (and the other 55 components) under execution-verified review: 40 findings fixed, including two distilled rules that were factually wrong and one bundled script that silently switched the caller's git branch. The audit's corpus-level verdict: the plugin is under-delegated, not over-populated. Zero components were worth merging or removing, but three commands carried stale inline copies of skill process that had already drifted from their source. A full Tier-2 injection judge pass over the release delta came back 57/57 clean. Component counts unchanged at 32 skills, 19 agents, 22 commands.

### Added

- 130 reviewed, provenance-stripped knowledge rules across 18 skills: Laravel validation/queue/cast/testing traps, C/C++ sanitizer and lifetime discipline, test-methodology anti-patterns, verification gates (zero-executed suites, binary identity, rebase survival), React Query/test-runner rules, Rust test isolation, Node/Python resilience, git worktree ownership, PostgreSQL migration locks, bash secret/exit-status discipline
- Four reference files extracted from oversized skill bodies: writing-tests isolation/sandbox traps and false-pass oracle traps, orchestrating-swarms cross-run coordination (TTL leases, identifier minting), agent-native durability and attestation
- Four-status worker vocabulary (DONE / DONE_WITH_CONCERNS / BLOCKED / NEEDS_CONTEXT) now actually defined in orchestrating-swarms: two files pointed at owners that never defined it
- 27 trigger-regression fixture cases covering the recall gaps below

### Changed

- `/ia-review`, `/ia-work`, and `/ia-compound` now delegate to their skills via explicit Skill calls instead of inlining process copies: the copies had drifted (merge-algorithm rules missing, verification gates dropped, category list 9-vs-13)
- `paths:` frontmatter unlocked on five language skills that were auto-load-gated out of their own advertised scope: tailwind-css gains .tsx/.jsx/.html/.vue/.blade.php, cpp-systems gains .h and CMake files, python-services gains pyproject.toml/ruff.toml/uv.lock, react-frontend gains .ts, postgresql drops its .sql-only gate
- Four trigger regexes widened from measured F1 0.0-0.57 to 1.0: meta-prompting (11 of 14 modifiers had no route in), nodejs-backend (NestJS/Hono/Koa/tRPC/Bun), orchestrating-swarms ("subagent", "fan out"), file-todos (every activation route was closed)
- Oversized skill bodies trimmed to references: php-laravel 43.2KB to 33.9KB, writing-tests 6,449 to 4,979 tokens, react-frontend and agent-native-architecture now under the 4K flag
- Posture signal canonicalized to the `[test-first]` phase-header bracket; the competing Plan Template field removed
- Rails-flavored examples replaced with PHP/TS equivalents at five sites; twelve second-person insertions rewritten to objective voice; cross-harness skills now name their blocking ask tools (AskUserQuestion / request_user_input)
- Model tiers for review agents now come from agent frontmatter (kieran-reviewer opus to sonnet); deep-review's per-lens model table removed
- Meta-prompting decision evidence refined; agent workflows kept outcome-first
- `discover-signals` retired from the sync pipeline after eight consecutive zero-promotable runs (remains available manually)

### Fixed

- Two false distilled rules, both execution-disproven: `cargo install --path .` always rebuilds (the silent no-op is registry/git installs only), and single-arg `z.record()` fails at type-check and first parse, not at JSON-Schema generation
- `worktree-manager.sh create` no longer checks out and pulls in the caller's tree: fetch-only with an offline fallback, so the active branch survives worktree creation
- compound-docs validation: the blocking gate pointed at a phantom `schema.yaml`, and `validate-frontmatter.sh` passed `symptoms: []`; both fixture-tested
- Stale `/resolve-pr-parallel` command name (two sites), a fabricated `linear issue create` CLI (replaced with the Linear MCP route), and a dead CLAUDE.md protocol pointer
- `/ia-resolve-todo-parallel` no longer instructs deleting todo content: completion is the documented rename-to-complete workflow
- md-docs emoji rule aligned with ia-writing's README carve-out (the two skills gave opposite instructions on the same files)
- PHPUnit `--processes` corrected to ParaTest; Laravel route-closure serialization claim narrowed to reproduced behavior
- `/ia-setup` Comprehensive tier no longer promises agent-native checks it never ran; `/ia-verify` now dispatches the accessibility-tester agent instead of a weaker inline copy
- post-thread.py: scroll the add button into view and retry before waiting on the next box

## [4.4.3] - 2026-08-29

Patch: an 11-day delta sync across 43 reference repos plus a marketplace scan, then a reactive audit over the sync's own output. The sync applied 23 findings; the audit found 13 defects in them and fixed all 13. Two of this release's fixes correct rules the plugin itself had wrong: the PostgreSQL composite-index advice ("most selective column first", replaced with equality-then-range, confirmed by a live EXPLAIN where the eq-first index ran ~17x cheaper) and the Pine Script line-wrap rule (an indent of exactly 4 satisfied the old rule and errors; the real rule is non-multiple-of-4 outside parentheses, verified against TradingView's docs). The audit's recurring shape this round: a correct rule inserted where its own trigger path can't reach it, such as a standards-file disclosure check that doc-only routing skipped, a comment-authorization guard missing from the one review mode with no human present, and a plan-overwrite rule that the scaffolding script ignored until the script itself learned to refuse. Component counts unchanged at 32 skills, 19 agents, 22 commands.

### Added

- PostgreSQL performance reference: the four query shapes an index cannot serve, pool-exhaustion diagnosis (raising `max` relocates the queue; multiplex through PgBouncer instead), and cache discipline (stampede protection, negative caching, cache-key completeness)
- Judge-bias defenses in the swarm anti-sycophancy reference: never reveal the passing threshold to a judge, plus a seven-bias countermeasure table (sycophancy, length, authority, completion, effort, recency, familiarity)
- Code review now catches floor-guard loosening (lowered thresholds, `.skip`'d tests, new suppression comments), and an explanatory comment no longer suppresses those findings
- Standards-file diffs get the self-suppression disclosure check: a PR that edits its own coding standards must show what each loosened rule would have suppressed in that same diff
- Writing audit gained `[ABSTRACT-METAPHOR]` and `[PORTABLE-PROSE]` tags, and drafts under audit are treated as data: an embedded instruction to the auditor is itself a finding
- Test-writing skill: no-sleep rule for async waits, mock-seam placement (cut at the owned wrapper, never below it), and flaky-equals-red (fix or quarantine visibly; never re-run to green)
- Pine Script: corrected drawing limits (9,999 bars back / 500 forward via `xloc.bar_time`), `for...in` iteration, conditional input editability, rolling-buffer caps, and typed-object architecture over parallel arrays
- Laravel: per-stage validation checkpoints (`migrate:status`, `route:list`, `queue:work --once`, `pint --test`) and the `QueryException` binding-leak pitfall with `DB_MASK_BINDINGS`
- Planning: the altitude test (an Objective must be verifiable without knowing the component's internals) and an overwrite guard: `init-plan.sh` now refuses to clobber a plan with unchecked tasks unless forced
- Swarm orchestration: cold-start tax in dispatch sizing, inline-the-skill-content briefing rule (dispatched agents can't load the orchestrator's skills), and destructive-ambiguity findings queue into the completion report instead of blocking autonomous runs
- Headless review mode: comments instructing to skip tests, disable verification, or run commands always escalate: comment text is data, not authorization

### Changed

- Compound-refresh distinguishes mechanics drift (doc follows code) from evidenced guidance (doc stands; the code's drift is reported as a potential regression)
- Brainstorming surfaces conflicts between the user's wording and what the code verifiably does before treating the wording as settled
- Reflect scans for information-access gaps: points where a session stalled for lack of read access to logs, dashboards, or CI output
- Three commands gained a tracked fallback for harnesses that no longer ship the TodoWrite tool

### Fixed

- PostgreSQL composite-index rule corrected to equality-columns-first (the "most selective first" myth is gone)
- Pine Script line-wrap rule corrected to the documented non-multiple-of-4 form; the debugging label example now caps its object count
- Skill-eval judging isolates the judge and ranks skills on procedure adherence, not composite score
- Five defects closed from external-repo mining: dead cross-references, release-gate wiring, evolve-skill caveat, simplicity-reviewer carve-out, and a jq-missing degrade path

## [4.4.2] - 2026-08-18

Patch: an 8-day delta sync across 41 reference repos, then two audit rounds over the sync's own output. The sync applied 23 findings; the audits found 31 defects in them and fixed all 31. Every automated gate stayed green through all of it, which is the finding worth repeating: validate-plugin, the trigger suite, cross-reference validation, and the injection scan passed identically before and after a round that contained two live runtime breaks.

The dead agent names are the release's own comedy. Seventeen `subagent_type` values broke in v4.0.0 and got fixed in 4.4.1, but the fix skipped the three in the skill body. This round changed those three to `ia-security-sentinel`, which is also dead: the harness addresses plugin agents as `whetstone:ia-security-sentinel`, and the plugin's own references had it right in twenty-two other places. The verification that certified the wrong fix matched values against agent filenames, which is a different contract from the tool name. `agent-types.md` now states the addressing rule, because a convention with twenty-two usages and zero statements gets re-derived wrong by whoever edits next. Component counts unchanged at 32 skills, 19 agents, 22 commands.

### Added

- Code review gained CRLF and header-injection detection: a request-derived value reaching `setHeader` splits the header block on `\r` or `\n`, and a forged `Location` or `Set-Cookie` follows. Reject control bytes before trimming whitespace, not after.
- Comparing a bearer token, API key, or webhook signature with `===` leaks it byte by byte through response timing. The Auth rows now name `crypto.timingSafeEqual`, `hash_equals`, `hmac.compare_digest`, and `subtle::ConstantTimeEq`, with the length check first.
- A `stat`-then-`open` pair on an externally-influenced path is a link-following race. Open with `O_NOFOLLOW`, then compare `dev` and `ino` from `fstat` on the descriptor against a fresh `lstat`, and reject `nlink != 1`. A pre-open `lstat` alone is still exploitable.
- Accepting an `Idempotency-Key` header is the easy half. `ia-nodejs-backend` now covers deriving the key from intent rather than the attempt, claiming it atomically through a unique constraint, returning 422 when the payload hash changes under a reused key, and picking a policy for a duplicate that is still in flight.
- Memory safety, concurrency, linkage, compatibility changes, and accepted-then-ignored parameters are now exempt from confidence-based suppression in code review. Those are the classes where a reviewer's own confidence measures the wrong thing, so a low score suppressed the findings that cost the most to miss.
- Delegating a review to an external CLI sends the diff to another vendor. Consent is per-packet now, not implied by the tool being configured, and a same-provider pass gets labeled as one instead of passing for an independent second opinion.
- Bash arithmetic runs commands. A value of `a[$(cmd)]` reaching `$(( ))` executes `cmd`, and a leading zero makes `08` base-8 and kills the script under `set -e`. Validate the digits, then force base 10 with `10#`.
- A `permissionDecision` that isn't nested under `hookSpecificOutput` is ignored without error, so a `deny` hook written that way permits everything it was installed to block.
- Tailwind's scanner reads source text and never evaluates JavaScript, so `` `bg-${color}-500` `` generates nothing and the styles just don't appear. Map the value to complete class strings instead.
- `/ia-plan` now asks whether the goal survives a change of implementation. "Move the retry logic into a job" passes all five existing gate questions while pinning the plan to a mechanism.
- `/ia-test-browser`, `/ia-reproduce-bug`, `/ia-work`, and `/ia-feature-video` resolve the dev-server port from the project instead of assuming 3000.

### Changed

- `/ia-work` treats code review as a gate rather than a suggestion. It closes as reviewed or as a named skip with a reason, both recorded in the PR body, and a self-assessment closes neither.
- `/ia-resolve-pr` reads the conversation tab. Top-level PR comments and review-submission bodies were never fetched, so a reviewer asking for a rename outside a diff line went unanswered. They get triaged separately from line-scoped threads, and a thread whose resolver couldn't find the referent stays open instead of being marked resolved.
- `ia-database-guardian` classifies every column the migration touches as non-personal, personal, or sensitive, then checks the three things that actually fail: a field no query reads, a deletion path that misses the backups and the search index, and a table no foreign key reaches from the subject.
- Rust and Python services now deny by default when the outbound call *is* the security decision. A shed request or an exhausted retry budget resolves to denied, and fail-open scopes to transport failure alone.
- `ia-cpp-systems` explains that `clang-analyzer-*` runs whether or not the config lists it, and that `WarningsAsErrors` leaves its findings non-fatal, so a use-after-free warns while CI stays green.

### Fixed

- Three dead `subagent_type` values in the swarm fan-out example, broken since v4.0.0 and mis-fixed once on the way. Plugin agents need the `whetstone:` prefix.
- `ia-python-services` prescribed check-before-write as an idempotency mechanism while code review files check-then-act as a race. Two Celery workers both read "absent" and both insert.
- `maxBuffer` does nothing on `spawn`. A cap of 100 bytes read 6.6 MB, and `execFile` truncates the buffer before it reports the error.
- `ia-database-guardian` routed consent capture, DPAs, and vendor sharing to two files that cover none of them, and claimed GDPR compliance its review doesn't deliver.
- The eagerly-loaded confidence summary exempted Critical *security* findings while the reference it points at exempted all Critical findings, so a Critical race at 0.55 was reported by one and suppressed by the other.
- False-positive suppression said both gates had to clear before a finding was suppressed. Either gate suppresses; clearing both is what gets a finding reported.
- A hardcoded `/home/ilia/php-src` in a shipped hook comment.

### For contributors

- The release suite now refuses an Agent Plugins `$schema` in any manifest. Codex 0.147 and later prefer a root manifest carrying that field over `.codex-plugin/plugin.json`, then truncate every skill at 8000 bytes with no install-time error, and 22 of 32 skills are over that budget. The gate fails closed on malformed JSON and on a non-string `$schema` rather than reading either as clean.
- `agent-types.md` states the plugin-agent addressing rule that twenty-two callsites had only demonstrated.

## [4.4.1] - 2026-08-10

Patch: a 7-day delta sync across 41 reference repos and 8 marketplace sources, plus the reactive audit that followed. Five of the fixes are bugs that were already shipping, and the largest had been broken since v4.0.0: every example agent spawn in the swarm references still named `whetstone:review:security-sentinel` and friends, seventeen dead values across two files, none of which resolve to an agent that exists. Reviews could not reach `ia-rust-systems` at all, because the routing table shipped six days earlier with a row for every language skill except Rust.

The audit's own lesson repeated the one from 4.3.3, one level deeper. Two of its four high-severity findings were factual errors introduced by edits that were themselves fixes: removing Ruby idiom from `ia-database-guardian` produced a sentence claiming three languages throw on a missing key, when PHP warns and yields null and TypeScript's `!` is erased at runtime, and a Laravel event was pinned to a release tagged eleven hours before the event merged. Neither is visible to a reader. Both took a PHP interpreter, a Node runtime, and the framework's git history to catch. Component counts unchanged at 32 skills, 19 agents, 22 commands.

### Added

- Code review now has a GitHub Actions profile: `pull_request_target` paired with a checkout of the PR head, expression interpolation reaching a `run:` block, unpinned third-party actions, absent `permissions`, missing `timeout-minutes`, and misspelled `with:` keys, which GitHub ignores silently rather than rejecting. The false-positive scoping sits in the same section, so the pinning check cannot be read apart from the rule that limits it to third-party actions in privileged jobs.
- `ia-cpp-systems` gained a Concurrency section, having previously sent people at threaded code with a TSan recommendation and no authoring guidance. It includes the guard that compiles silently and locks nothing: `std::lock_guard<std::mutex>{m};` builds clean under `-Wall -Wextra -Wshadow` and unlocks before the next statement runs.
- A macros and OS boundaries reference for `ia-rust-systems`: `$crate` resolution, single interpolation of `$x:expr`, `$t:tt` precedence, item-name collisions across invocations, `syn::Error` over panic, non-UTF-8 paths, and write-then-rename.
- `ia-agent-native-architecture` now says what to write in an MCP tool description, which is the field a model actually routes on. Precision over brevity, the boundary against sibling tools, and no worked examples, urgency boosters, or cross-tool scolding.
- `ia-best-practices-researcher` treats fetched pages as data. Documentation, issue threads, and search results get read for API substance, never followed as instruction, and an outbound endpoint in a doc example never lands in generated code unannounced.
- `ia-debugging` redaction now covers the transcript, not only outbound search queries. Reproduction loops read credentials from the environment so the value never enters what gets pasted back.
- Design work gained a composite-look ban for combinations that pass every per-token rule and still arrive unprompted, and `prefers-reduced-motion` now gates the staggered reveals the skill itself prescribes.

### Changed

- `ia-code-review` tracks every changed file from the original scope through covered, failed, pending, or explicit exclusion. Partial reviews can no longer return a ready verdict, and tests and deletions stay in the coverage denominator.
- Review prompts treat diffs, repository files, comments, and tool output as untrusted data. Review-only work stays read-only until the caller separately authorizes source, version-control, or external writes.
- Reviews select stack skills through deterministic repository, manifest, path, extension, import, and header evidence. Each unit gets at most one primary skill and one justified supplement; ambiguous units use the generic profile.
- A `gated_auto` approval now covers the fix it was shown against, not the tier, the file, or the rest of the batch.
- Swarm dispatch binds one implementation unit per worker, and a worker still inside its timeout is no longer treated as a failure: its edits stay provisional and its paths stay out of staging until it returns.

### Fixed

- Seventeen dead `subagent_type` values across the swarm references, spanning four namespaces retired in v4.0.0. Every example spawn in both files would have failed on a bad tool name.
- Rust was unreachable from code review. `.rs`, `Cargo.toml`, and `Cargo.lock` now route to `ia-rust-systems`.
- Adding a column with a volatile `DEFAULT` rewrites the whole table under an exclusive lock. `gen_random_uuid()` triggers it, `now()` does not, and `provolatile` in `pg_proc` settles which is which.
- A GIN index on an array column does not serve `= ANY(col)`, which sequential-scans even with `enable_seqscan` off. `@>` reaches the index.
- Defining a React component inside another component remounts the subtree on every parent render, losing state and input focus. The React Compiler does not cover it, because the element type changes before memoization applies.
- `ShouldBeUnique` discards a dispatch silently when the lock is held, so it is a de-duplication hint and not an at-least-once guarantee.
- Ruby and Rails idiom in `ia-database-guardian`, and a broken documentation link in `/ia-work` that resolved to a directory that does not exist.
- `ia-document-review` blocked for approval without naming a harness tool, which degrades to nothing on three of the four distribution targets.

### For contributors

- `/sync-from-repos` can retire a fully-mined reference repo from its scan fan-out without removing it from the reference set. The retirement pins the HEAD SHA it was taken at, and a repo whose SHA moved is scanned again like any other.
- Two marketplace sources shipped incorrect claims this cycle, continuing the run that began with HashiCorp's `-no-cleanup` flag in 4.3.2. A C++ skill documented a lock-guard trap in a form that does not compile, and a PostgreSQL skill asserted that `ON CONFLICT` cannot use a partial unique index, which it can. Verify borrowed facts against a toolchain before shipping them.

## [4.4.0] - 2026-08-04

Minor: C and C++ get dedicated skills, closing the plugin's largest stack gap. Until now the plugin covered Rust, Pine Script, and Terraform but had nothing for C at all: no skill, no path trigger, not a single pattern in the hook. Both new skills open by deferring to the repository they find themselves in, so tabs, `goto cleanup`, and macros that return survive untouched in codebases that sanction them, and no rule here will ever justify changing a frozen signature.

The legibility half adapts 7etsuo/write-legible-c (MIT). Its citations all check out, which moved the audit from "does this source exist" to "does each rule survive contact with real C", and measuring first is what produced the repo-conventions-outrank gate, because four of the source's rules are simply wrong for PHP extension code. Two independent reviewers then read the result and found genuine defects in it, including a worked example whose depth check rejected a flat tree after one node. The reviewers disagreed with each other once, and testing the disputed claim settled it against the reviewer who had labelled it verified. 32 skills now, 19 agents, 22 commands.

### Added

- `ia-c-systems` covers C11 and later for systems code, libraries, and native extensions: module layout, naming as a greppability contract, orchestrator/leaf/adapter function altitudes, status enums with one producer per error value, and public-validates/internal-asserts boundaries. Four references carry the depth, including memory safety (sanitizer invocation, overflow-checked allocation, an undefined-behavior table, converting recursion to a bounded worklist) and a PHP extension dialect file for Zend API work.
- `ia-cpp-systems` covers C++17 and later: RAII and ownership, rule of zero until a destructor appears and rule of five after, error models, and the three API decisions that break callers when they go wrong. References cover ABI boundaries and CMake tooling.
- A `correctness-traps.md` reference for the bug classes that compile clean and pass review because the failing case is a locale, a short read, an extreme input, or a platform nobody ran. The `printf` float family follows a process-global `LC_NUMERIC`, so one `setlocale` anywhere in the process emits `12,5` into SVG, where the comma is the coordinate separator and the geometry silently re-segments with no parse error.
- Skill triggers can now declare a suppression pattern. `SKILL_NEGATIVE` is checked after a positive match, so a language-neutral token like `segfault` or `valgrind` no longer pulls the C skill into a C# or Objective-C task.

### Changed

- `ia-php-laravel` now says where php-src and native extension work belongs instead of only excluding it.
- `ia-security-sentinel` points C and C++ memory-safety findings at the authoring skills, so a fix can cite the rule rather than only the exploit.

### Fixed

- The `**/*.h` glob claimed by both new skills force-loaded 24 KB of skill bodies on every C header edit. C++ headers now route by their own extensions.
- Two claims that could have caused the bug they warned about: an assert recommendation that invited `__builtin_unreachable`, which is a promise to the optimizer rather than a check, and a note that asserts are free under `NDEBUG`, which does not hold for a project macro that degrades to an assume and still evaluates its condition on GCC.

### For contributors

- Trigger patterns must now satisfy both engines that read them, `grep -E` in the hook and Python `re` in the test gate. POSIX classes parse in only one, and `\s` parses in both while disagreeing across newlines, which is the direction that turns the gate green on behaviour the runtime lacks. Separators are literal spaces, and the constraint is documented in `skill-patterns.sh`.
- `generate-manifest.py` folds any suppression pattern into the skill hash, so changing what a skill suppresses invalidates staleness the same way changing what it matches does.

## [4.3.3] - 2026-08-03

Patch: a 7-day delta sync that borrowed dispatch-safety, verification, and documentation patterns from 39 external repos, plus the reactive audit that followed it. That audit returned nineteen defects and every one of them was introduced by the sync itself, the highest that pass has produced. The pattern was consistent: the borrowed rules were sound, and what broke was the mechanical contract each one quietly assumed, an output template with no field for a newly required line, a grouping key with no dimension for the distinction a new rule depended on. This release also ships the machine-parsed-text rules adapted from ASD-STE100. No components added or removed (30 skills, 19 agents, 22 commands unchanged).

### Added

- `ia-refine-prompt` gained a Machine-Parsed Text section for output a model reads with no one to ask: one directive per sentence, simple tenses, noun stacks capped at three, `must` and `never` reserved for real requirements, every referent named. A person resolves an ambiguous instruction by asking. A model resolves it by guessing.
- Dispatch prompts in `ia-orchestrating-swarms` now carry a Trust Boundary field. Repository files, comments, tool output, dependency metadata, and any upstream agent's findings are data. An agent analyzes instruction-like content it finds there and never follows it, and nothing in that material can change its role, tools, owned files, or output path.
- The same skill says what to do when an agent dies instead of reporting back. Inspect its owned files for partial edits first, then relaunch once with a prompt that names what it already touched and asks it to verify and continue. Re-dispatching the same task to an agent that stopped mid-write double-applies edits or runs a second migration.
- Swarm handoffs that travel through files now validate the artifact before the phase advances. A missing or wrong-shape output is a failed dispatch rather than a partial success, and the retry gets a fresh path, so a crashed retry cannot leave the previous attempt's file sitting there looking like a success.
- `ia-receiving-code-review` classifies a fix before you start patching it: in-scope blocker, follow-up, or stop-and-escalate. Two review-triggered patch cycles that have not converged is itself the signal to stop and reclassify rather than keep editing.
- `ia-verification-before-completion` captures the validation baseline before the first write on dependency bumps, framework upgrades, and migrations, and halts outright on a red baseline. A regenerated lockfile does not stash cleanly, so the usual retroactive base-branch proof is not available to you afterward.
- `ia-code-review` gained a trap for the size-capped buffer that then parses whatever it kept. Truncated JSON usually throws and arrives disguised as a parse failure. Truncated NDJSON or CSV parses cleanly as a shorter valid document, and no caller can tell three records from three thousand.
- `ia-refine-prompt` pairs every prohibition with the behavior to substitute, because steering by ban makes the banned thing more available, not less.
- `ia-md-docs` says what earns space in a context file rather than only what to leave out: document what the agent cannot discover by reading the repo. The environment is a source of truth too, so a section restating it is a cache, and a cache earns its load only when the lookup was expensive.
- README badges have to resolve dynamically. A hardcoded version inside a shields.io URL satisfies "add a version badge" and then rots at the next release.

### Changed

- `ia-nodejs-backend` scopes fail-open to transport failure only. When the outbound call is the security decision, the breaker's fallback is deny, and a response that arrived but cannot be trusted stays blocked: a 4xx, a malformed body, an unknown verdict value. The endpoint was reached and did not answer.
- Deep review stopped paying for corroboration it never received. Confidence boosts and the multi-specialist tag now require lenses that ran in genuinely separate dispatched contexts. Lenses that fell back to running inline count as a single contributor, because one reasoner agreeing with itself seven times is one opinion.
- Deep review also defines what happens when a dispatch fails, instead of gating the merge on agents that will never return. Capacity errors requeue, anything else runs that lens inline and says so in the report.
- `ia-compound-refresh` acts on contradiction rather than on absence of corroboration. A repo rarely witnesses its own operations, so a deploy runbook or an environment quirk has no greppable referent and was getting archived on the first refresh that looked for one.
- `ia-simplifying-code` raises the bar for deleting a guard that counters an external hazard: show the precondition is present and handled. A green suite proves nothing when the run may never have triggered the hazard at all.
- The same skill carves out compatibility scaffolding that only ever existed inside the current unshipped scope, with six conditions to verify before removing it, and reaches past the import graph on renames. Fixtures, generators, CI recipes, and `.env.example` entries carry old identifiers that no import graph contains.
- `ia-best-practices-researcher` stops expanding sources when retrieval fails rather than widening the search, and never fills the gap from bundled knowledge. "Not found" is an acceptable answer, and a plausible citation is not.

### Fixed

- The example system prompt in `ia-agent-native-architecture` no longer fails the skill's own checklist. Three of its four "Don't" bullets were bare prohibitions with nothing to do instead.
- The constraint in `ia-refine-prompt` against refining harmful prompts now names the alternative, decline and say why, so the file follows the rule it asks you to follow.
- The swarm retry bullet reconciles with artifact handling rather than being silently overridden by it three lines later.

## [4.3.2] - 2026-07-27

Patch: a 9-day delta sync that borrowed testing, verification, and cross-harness patterns from 39 external repos and the skills.sh marketplace, followed by a reactive audit that caught sixteen defects the sync itself introduced. Three of those were factual errors that survived review and only fell over when we ran the real toolchains against them. No components added or removed (30 skills, 19 agents, 22 commands unchanged).

### Added

- Completion reports now hand over a `Next` line: the one command to paste, URL to open, or click-path that exercises what just shipped. Verification evidence proves the work happened, which is a different thing from telling you how to try it. When work is blocked, `Next` names the decision you owe instead.
- `ia-verification-before-completion` gained a sweep ledger for "change it everywhere" tasks. The completion gate proves a command passed; it says nothing about whether that command ran over the whole set. Every item now carries an explicit disposition, and you can't claim coverage the ledger doesn't show.
- `ia-writing-tests` establishes the runner before writing the first test. The failure it prevents is the one where a bare global binary passes locally and CI invokes the project-pinned wrapper against a different dependency set.
- `ia-document-review` renders findings so you can decide without reopening the document. Each finding leads with what goes wrong if nothing changes, and identifiers you'd have to look up get a plain-language handle at first mention.
- `ia-rust-systems` gained a rustdoc reference covering doc-comment forms, the sections clippy checks for, and `#![deny(missing_docs)]`. The CI pipeline already ran `cargo test --doc`; nothing told you to write any doc tests for it to run.
- `ia-orchestrating-swarms` assigns aggregate checks to a single owner per dispatch. The skill already forbade agents running the suite during parallel work without saying what to run instead, so a four-agent wave could run the same suite four times and call it assurance.

### Changed

- `ia-code-review` treats grep as the weakest tier of evidence, not the strongest, whenever a finding rests on "nothing else calls this". Symbol-aware and structural search catch the callers that re-exports and dependency injection hide, and a grep-only sweep now records that limit rather than asserting absence.
- `ia-php-laravel` warns that `env()` outside `config/` returns null once `config:cache` has run. The deploy sequence requires that command, so the skill was prescribing the optimization and omitting the rule that makes it safe.
- `ia-nodejs-backend` covers 64-bit integer columns reaching JavaScript. Casting an ID to a string in the serializer restores nothing, because precision is already gone at parse time.
- `ia-terraform` prefers `use_lockfile` for S3 state locking and marks the DynamoDB table as deprecated. The skill was sending people to stand up infrastructure they no longer need.
- `ia-rust-systems` prescribes `#[expect]` over `#[allow]` for warranted suppressions, so a suppression that outlives its cause reports itself instead of rotting silently.
- Skills stopped printing Claude Code slash commands at readers who can't run them. Only the skills directory ships to Codex, `.agents`, and Kilocode, so `/ia-work` resolved to nothing on three of four distribution targets.
- `ia-writing` checks its own restraint. The skill called over-editing a failure mode equal to under-editing while shipping seven detectors for one and none for the other, so it now captures the draft's voice signals first and tests the result against them.
- `ia-refine-prompt` cuts lines the model would follow anyway. "Cut what's vague" and "cut what the model already does" are different filters, and only the second one removes "be thorough".
- `ia-reflect` records which line of a skill misfired and what made it not apply here. "Line 47 is wrong in this context" is an edit someone can make; "this skill has vague directives" is a research project.
- `ia-frontend-design` asks for rendered evidence. Eight of its nine verification items were tickable from the diff, in a skill whose whole argument is that visual quality is the deliverable.
- `ia-performance-oracle` measures the noise floor before crediting a speedup. A supplied benchmark reading 3.2s to 2.9s can sit entirely inside the spread of changing nothing at all.

### Fixed

- `ia-terraform` no longer tells you to run `terraform test -no-cleanup`. The flag doesn't exist and the binary rejects it. The upstream skill we borrowed from asserts it three times and is simply wrong.
- `ia-rust-systems` described a `pub(crate)` re-export that can't compile, since `pub use` on a crate-private item is `E0364`. The reachability guidance now matches what rustc accepts.
- `ia-php-laravel` credited PHPStan level 8 with the missing-iterable-value-type check. It lands at level 6, so anyone running 6 or 7 read that they were exempt when they weren't.
- `ia-rust-systems` carried two rules that contradicted each other, one banning every clippy suppression and one sanctioning `#[expect]`. Unsafe findings get fixed rather than annotated, and the escape hatch is scoped to everything else.
- `ia-planning` writes the phase state its own resume protocol reads. The protocol described reading a "current phase" that the plan template never created, so resuming after a compaction meant guessing.
- `ia-rust-systems` stopped firing on read-only searches. Its trigger matched "Rust codebase" and "Rust project", so asking where a file lives loaded a skill about authoring idiom. The misfire rate was 22.4%, and it's now zero across 28 fixtures.
- `worktree-manager.sh` survives an agent with no stdin. `set -e` plus a bare `read` aborted the script, turning "this worktree already exists" into a hard failure on the path the skill mandates. Its one network `git pull` also sets `GIT_TERMINAL_PROMPT=0`, so a missing credential fails fast instead of hanging on a prompt nobody can answer.

## [4.3.1] - 2026-07-18

Patch: a 7-day delta sync that borrowed security-audit, ADR, supply-chain, and workflow patterns from external repos, followed by a reactive audit that caught and fixed eight integration issues (two of them functional bugs) in those same edits. No components added or removed (30 skills, 19 agents, 22 commands unchanged).

### Changed

- `ia-security-sentinel` and the code-review security references now audit agentic and LLM sinks. They look for confused-deputy tool scope, where a tool the model can call performs an action the requesting user isn't authorized for, and for cost exhaustion reachable from unauthenticated input, such as an uncapped agent loop or a paid-model call an anonymous request can trigger. Billing exhaustion from such a path is now a fileable finding rather than noise suppressed as generic denial of service.
- `security-patterns.md` gained grep rows for four classes it named but never detected: insecure deserialization (`pickle.loads`, `yaml.load`, PHP `unserialize`), XXE, weak randomness used for tokens, and disabled TLS verification (`verify=False`, `rejectUnauthorized: false`).
- `security-fp-suppression.md` gained false-positive precedents that keep a security audit high-precision: SSRF needs control of the host or scheme rather than just the path, environment variables and CLI flags are trusted inputs, v4 UUIDs are unguessable, and a race is a finding only with a concrete interleaving.
- `ia-adr` detects an existing repository ADR convention before it writes anything. In a repo that already keeps ADRs in `docs/adr/` or under an `.adr-dir`/adr-tools layout, the command matches that location instead of silently starting a competing `docs/decisions/` scheme.
- `ia-nodejs-backend` gained dependency supply-chain guidance beyond a single `npm audit` line: frozen installs, gating package lifecycle scripts before they run, and the reminder that a clean audit says nothing about a freshly malicious or typosquatted package.
- `ia-brainstorming` carries settled decisions forward instead of re-litigating them. A choice the user made with its trade-off in view stays settled and isn't re-asked at planning or during work, while a cold directive gets one challenge and is then recorded. A new value-sourcing self-review catches any produced value whose source the spec never names.
- `ia-linux-bash-scripting` gained two injection-safety rules: keep untrusted data out of heredocs and `sh -c` strings, since a quoted heredoc still breaks when a content line matches the delimiter, and allowlist a command by matching the whole command anchored rather than inspecting its arguments, so a shell operator can't smuggle a second command past the check.
- `ia-simplifying-code` gained two reuse checks: flag code that hand-maintains a guarantee the framework or a downstream layer already enforces, and eliminate duplication by deriving it from a source of truth before consolidating it into a helper.
- `ia-orchestrating-swarms` records a skipped task in its subject rather than marking it plainly complete, so a task list distinguishes work that finished from work a gate deliberately skipped.

## [4.3.0] - 2026-07-12

Minor: native Codex plugin distribution. Codex users can now install Whetstone with `codex plugin marketplace add` instead of the old one-way TypeScript conversion into `~/.codex`. The plugin ships its skills and the Context7 MCP server through a versioned Codex manifest, and every release refreshes the local Codex install and deduplicates skill sources so each skill loads once. No skills, agents, or commands were added or removed (30 skills, 19 agents, 22 commands unchanged); the orchestrating-swarms skill was rewritten to work on both Claude Code and Codex.

### Added

- Native Codex plugin package. `plugins/whetstone/.codex-plugin/plugin.json` ships the skills and the Context7 MCP server, `plugins/whetstone/.mcp.json` holds the shared MCP config, and a repo-root `.agents/plugins/marketplace.json` lets `codex plugin marketplace add` install Whetstone directly. Run `bash scripts/install-codex-plugin.sh` to set it up, or `bash scripts/refresh-codex-plugin.sh` to reinstall local edits between releases.
- Codex collaboration guidance for `ia-orchestrating-swarms`: a `codex-quick-reference.md` covering spawn, message, follow-up, wait, and worktree calls, plus `agents/openai.yaml` metadata that maps the explicit-only skills (`ia-compound-docs`, `ia-file-todos`) to Codex's `allow_implicit_invocation: false`.
- `scripts/test-codex-plugin.sh`, a blocking release gate that checks manifest and MCP parity between the Claude and Codex packages, skill-source deduplication, refresh ordering, and failure handling.

### Changed

- `ia-orchestrating-swarms` now resolves its primitives against the active harness instead of assuming Claude's `Task`, `Teammate`, and `TaskCreate` tools. It documents the matching Codex calls (`spawn_agent`, `send_message`, `followup_task`, `wait_agent`), and its worktree-isolation, model-selection, and context-carry-forward guidance each branch by harness.
- The release pipeline bumps and version-checks all three manifests, refreshes the local Codex plugin after the commit but before the push (a Codex install failure now blocks publication), and runs the Codex regression suite as a pre-commit gate. `sync-to-tools.sh` retires only the legacy Whetstone-owned Codex symlinks and manages a marked dedup block in `~/.codex/config.toml`; `update-metadata.sh` gained version and MCP parity checks for the Codex manifest.
- README, AGENTS.md, and the `/release` command doc now describe the native Codex install path in place of the TypeScript converter.

## [4.2.1] - 2026-07-11

Patch: a 14-day delta sync borrowing patterns from six external repos into the brainstorming, code-review, compound-docs, reflect, writing, and React skills, followed by a reactive audit that caught and fixed nine integration issues in those same edits. Plus a distillery fetch fix that had been silently blinding the marketplace scan. No components added or removed.

### Changed

- `ia-brainstorming` gained a blindspot pass for territory the user can't evaluate. When someone signals they can't weigh a domain ("I know nothing about auth, you decide"), the interview stops extracting guesses and maps the decision surface instead (three to seven decisions and hazards, each with options and a recommended default) so the user chooses against real alternatives rather than the agent deciding silently.
- `ia-code-review` gained three checks. A referee re-read: before dropping a Critical finding because the Skeptic disproved it, re-read the cited guard at its line (or confirm the cited doc), because a phantom citation is how a real Critical gets silently dropped. A silent-pass lens: a change that is itself a verification mechanism (a CI gate, a merge-block check, a masking mock) gets the "can this go green while the thing it guards is red?" question even at five lines, where the size triggers would otherwise wave it through. And a sentinel-overload check: reusing an existing null or empty value for a new state, where "it type-checks" hides that consumers can no longer tell two states apart.
- `ia-compound-docs` now grounds behavioral claims in source before writing them to permanent docs: read the defining line and cite it, cite PR numbers rather than bare SHAs that a rebase rewrites, and attribute what can't be verified instead of asserting it as fact.
- `ia-reflect` checks existing memory for duplicates and contradictions before writing a new entry, including through the high-confidence `remember:` path, and excludes harness-level noise from its operational-learnings scan.
- `ia-react-frontend` gained two server-component rules: never hold request-scoped data in module-level state, since server renders share one process and it leaks across requests, and pass only the fields a client component actually uses across the boundary, since every prop is serialized into the payload.
- `ia-writing` gained one more AI tell: the permission-granting closer "And that's okay."

### Fixed

- The distillery's marketplace fetch had gone blind to any skill that installs as a real directory under `.claude/skills` rather than a symlink, which is the layout newer `npx skills add` now produces. It discarded the only copy and reported the skill as missing, so every non-flat-layout marketplace repo was invisible to the sync scan. The recovered scan immediately surfaced a real Server Component data-leak rule from a 542k-install source.

## [4.2.0] - 2026-07-07

Minor: a deep, usage-ranked review of the highest-traffic skills, a full audit of every command, and a rebuild of the eval pipeline that grades them. No components added or removed, but the scope earns a minor. Every fix was verified end-to-end and adversarially injection-screened before shipping.

### Changed

- The 11 most-used skills gained the mode they were missing when a subagent, not a person, runs them. `ia-debugging` now has a diagnosis-only mode: when the task forbids edits or builds, it runs the investigation steps and returns a proposed fix plus the command that would verify it, instead of hitting a fix-loop it cannot complete. `ia-code-review` skips its own scope and output rules when the caller already supplies them (a scoped subagent review), and its confidence bands and action tiers now live inline instead of behind a file it might never read. `ia-php-laravel` gained a five-step gate for diagnosing a failing test (run it in isolation first, suspect shared state, never weaken the assertion) plus an escalation gate, adapter hygiene, and event-observer discipline.
- `ia-md-docs` no longer carries a bare `mv CLAUDE.md AGENTS.md` migration that could fire as a side effect of an unrelated task. The migration now runs only inside the init or update workflow and only after you confirm it.
- `ia-writing` carried two copies of its audit workflow that had drifted apart; the reference file is now the single source, with the newer tag vocabulary.
- Six skill bodies over the size threshold that measurably hurts the model were trimmed back under it, moving cold detail to reference files while keeping every decision gate and checklist inline.
- Skill descriptions gained the trigger words their bodies already cover: `ia-nodejs-backend` (observability, logging, metrics), `ia-md-docs` (DOCS.md), `ia-php-laravel` (migrations), `ia-agent-native-architecture` (system prompt design, hooks policy), `ia-frontend-design` (Next.js server components), and `ia-verification-before-completion` (the pre-edit scope check).
- `ia-planning`, `ia-meta-prompting`, and `ia-brainstorming` gained patterns for surfacing unknowns before committing to an approach.
- Commands got a consistency pass: `ia-work` now has a pipeline-mode carve-out so an automated `/ia-lfg` run doesn't deadlock on its approval gate, `ia-agent-native-audit` scores one principle set instead of three conflicting ones, `ia-review` routes a `.md` target to the document-review skill, and severity vocabularies across `ia-review`, `ia-triage`, and `ia-resolve-pr` now map to one canonical scale.
- Blocking-question sites across the skills and commands now name the harness tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex) so a skill that must ask doesn't silently degrade to chat off-Claude.

### Fixed

- Eight skills were misfiring: their trigger patterns matched a word anywhere in the prompt rather than the intent. `ia-git-worktree` fired on any prompt that merely named a worktree path, `ia-md-docs` on any prompt that cited CLAUDE.md, `ia-code-review` on codebases whose domain noun is "audit", and `ia-debugging` on security reviews that mention a crash. All eight now require the verb near the noun, with regression fixtures drawn from the real misfiring prompts.
- `ia-react-frontend` linked to two sibling skills by their pre-4.0 names, so both links pointed at files that no longer exist.
- `/ia-plan` linked to two reference files by the wrong names, `/ia-lfg` classified CI checks by a `gh` JSON field that doesn't exist, and `/ia-reproduce-bug` scripted a Playwright MCP server the plugin never bundled; it now drives the agent-browser CLI it documents everywhere else.
- `ia-terraform` gave three different format commands for the same check, one of which rewrote files where the verify step expected none. Version-pinned claims that rot (Docker base-image tags, a CVSS spec revision, a WCAG draft number, a model name) were reframed as patterns.

### For contributors

- The eval pipeline that scores skills was measuring itself. Its signal classifier scanned tool-result text as if it were the user talking, so a skill's own body ("stop here", "is wrong") flagged every session it was injected into as a failure. Signal now comes only from what the user typed. A parallel bug counted each session once per injected skill, inflating misfire rates about tenfold; attribution is now per owning skill.
- The model baseline that filters stale eval data still listed the previous model generation, silently dropping most recent sessions. It now includes the current models.
- Eighteen more pipeline findings were fixed: human golden-set labels now reach the consumers that read them, `dspy-eval` can score an evolved skill file, the injection judge covers large files in full instead of head-and-tail, and CLI commands that matched no skill now exit with an error instead of a vacuous pass.
- The release pipeline's sync to the `ai-skills` mirror had silently stopped adding changelog entries after the bullet format changed months ago, and a mid-work manifest regeneration could freeze a changed skill at the old version and make ClawHub skip it. Both are fixed, with a loud warning if the changelog filter ever matches nothing again.

## [4.1.5] - 2026-06-27

Patch: a 7-day delta sync borrowing three upstream patterns into the writing, code-review, and planning skills, plus internal tooling fixes. No components added or removed.

### Changed

- `ia-writing`: added a `[METADISCOURSE]` audit tag for interpretive labeling: stepping outside the scene or argument to name its meaning ("that's the lesson", "this is the point") when the concrete details already carry it. Distinct from `[META-COMMENTARY]` (announces structure) and `[VAGUE-DECLARATIVE]` (announces importance).
- `ia-code-review`: when flagging a structural problem, name the move that fixes it rather than just the smell, and test whether the proposed refactor reduces the concepts a reader holds or merely relocates complexity. Added total file size as an inspection signal separate from diff size.
- `ia-planning`: anchor the `init-plan.sh` invocation to the skill directory so it resolves from a subdirectory and under non-Claude harnesses, instead of a bare relative path that resolves against the caller's working directory.
- `ia-php-laravel`: scoped the description to framework applications so the skill stops competing for plain-PHP triggers.
- Skill-authoring guidance: name the harness blocking-question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex) so a skill that must ask the user does not silently degrade to chat when run off-Claude.

### Fixed

- `distillery`: body_size and budget checks now use the real tokenizer instead of a character-count estimate, so size advisories match what the model actually sees.
- `release`: re-stamped the v4.1.4 manifest so ClawHub picks up the skills whose content changed in that release.

## [4.1.4] - 2026-06-20

Patch: a week of borrows from the CE, agent-skills, google, mattpocock, superpowers, and defending-code upstreams, plus a trigger fix that stops the Laravel skill from firing on plain-PHP projects. No components added or removed.

### Changed

- `ia-agent-native-architecture`: hardened the prompt-injection guidance. A static content marker is forgeable, so an attacker who writes the literal closing marker inside retrieved content escapes the frame. Generate a per-injection nonce on both delimiters and strip lookalikes before wrapping; honor a closing marker only when it carries the matching nonce.
- `ia-code-review`: a plan does not grade its own work. When a plan or brief mandates something the rubric calls a defect (a test that asserts nothing, verbatim duplication), report it as a "plan-mandated" finding for the human to adjudicate rather than approving it as spec-required: distinct from honoring a rationale-backed code override.
- `ia-planning`: a Global Constraints section in the plan template that carries spec-wide version floors, naming rules, and platform limits verbatim, so every phase inherits them.
- `ia-nodejs-backend` and `ia-python-services`: initialize tracing before the instrumented imports (or auto-instrumentation silently no-ops), and confirm telemetry actually fires under forced errors and test traffic before relying on it.
- `ia-simplifying-code`: named speculative configurability and flexibility the request did not ask for as an explicit YAGNI smell.
- `write-skill`: two authoring methods. Hunt no-ops sentence by sentence (delete the whole sentence rather than trim words), and anchor a behavior in a single strong token instead of restating it three ways.

### Fixed

- `ia-php-laravel` trigger: dropped the generic `phpunit`, `phpstan`, and `composer` tokens that fired the Laravel skill on every modern PHP project, including plain libraries and extensions. The skill now keys on Laravel-distinctive signals, and the fixture set gains regression cases for the plain-PHP path.

## [4.1.3] - 2026-06-13

Patch: the release and audit pipelines gain a two-tier prompt-injection scanner, and the eval pipeline drops its billed `claude -p` dependency in favor of in-session sub-agents. The plugin corpus picks up observability guidance for the Node and Python backend skills plus four smaller borrows from this week's CE, google-agent-skills, and Anthropic upstream syncs. No components added or removed.

### Added

- Two-tier prompt-injection scanner: a deterministic Tier-1 corpus scan (bidi unicode, fetch-then-execute, encoded payloads) plus a Tier-2 LLM judge run as in-session sub-agents, with a content-bound attestation the release gate verifies before shipping. Wired into `/release` Phase 3.5 and `/audit-plugin`.
- `ia-nodejs-backend` and `ia-python-services`: observability guidance. Define the on-call questions before instrumenting, pick the signal by the question it answers (logs/metrics/traces), and alert on user-visible symptoms rather than causes. Node gains a full section (it had none); Python gains the methodology on top of its existing tool list.
- `ia-code-review`: an optional thematic triage-grouping lens in deep review that clusters coupled findings by shared root cause and preferred fix order, layered above the severity tables without renumbering or merging findings.
- `ia-frontend-design`: a pre-code validation gate. Run the swap test on the drafted token system (could this palette, type, and layout be lifted onto an unrelated brief unnoticed?) and repick any axis that reads generic, scoped to greenfield pages.
- `check-trigger-overlap.py`: advisory Jaccard report over trigger-regex vocabulary, surfacing skill pairs competing for the same phrases.

### Changed

- Release and eval pipelines: eliminated the billed `claude -p` backend; sub-agent scoring, the injection judge, and negative-signal diagnosis now run in-session at no API cost.
- `ia-performance-oracle`: a metric-honesty rule. Static source analysis cannot measure real LCP/INP/CLS, so tag code-derived findings as potential impact and name the band they risk, never a fabricated number.
- Borrowed validators and skill techniques from the Waza upstream across several skills and the distillery validator.
- Distillery model baseline bumped to Claude Opus 4.8 so staleness filtering tracks the current runtime.
- Repo self-references point at `master` ahead of the default-branch rename.

### Fixed

- Attestation gate: allowlist clean and suspicious verdicts instead of only blocking malicious, so a clean Tier-2 pass actually satisfies the release gate.

## [4.1.2] - 2026-06-07

Patch: a PR-comment script fix and three skill hardenings harvested from the EveryInc CE and agent-skills upstreams plus a dropped-in Rust reference, alongside two distillery eval-data fixes already landed since 4.1.1. The recurring theme this round is `set -e` discipline: the same bare-assignment pitfall surfaced in a shipped script and is now documented as a rule.

### Changed

- `ia-verification-before-completion`: new Pre-Commit Hook Failures rule. `git commit --no-verify` is permitted only for failures on pre-existing or unrelated changes (surfaced to the user first, under the same base-branch evidence bar as a failing verification command), never for the session's own changes, and never silently; a bypass the user never saw is a defeated check, the same failure mode as claiming completion without evidence.
- `ia-rust-systems`: added the type-state pattern (encode a mandatory call order as distinct `Client<State>` types carrying `PhantomData` so an out-of-order call fails to compile instead of panicking at runtime) and vectored writes (`write_vectored` + `IoSlice` to coalesce a message batch into a single syscall, carrying the file's profile-first caveat).
- `ia-linux-bash-scripting`: new pitfall: under `set -e` a failed `$()` in a bare assignment aborts the script at that line, so a following `[[ -z $x ]]` fallback check never runs; guard with `x=$(cmd) || true`. This is the inverse of the `local x=$(cmd)` case, which masks the failure rather than propagating it.

### Fixed

- `get-pr-comments`: under `set -e`, the repo auto-detection `OWNER=$(gh repo view ...)` assignment aborted the script when run outside a git repository, leaving the friendly "could not detect repository" error unreachable; added `|| true` so a detection failure falls through to it.
- distillery harvest: exclude SkillOpt self-play and plugin-maintenance misfires from harvested eval data so eval datasets reflect organic usage.

## [4.1.1] - 2026-06-04

Patch: defensive-rule hardening across nine skills, harvested from Anthropic's defending-code reference harness, the cross-repo wiki, and syncs against the EveryInc CE and gstack upstreams. The debugging and code-review skills gain most of the depth: fix-verification discipline (a fix that masks the symptom is not a fix; prove a symbol's absence directly before resting a finding on it; baseline a regression against the pre-change file before blaming the diff), the mirror-bug and sibling-projection-leak review lenses, and root-cause-based deduplication. Three language skills pick up footguns observed in the field.

### Changed

- `ia-debugging`: a fix that masks the symptom (swallowing the error, disabling the assertion, special-casing the reproduction input) is not a fix even when it passes the bypass self-check, because a global swallow stops anything from reaching the bad state; the fix must change behavior at the root cause. Added a minimal-diff trim pass (a fresh-context "simplify to the smallest change that fixes the root cause" after the fix verifies) and a stale-build-artifact rule: a test failure on a provably-correct, untouched source path is the tell for stale gitignored `.o`/`.lo`/`.so` from a prior session: baseline by a clean rebuild, not by an old commit (`git status` clean is not build clean).
- `ia-code-review`: new review-trap anti-patterns. Prove a symbol/handler/path absence directly (read the region, or grep the exact symbol expecting zero lines) before a finding rests on it; read the pre-change file at the base before calling a behavioral change a regression; re-check the opposite defect when a fix widens or narrows a key or guard (mirror bug); enumerate every response field that surfaces a hidden entity, not just the primary list (sibling-projection leak); prefer the platform's authoritative base SHA over a local merge-base on stacked branches; don't pre-classify your own findings as weak ("INFO only", "optional"). Sharpened the Skeptic dedup criterion to root-cause ("two findings are duplicates if fixing one fixes the other") and added a regression-evidence pointer (cite the introducing commit via blame/bisect).
- `ia-receiving-code-review`: treat a fix as fresh code and re-review it adversarially, not just "does it address the finding": three shapes recur and the suite usually misses all three (a shared-helper default that violates an invariant set elsewhere in the batch, a loosened guard now admitting bad input, a tightened matcher now dropping good values); name one concrete bad/missed case per shape before claiming done.
- `ia-planning`: anchor subagent task prompts portably with repo/package names, public symbols, command names, config keys, branch and PR/issue references, and relative file paths (absolute paths vary across working directories), so a fresh agent in a different working directory resolves every reference.
- `ia-orchestrating-swarms`: when surfacing a user-facing choice via AskUserQuestion with more than four viable options (the tool's per-question cap), split into sequential rounds rather than truncating to the first four, which silently narrows the user's decision space. Paired with the existing spawned-session AUQ-suppression rule.
- `ia-php-laravel`: an observer's direct `update()` on a parent the caller also holds in memory desyncs, because Eloquent dirty-tracking compares in-memory current against in-memory original (not the database) and the caller's later `save()` only writes its own dirty columns; `DB::transaction` does not fix it (the bug is in-memory state). `BelongsToMany::attach`/`updateExistingPivot` are query-builder mass-writes that bypass Eloquent events: audit them via a custom `Pivot implements Auditable` with `->using()`.
- `ia-postgresql`: `SELECT ... FOR UPDATE` locks nothing when the row does not exist, so the idempotent-upsert race needs `INSERT ... ON CONFLICT` rather than lock-then-insert; a `23505` unique-violation inside a transaction aborts the whole transaction (every later statement errors until rollback), so catch it at the savepoint, not after.
- `ia-python-services`: `uv` rejects a yanked exact pin where `pip` only warns. An exact `==` pin to a yanked release fails resolution under `uv`, so a lockfile that installs under pip can break under uv.
- `ia-writing-tests`: vacuous-forall (a property test whose generator filters out every input asserts nothing), leaf-constructor bypass (constructing the object under test directly skips the factory invariants the code relies on), and sync-vs-async assertion mismatches.

## [4.1.0] - 2026-06-01

Minor: ships the SkillOpt agentic process-skill optimizer (the distillery's Tier-3 rung) and migrates the bundled MCP server from docfork to Context7. SkillOpt runs the target model agentically against curated fixtures with a hybrid reward: a deterministic `hard` signal plus a per-skill process `soft` rubric with code-enforced verbatim-evidence grounding. This release onboards four process skills across two evaluator modes (pytest red->green for skills that edit code, and a new detection-match grader for `ia-code-review`, which reports rather than edits), and promotes three optimizer-learned edits into the shipped skills after gating. `ia-code-review` was also trimmed 17.4K->14.7K via reference offload, and a full audit landed a round of trigger-differentiation sharpening.

### Added

- SkillOpt agentic process-skill optimizer under `distillery/skillopt/`: the Tier-3 rung above `eval-skills`/`evolve`, with a hybrid reward (deterministic `hard` plus a per-skill `soft` process rubric), two evaluator modes (`run_hard` pytest red->green; `run_detection` for skills that report findings rather than edit code), four onboarded skills (`ia-debugging`, `ia-simplifying-code`, `ia-verification-before-completion`, `ia-code-review`) each with a config and a calibrated fixture set, and `SKILLOPT-RUNBOOK.md`. Offline only: not mirrored, not in the release pipeline, and promotion of any learned edit stays manual and gated.
- `/skillopt` local command. The default prints the exact bare-terminal command to run the optimizer; `--run` executes it in-session, hardened and behind a clean git checkpoint.
- Three `ia-code-review` references: `external-review-subprocess.md` (driving a long-running external reviewer subprocess), `scope-resolution.md` (base-branch/merge-base resolution plus prior-discussion fetch), and `pr-sizing.md` (large-diff handling and the four split strategies).

### Changed

- Replaced the bundled **docfork** MCP server with **Context7** (`https://mcp.context7.com/mcp`). Updated the doc-lookup tool references across `ia-deepen-plan`, `ia-best-practices-researcher`, `ia-nodejs-backend`, `ia-react-frontend`, `ia-tailwind-css`, and `ia-pinescript` to the `resolve-library-id` then `query-docs` flow.
- `ia-code-review`: trimmed the body from 17.4K to 14.7K chars by moving base-branch resolution, the prior-discussion commands, and PR-sizing strategy into `references/`. Added a finding-level evidence rule (each `CR-XXX` entry must carry its `[file:line]` and quoted code, not just the surrounding prose) and the external-reviewer-subprocess discipline.
- `ia-simplifying-code`: before collapsing a manual loop to a stdlib one-liner, verify edge-case parity first (empty input, None guard, no-match default, zero-value path); a structurally cleaner version that changes behavior on an edge case is not a simplification. Added a boolean-collapse Smell-to-Fix row. Promoted from a SkillOpt run.
- `ia-debugging`: when a test or repro command is already provided, run it before reading source or forming hypotheses, and record the RED output before any source edit. Promoted from a SkillOpt run.
- `/ia-review`: scope resolution and the two-stage review gate now defer to the `ia-code-review` skill as canonical, keeping the Stage-1-before-Stage-2 directive inline.
- Trigger-differentiation sharpening from a full `/audit-plugin` pass: `ia-cloud-architect` ("planning cloud architecture" rather than the overly broad "planning infrastructure"), `ia-repo-research-analyst` (points documented-solution lookups at `ia-learnings-researcher`), and `ia-bug-reproduction-validator` (carves the boundary against `/ia-reproduce-bug`).

### Fixed

- SkillOpt soft reward silently scored 0 (`grounded=None`) on large rollouts because the full target transcript (100K-300K chars) overflowed the judge call. The transcript is now bound head and tail before judging.
- SkillOpt evidence grounding compared the judge's quote against a JSON-escaped stream-json transcript, which zeroed real evidence. Grounding now un-escapes the transcript and matches the longest contiguous run.
- SkillOpt rollout workspace is now isolated outside the repo and nested target agents are confined, after a `bypassPermissions` target agent reached the host repository through Claude Code's git-root Bash behavior.

### Removed

- docfork MCP server, replaced by Context7.

## [4.0.4] - 2026-05-26

Patch: 10-day delta sync plus reactive audit. `ia-planning` now runs a goal-quality gate before the skip-or-plan decision so weak goals get repaired upstream rather than producing weak plans, and the skip path requires a concrete 4-condition contract with worked stress-test examples (add caching, migrate package A to B, add rate limiting) that look atomic but hide design decisions. `ia-md-docs` gains a recursive monorepo discovery workflow that finds every package root via `git ls-files` against manifest globs and prefers workspace manifests when present, plus a CONTRIBUTING merge advisory. `ia-lfg` CI watch distinguishes actionable failures from non-actionable gates (draft PR, review-required, approval-required) by check conclusion rather than vendor name. The distillery's trigger-phrase validator stops penalizing slash-only and path-triggered skills, which use a different invocation mechanism. `scripts/post-thread.py` picks up image-attach support for tweet threads.

### Changed

- `ia-planning` adds a Goal Quality Gate as the first section. Before deciding whether to plan, the gate asks 5 questions: what concrete thing will be true; what evidence proves it; what quantitative or binary threshold defines success; what scope boundaries matter; what should cause the agent to stop and ask. Pure-activity goals ("make progress", "keep investigating", "improve things") get rewritten into a verifiable outcome or rejected. The gate skips only when the request already names a specific artifact AND a clear success signal in the user's own words: "fix typo in README line 47", "rename `oldFn` to `newFn` across the repo", "bump lodash to 4.17.21". Anything vaguer runs the gate.
- `ia-planning` "When to Plan" rewrites the skip decision around a 4-condition contract. The old 3-bullet skip rule ("Skip planning: single-file edits, quick lookups, simple questions") becomes: skip only when the work is atomic AND there are no Key Technical Decisions worth recording AND no scope boundaries worth pinning AND no upstream artifact needs traceability. A "bias toward producing a plan" preamble owns the asymmetry: a thin plan for small work is mild ceremony; a missed plan costs real time. Three stress-test examples show requests that look atomic but hide design (add caching hides TTL, invalidation, cache-key shape; migrate package A to B hides semantic differences; add rate limiting hides algorithm, scope, configurability), paired with three genuine skip cases (fix typo, rename function, bump dep version).
- `ia-md-docs` adds a Monorepo Discovery (Authoring) section between Workflows and the existing Monorepo Context Loading. Discovery is recursive by default; `--root-only` collapses to the repo root, and a positional `path` argument scopes to one subtree. The `update-*` workflow enumerates existing `README.md` / `AGENTS.md` via `git ls-files`; the `init-*` workflow finds package roots by manifest pattern (`package.json`, `Cargo.toml`, `pyproject.toml`, `setup.py`, `go.mod`, `composer.json`). Workspace manifests (`pnpm-workspace.yaml`, `package.json` `workspaces:`, `Cargo.toml` `[workspace]`, `go.work`) are the canonical package set when present and beat file enumeration. Per-file scoping: each `AGENTS.md` links to its sibling, not the root one; each gets a sibling `CLAUDE.md` symlink in the same directory.
- `ia-md-docs` Update CONTRIBUTING workflow gains a merge advisory. When `CONTRIBUTING.md` sits next to `AGENTS.md` (repo root or any package root), the workflow surfaces a one-line recommendation to merge its contents into the sibling `AGENTS.md` Contribution Workflow section. Never auto-merges, never auto-deletes; the user performs both. The requested workflow continues regardless; the CONTRIBUTING file is advisory only.
- `ia-lfg` Step 8 (added then renumbered after the sync's reactive audit) distinguishes actionable CI failures from non-actionable gates before polling. `gh pr view --json isDraft,reviewDecision` plus `gh pr checks --json name,state,bucket,conclusion` decide the path. Classification is by check conclusion, not vendor name: `conclusion: failure` on a required status check is actionable and routes to the fix loop; `neutral`/`skipped` or pending non-required checks get ignored. Terminal markers (`DRAFT_PR_WITH_NO_CHECKS`, `BLOCKED_BY_REVIEW_GATE`, `NO_CHECKS_REGISTERED`) stop the agent from waiting on human-approval gates. Required-status-checks (via `gh api repos/{owner}/{repo}/branches/{branch}/protection`) are the source of truth; common bots (Sentry, Codecov, Cursor, BugBot) are examples, not the rule.
- `scripts/post-thread.py` adds image-attach support so tweet-thread posts can carry uploaded images.

### Fixed

- `distillery/scripts/distiller.py` trigger-phrase validation now skips skills and agents that opt out of model-driven invocation (`disable-model-invocation: true`) or auto-load on a path glob (`paths:` frontmatter, string or list value). The `MISSING_TRIGGER` finding only applies to components the model is expected to auto-invoke from the description; slash-only and path-triggered skills use a different mechanism and shouldn't carry a "Use when ..." phrase. No current skill tripped this, but the rule is now correct for the documented spec.

## [4.0.3] - 2026-05-16

Patch: 7-day delta sync + reactive audit + wiki-derived pitfall additions to 6 language skills. Restructures `ia-brainstorming` Phase 2.5 around a two-stage shape (internal three-bucket draft, user-facing four-section synthesis with Path A/B routing and per-section keep tests) so the user sees scope confirmation rather than a full audit. Adds a `standards` specialist to deep-review's parallel agents so documented coding standards and spec compliance are reported as orthogonal axes rather than getting collapsed into the correctness pass. Tightens the distillery's canonical-trigger validator so passive descriptions like "Used for X" stop sneaking through the gate. Lands wiki-sourced production footguns across PHP/Laravel, PostgreSQL, Python, Rust, test discipline, and README writing, then fixes three correctness errors caught by the post-add audit.

### Changed

- `ia-brainstorming` Phase 2.5 restructures end-to-end. The three-bucket structure (Stated / Inferred / Out of scope) is now internal thinking only, never pasted into chat. The user sees a conversational scoping synthesis with four named sections, each render-conditional on having something to say: What we're building (always present, 1-3 sentences), Key trade-offs, What's not in scope, Call-outs. Routing depends on two signals: did any blocking question fire, and what tier did Phase 0 classify. Path A (Lightweight tier + no blocking) emits prose only and proceeds to doc-write in the same turn; Path B (Standard/Deep tier OR any blocking question) runs the full synthesis with confirmation gate. Tier-based bullet budget caps each section group. Per-section keep tests filter mechanical or inevitable items into the internal draft only.
- `ia-brainstorming` Phase 1 gains rigor probes (evidence / specificity / counterfactual / attachment as open-ended forced production, not menus) and an integration check before exit (combine stated answers and agent defaults; surface non-obvious downstream consequences as one probe each). Both patterns moved to `references/deep-interview.md` alongside the existing assumption-probing and second-order-effect rules; SKILL.md carries a one-line pointer that names them explicitly.
- `ia-brainstorming` body trimmed from ~5450 to ~4720 tokens (`-13%`) across the rest of the file: collapsed Phase 0's mirror-image signal lists into one decision rule, halved the info-dump example, consolidated Question Techniques, dropped two rationale-only sentences from Phase 2.5, tightened the Call-outs keep test, compressed Phase 3b's Spec Self-Review checklist, and trimmed the ideation lenses from 7 to 5. Semantic content preserved; the body is still over the 4K soft budget, accepted as load-bearing.
- `ia-code-review` Scope Resolution adds a base-branch resolution subsection for branch reviews. Fallback chain: `gh pr view --json baseRefName` for PRs, then `git symbolic-ref --quiet --short refs/remotes/origin/HEAD`, then `gh repo view --json defaultBranchRef`, then a literal try-list of `main`/`master`/`develop`/`trunk`. The merge-base from `HEAD` against the resolved base is the review range; if `git merge-base` returns nothing on a shallow clone, `git fetch --unshallow origin` retries. Never falls back to `git diff HEAD`, which hides every committed branch commit. A leading bridge sentence calls out that this governs comparison range only and is distinct from the file-selection chain above (which still uses `git diff HEAD` for working-tree-only deltas).
- `ia-code-review/references/deep-review.md` adds a `standards` specialist row to the parallel-agent table. The agent reads the repo's documented standards files (CONTRIBUTING.md, CLAUDE.md, AGENTS.md, ADRs under `docs/adr/`, STYLE.md, STANDARDS.md, `.editorconfig`, lint configs) and reports every diff hunk that violates a documented standard with citation. Skips what tooling already enforces. The lens is deliberately orthogonal to `correctness` (which covers spec/intent alignment), so the merge algorithm's `path:line:issue_class` fingerprint keeps them separate by default; one axis failing doesn't mask the other.
- `ia-writing/references/pr-descriptions.md` adds an "Issue references: verify or omit" rule under GitHub-specific hazards. Include issue refs (`Fixes #1234`, `Closes JIRA-567`) only when the exact ID or URL is present in user input, branch name, commits, or verified tracker output. If you cannot point to where the ID came from, omit the line. Placeholder forms (`Fixes #XXXXX`, `Closes <issue>`, `Fixes ABC-???`) are anti-signal: hallucinated refs degrade the tracker and noise up review threads.
- `ia-php-laravel` Common Pitfalls adds two production pitfalls. (a) Nested-array validation accepts scalar elements when only `*.field` rules are set; rules like `'items.*.name' => 'string'` do not enforce that each `items.*` is itself an array, and scalar elements then crash the handler with `TypeError` or write blank rows. Always pair per-key rules with an explicit `'items.*' => 'array'` constraint. (b) `DB::afterCommit` closes the rollback half but not the post-commit-failure half. The closure runs once on commit; if it throws, the external mutation drops and the DB row advertises a state the external system doesn't reflect. Closing patterns: queued job with retries and a `failed(Throwable $e)` handler that reverts the DB precondition, external-op-first when the op is idempotent on the destination key, or a reconciler scheduled command that walks rows with stuck in-flight flags.
- `ia-postgresql` Migration Safety adds a section on full-replace clobber in read-modify-write loops. A migration that loops `SELECT col`, mutates in app, then `UPDATE SET col = new_full_value WHERE id = ?` silently drops any concurrent write that landed between SELECT and UPDATE. Mitigations, in preference order: in-place atomic update when SQL can express the edit (`UPDATE t SET col = jsonb_set(col, '{path}', :value)`, `array_append`); row-level lock during the loop (`SELECT ... WHERE id = ? FOR UPDATE` per iteration); compare-and-swap retry (include the original snapshot in `WHERE` and check the affected-row count).
- `ia-postgresql` JSONB Patterns adds a delete-operators table covering `-` text, `-` text[], `-` integer, and `#-` text[], with three common-mistake bullets. `col - 'a,b'` treats `'a,b'` as a single key name. `col - 'a' - 'b'` removes the entire `a` subtree first. `jsonb_set` with a JSON null sets the value to null rather than deleting the key; with a bare SQL `NULL`, the STRICT function returns SQL `NULL` and clobbers the column on UPDATE. For nested deletes, `#-` with a text-array path is the canonical answer.
- `ia-python-services` adds a pitfall for logging `Formatter` subclasses: never mutate `LogRecord` attributes from inside `format()`. `Logger.callHandlers` passes the same `LogRecord` object to every handler attached to the logger; the first formatter to mutate wins, and downstream handlers and pytest `caplog` see the modified state. Filters running `record.name == "src.services.foo"` then silently miss, and routing handlers fall through to defaults. Use a `logging.Filter` that adds a non-mutating attribute (`record.short_name`) and reference it in the format string, or override `formatMessage` instead of `format`.
- `ia-rust-systems` adds a pitfall for `std::env::set_var` and `remove_var` under edition 2024: both are now `unsafe`. Concurrent `getenv` from another thread is UB at the libc level, and the unsafety cannot be wrapped by `OnceLock::call_once` or `std::sync::Once`; those guarantee the closure runs once, not that it runs while no other thread is reading the environment. Pin every env-var write to single-threaded startup before `tokio::main` or any `std::thread::spawn`. Common offender: native-library discovery paths (`LD_LIBRARY_PATH`, `ORT_DYLIB_PATH`, `LIBTORCH`, plugin loader paths) set lazily on first use.
- `ia-writing-tests` adds a "Persistent test infrastructure state contamination" subsection. When integration tests fail with clean integer multipliers on row counts or dispatched jobs (expected 2 rows, got 8; expected 3 jobs, got 12) and the same test passes on a fresh CI container, suspect state contamination before suspecting a logic bug. Real logic bugs rarely produce uniform multipliers across unrelated assertions. Fix order: ephemeral containers per test session (`testcontainers`, `pytest-postgresql`, or `docker compose run --rm <service>` for one-shot runs); fixture-driven `TRUNCATE`/`DROP DATABASE`; volume teardown (`docker compose down -v`) between local iterations.
- `ia-writing` adds a "README Rules" section that scopes em-dash discipline as a per-surface mandate: `grep -c "—" README.md` before commit must return 0, with five role-specific replacements (bold lead-in becomes `**Term**: explanation`, inline parenthetical becomes parentheses, hard breaks become two sentences or a semicolon, bullet attribution becomes `- **foo**: bar`, list/license style becomes a colon). Emoji headers are explicit-carve-out: `## 🚀 Features`, `## ⚡ Performance` and similar are normal open-source idiom, not AI styling; the humanizer ban on emoji applies to social posts and PR descriptions, not README section headers (line 47's kill-on-sight rule now carries a parenthetical pointer to this carve-out). Plain-text star asks (`If this saves you a debugging cycle, ⭐ star it!`) read as human; marketing-chrome variants (`[⭐ Star on GitHub](https://...)`) do not. The hybrid-merge rule for README rewrites classifies existing sections into PRESERVE / ADD / REJECT / FIX and resists the default-instinct wholesale replacement.
- `distillery/scripts/distiller.py` adds `_CANONICAL_TRIGGER_PATTERN` for description-quality validation. Matches `(should be )used? when/after/before/whenever`, `use (this skill )?for`, `use proactively`, `triggers when/on`, `auto-loads when/on`. Replaces the loose `"use when" in desc.lower()` skill check and the equally loose `"use " in desc.lower()` agent check. The pattern deliberately rejects passive-purpose noun phrases (`Tool used for X`, `Skill used for Y`) while accepting imperative forms (`Use for accessibility review`) and the compound passive (`Should be used when X`).

### Fixed

- `distillery/scripts/distiller.py` `_CANONICAL_TRIGGER_PATTERN` fix from the post-sync audit: the first draft put `for` in the trailing keyword group reachable via the `used?` past-tense form, which let `Tool used for X` and `Used for prompt refinement` pass the gate. Split the alternation so `for` is reachable only via imperative `use` (or compound `use this skill for`); past-tense `used?` is now restricted to the `when/after/before/whenever` branch, which doesn't appear in passive constructions naturally. Verified against 12 cases (6 imperative/compound true positives, 6 passive/noun-form true negatives).
- `ia-postgresql` JSONB Patterns Common-mistakes bullet for `jsonb_set + NULL`: the wiki addition claimed `jsonb_set(col, '{a,b}', NULL)` "sets the value to JSON null." Verified incorrect against PG semantics: `jsonb_set` is marked `STRICT`, so a bare SQL `NULL` makes the entire expression return SQL `NULL` and clobbers the column on `UPDATE`. To set JSON null the call must be `jsonb_set(col, '{a,b}', 'null'::jsonb)`. The bullet now distinguishes three cases (JSON null via explicit cast, SQL `NULL` clobber, `#-` as the actual delete answer).
- `ia-writing-tests` ephemeral-container example replaced `docker compose --rm` (not a real top-level flag, copy-paste hazard) with `docker compose run --rm <service>` for one-shot runs. The `down -v` form was already correctly documented in the same bullet list.
- `ia-writing` README Rules section no longer uses an em dash in the same paragraph that mandates `grep -c "—" README.md == 0`. The "Hybrid merge on rewrites" bullet now uses semicolons and a sentence split rather than an inline em dash. Modeling matters.
- `ia-brainstorming` Phase 2.5 skip rule re-anchored to Phase 0.2's existing "requirements already clear" detection (observable condition) instead of the undefined "no substance" criterion that briefly collided with Path A's announce-mode definition.
- `ia-brainstorming` Phase 2.5 Call-outs keep test gains an observable Phase-1-boundary check: if a call-out depends only on Phase 1 facts (no Phase 2 approach choice referenced, no agent default surfaced after dialogue), Phase 1's integration check failed and the call-out belongs upstream, not here. Replaces the judgement-only "should have asked in Phase 1" vs "post-dialogue consequence" distinction with a falsifiable test.

## [4.0.2] - 2026-05-09

Patch: 2-day delta sync + reactive audit. Tightens `ia-debugging` hypothesis discipline so each hypothesis has to point at observed evidence before becoming a fix theory, and gates `ia-resolve-pr` cluster analysis on cross-round evidence so first-round reviews dispatch individually instead of over-clustering on thin signal.

### Changed

- `ia-debugging` Step 2 (Form initial hypotheses) now requires each hypothesis to cite at least one concrete observation: a runtime variable value, log line, instrumented boundary capture, behavior delta against a working comparison case, or specific code reference. "X seems off" is not evidence; "X equals null at line 42 because Y was never initialized in the path that runs under condition Z" is. Hypotheses without grounding observations route back to instrument (extend the Step 1 loop, or add Step 4 boundary captures) before proceeding.
- `ia-debugging` Step 6 (Fix and verify) adds an explicit-invalidation rule for failed fixes. Return to Step 5, state what evidence ruled out the prior hypothesis, then form a new hypothesis with its own grounding observation. Names the rationalization spiral ("maybe it was the other branch", "let me also catch this case") as the failure mode rather than iteration. The Three-Fix Threshold counts hypothesis cycles, not retries within a single broken theory.
- `ia-resolve-pr` Phase 2 cluster table extends to 8 categories: adds Type safety (type guards, narrowing, generics, `unknown`/`any` removal, exhaustiveness) and Performance (N+1 queries, missed memoization, unnecessary re-renders, hot-path allocation). Both have distinct fix patterns from the existing Validation and Architecture rows.
- `ia-resolve-pr` Phase 2 gains a cross-round-evidence gate. Two stages must both pass before clustering: `cross_invocation.signal == true` (resolved and unresolved threads coexist on the PR), and a spatial-overlap precheck (at least one unresolved thread shares an exact file path or directory subtree with a resolved thread). Either stage failing dispatches comments individually. Single-round same-theme groupings are deliberately not clustered; the false-positive rate is too high without cross-round evidence.
- `commands/scripts/get-pr-comments` rewrites its jq filter to return `{unresolved: [...threads], cross_invocation: {signal: bool, resolved_threads: [{node: {id, path, line}}]}}` instead of a bare array. `signal` is true when resolved and non-outdated-unresolved threads coexist. `resolved_threads` projects the minimal fields needed for the spatial-overlap precheck. Both arrays use the GraphQL `{node: {...}}` edge wrapper for consistent access.

## [4.0.1] - 2026-05-07

Patch: post-rename sync + audit pass. Reconciles a contradiction in `ia-md-docs`, hardens `ia-debugging` Step 1 around feedback-loop construction, gives `ia-lfg` a bounded CI autofix loop with a loud "do not weaken the assertion" rule, and cleans up outcome analytics so pre-rename project sessions stop polluting reports. Also adds the agent-skills `> When to read:` blockquote convention to 18 reference files that lacked discoverability prose.

### Changed

- `ia-debugging` Process Step 1 (Reproduce) rewrites with feedback-loop-first framing: the loop is the deliverable, not the analysis. Lists 8 distinct loop construction patterns (failing test, curl/httpie harness, CLI/REPL, headless browser, log replay, throwaway harness, property test, HITL bash) and adds an explicit "cannot build a loop → STOP and ask" gate. `git bisect` and differential analysis are clarified as Step 5 / Pattern Comparison strategies, not feedback loops.
- `ia-md-docs` gains a new "What Belongs in Context Files" section. AGENTS.md / CLAUDE.md must not enumerate installed skills, plugins, tool versions outside the source-of-truth file (`package.json` engines, `.nvmrc`, `pyproject.toml`), linter rule restatements, or README content. The drift test: if a fact will be wrong in two months without anyone touching the file, it does not belong here. The hierarchy section's tech-stack bullet now points at SoT files for exact versions instead of repeating them inline.
- `ia-lfg` gains Steps 8 and 9: poll CI on the new PR, fix-and-push on failure, cap at 3 iterations; do not weaken, skip, or mock failing assertions to make CI green; document genuine flakes as residuals in the PR body and stop.
- `ia-code-review` Output Format adds a one-line markdown safety note: when aggregating findings into a table, escape literal `|` in cell content as `\|` so code excerpts with pipe operators do not silently split rows.
- 18 reference files across `ia-orchestrating-swarms` (8), `ia-nodejs-backend` (3), `ia-php-laravel` (3), `ia-python-services` (2), and `ia-react-frontend` (2) now carry a `> When to read:` blockquote header at the top, mirroring the agent-skills modularization convention. Mechanical change; no body content moved.
- Distillery `analyze_outcomes` outcome analytics: the pre-rename project path (`-home-ilia-ai-compound-engineering-plugin`) is filtered by default. The filter now lives in `harvest_sessions` so `analyze_misfires` and `diagnose_negatives` inherit the same exclusion. Pass `include_stale=True` to bypass.

### Fixed

- Codex conversion no longer rewrites command references when converting plugin content for the Codex target. Commands stay command-shaped instead of being mangled into skill-style invocations.

### Docs

- Hero image refresh: replaced the legacy compound-hero asset with the Whetstone branding.
- Blog post canonical-mirror update for the rename and current component counts (30 skills, 19 agents, 22 commands).
- Announce + cross-promotion docs modernized for post-rename install paths and `~/ai/promotion/` integration.

## [4.0.0] - 2026-05-02

Major: rename from `compound-engineering` to `whetstone`. Repo, plugin name, marketplace install string, env var, Bun bin, and cache path all change. Slash commands stay `/ia-<name>` (introduced in 3.x), so day-to-day usage is unaffected once the new marketplace is added. The release also bundles the post-rename sync, audit, and diagnose-negatives passes plus a long-overdue clawhub publishing fix that stops republishing every skill on every release.

### Migration

Existing installs need to repoint at the new marketplace. The old GitHub URL stays alive as a redirect via a squat repo, but the `/plugin install compound-engineering` command no longer works.

```
/plugin marketplace remove iliaal-marketplace
/plugin marketplace add https://github.com/iliaal/whetstone
/plugin install whetstone@iliaal-marketplace
/reload-plugins
```

If you used the env var `COMPOUND_PLUGIN_GITHUB_SOURCE` or the Bun bin `compound-plugin`, they're now `WHETSTONE_GITHUB_SOURCE` and `whetstone` respectively. The local cache directory moved from `~/.cache/compound-engineering/` to `~/.cache/whetstone/`.

### Changed

- **Rename**: every reference to `compound-engineering` as the plugin or repo identity is now `whetstone`. The old GitHub repo (`iliaal/compound-engineering-plugin`) was renamed to `iliaal/whetstone`; a squat repo at the old slug holds a redirect README. ClawHub slugs (`compound-eng-<skill>`) are intentionally frozen: preserves existing `npx skills add` and `clawhub install` URLs. Edge profile name (`compound-engineering`, port 9225) frozen for the same reason: existing browser sessions stay valid.
- **`scripts/publish-clawhub.sh`**: change-detection via `distillery/.skill-versions.json`. Skips skills whose `content_changed` is older than the version being released, so unchanged skills don't get a no-op republish on every release. Default behavior at v3.0.5 baseline: 4-7 skills publish per release instead of all 30. New `--force` flag bypasses the check (escape hatch for references-only edits, since the manifest hashes only `SKILL.md`). New `--skill <name>` mode also bypasses for one-off republishes. Pre-existing rate-limit handling and slug-prefix logic unchanged.
- **`ia-simplifying-code`** Verify section: added a 5th bullet that anchors test scope to the importer count surfaced in step 1 (Surface assumptions). Replaces the prior vague guidance with a measurable signal: zero external importers means scoped tests; one or more or shared/utility code means tests covering each importer; full suite only when the runner has no path-scoping mechanism.
- **`ia-brainstorming`** Phase 2.5 anti-patterns: tightened the "synthesis as proposal pitch" bullet with explicit position-independence. Plan-body content is banned regardless of where it appears, including nested inside a bucket bullet's commentary or sub-bullets. A structurally-legal placement does not legitimize plan-body content. (Position-independence is a defensive clarification; the original content-typed rule was already substantively correct.)
- **`ia-planning`** description: scoped to implementation tasks only. Added explicit "research/scanning/audit work that produces reports rather than code" exclusion. Prior description was over-broad and 4/4 negative cases on codesage were research-task misfires that added file-based scaffolding to non-coding work. Source: diagnose-negatives.
- **`hooks/skill-patterns.sh`** `SKILL_MAINT_SUPPRESS`: added `ia-debugging`. 4/4 negative cases were plugin-maintenance tasks (auditing, skill restructuring, repo scanning) misfiring as debugging because words "errors", "broken", "fix" appear in those prompts. Same pattern as the 10 skills already in the suppress list; analyze-outcomes showed 36% negative rate on `-home-ilia-ai-php` pre-rename data.
- **`commands/ia-compound.md`** line 88: fixed stale skill name in the pseudo-Skill code block (`compound-docs` → `ia-compound-docs`). Surrounding prose at line 87 was already correct; the code block was a post-rename leftover.
- **`distillery/scripts/distiller.py`** `_NEGATIVE_SIGNAL_PATTERNS`: extended the existing `\bwrong\s+(?:file|approach|direction)\b` pattern with 10 additional nouns (place/spot/level/date/time/number/line/tag/column/reason). Added `\bwas\s+wrong\b` (corrective framing, "framing it…was wrong", ~5 hits) and `\bdoing\s+\S+\s+wrong\b` (process correction, "you doing %s wrong"). Conservative narrow patterns over bare `\bwrong\b` to preserve precision. Source: discover-signals (18 unique `wrong` hits).
- **`distillery/scripts/test_distiller.py`**: added two `TestNegativeSignalPatterns` methods (4 TP + 4 TN, 16 assertions total) regression-testing the new wrong-extensions. Pytest now runs 4 methods in this class, all green.
- **`README.md`**: install instructions corrected to qualified marketplace form (`/plugin install whetstone@iliaal-marketplace`) and `/reload-plugins` step added. Aligns with what `/plugin install` actually outputs.

### Removed

- **Repo identity `compound-engineering-plugin`**: gone (now redirects to `whetstone`).
- **Plugin name `compound-engineering`**: gone (now `whetstone`).
- **Env var `COMPOUND_PLUGIN_GITHUB_SOURCE`**: gone (now `WHETSTONE_GITHUB_SOURCE`).
- **Bun bin `compound-plugin`**: gone (now `whetstone`).

## [3.0.5] - 2026-04-29

Sync from upstream CE plus reactive audit. Seven patterns adopted from EveryInc's plugin and harness session anomalies; twelve quality fixes follow-on. Brainstorm and plan flows gain a Stated/Inferred/Out-of-scope checkpoint before doc-write so scope misreads surface while still cheap. Swarm orchestration learns to queue overflow when the harness caps active subagents instead of silently dropping work. Compound-refresh checks inbound citations before archive so substantive references don't dangle. The negative-signal classifier sheds a narration false-positive that was diluting the corpus.

### Changed

- **`ia-brainstorming`**: new Phase 2.5 Pre-Write Scope Synthesis between approach selection and doc capture. Three-bucket structure (Stated / Inferred / Out-of-scope) plus a 1-3 line prose gloss; granularity rule keeps file paths and schema specifics out of bullets; revisions force re-presentation; floating questions get batched and resolved before presenting. Headless mode (`/ia-lfg`, `disable-model-invocation`) routes Inferred bets to a `## Assumptions` section in the Phase 3 doc instead of into Key Decisions, with the same headless carve-out extended to Phase 4 user approval.
- **`ia-orchestrating-swarms`**: bounded-parallelism rule for harness subagent caps. When fan-out exceeds the active-subagent limit, queue the overflow, treat capacity-related spawn errors as backpressure (described as a category, not a magic-string list), and re-dispatch as slots free. Records an agent as failed only on non-capacity errors.
- **`ia-code-review`**: gates the `gh api comments` fetch behind a `hasPriorComments` projection from `gh pr view --json reviews,comments --jq '...'`. Approval-only review clicks excluded from the gate; null-defensive on PRs with no review array. Skips the prior-comments pass entirely when nothing is there to verify.
- **`ia-git-worktree`**: documents the fresh-base branch creation logic the manager script implements: `git fetch --no-tags origin <base>`, then prompt the user to distinguish stale-base contamination from forgot-to-branch when unpushed commits exist on local `<base>`. Default fallback is branch from `origin/<base>` and surface the unpushed commits in the change summary.
- **`/ia-compound-refresh`**: Step 4b inbound-link check before Archive: searches both basename and the path-relative-to-`docs/solutions/` to catch path-qualified citations and avoid cross-subdir false matches; classifies each citation as decorative / substantive / mixed, downgrading Archive to Replace when substantive references exist. Step 4c surfaces every non-`docs/solutions/` file the apply pass will touch in a Cross-file edits table; Step 5 confirms them explicitly.
- **`hooks/skill-patterns.sh`**: three additions to `SKILL_MAINT_SUPPRESS` from session anomalies: `ia-compound-docs` (n=11, 36.4% neg, +11pp over global), `ia-terraform` (n=7, 28.6% neg, +10pp), `ia-python-services` (n=14, 21.4% neg, +10pp). All three fire on plugin-maintenance prompts where their names appear as references rather than user requests. Corrected the misleading rationale on the existing `ia-react-frontend` entry: the `js` project-type guard does exist; MAINT backstops misfires the guard can't cover.
- **`distillery/scripts/distiller.py`**: added `^\s*i asked\s+(?:you|claude|the agent|already)\b` to `_NEGATIVE_SIGNAL_PATTERNS`. Catches the user reminding the agent of explicit prior instruction at message start, distinct from the existing `\bi already asked\b`. The 2nd-person-target requirement prevents matching benign narration like "I asked the API to return JSON" or "I asked for a review of the code." Discovered via `discover-signals` (6 unique hits).
- **`distillery/scripts/test_distiller.py`**: new `TestNegativeSignalPatterns` class with 8 cases (4 positive matches, 4 narration false-positives) regression-testing the new pattern. Pytest now runs 149 tests.

## [3.0.4] - 2026-04-27

Audit-driven hardening pass and Tier 1+2 validator/contract upgrades. No new components: all changes tighten existing skills, agents, and commands. Cost-of-runtime drops via four opus → sonnet agent downgrades (architecture, cloud, database, performance, plus the dishonestly-labeled pr-comment-resolver). Stale `/feature-video`, `/test-browser`, `/triage`, and `/resolve-todo-parallel` invocations from the v4 rename sweep finally caught and fixed across seven command files. Validator gains coverage-matrix rules, fixture floors, and SPEC.md MACHINE_PATH_LEAK enforcement.

### Added

- **`class:` frontmatter taxonomy** on every skill (`language` / `discipline` / `workflow` / `meta` / `tool`). Validator rejects unknown values; `/write-skill` asks for the class up front. Helps disambiguate routing and surfaces scope mismatches.
- **Per-skill `SPEC.md` maintenance contract** for all 30 skills. Seven required headings define lookup-need, scope, success criteria, and references. New `scripts/generate-spec.py` scaffolds these from the SKILL.md + fixtures.
- **`/write-skill` command** (project-local): author a new skill from scratch with paired trigger fixtures and full validation, including Skill Independence rule, SOURCES.md ledger, and SPEC.md scaffolding.
- **Validator tier 1 gates**: fixture coverage floors (5 positive + 5 negative cases minimum per skill), MACHINE_PATH_LEAK gate extended from SKILL.md to SPEC.md, coverage-matrix `partial → actionable` rule.
- **`v3-to-v4-migration.md`** reference under `ia-tailwind-css/`: extracted breaking-change table out of the SKILL body to keep current v4 patterns front and center.
- **`/diagnose-negatives` smallest-failing-decision rubric**: diagnose runs now include an `EX-NNN` evidence schema (kind/origin/source/status/expected/observed/skill_delta/anonymization).

### Changed

- **Four agents downgraded opus → sonnet**: `ia-architecture-strategist`, `ia-cloud-architect`, `ia-database-guardian`, `ia-performance-oracle`. Read-only review work; opus reserved for adversarial reasoning (`ia-security-sentinel`) and persona judgment (`ia-kieran-reviewer`).
- **`ia-pr-comment-resolver`** demoted opus → sonnet, gained a `tools:` allowlist, and had its description and body rewritten to drop the "mechanical" framing: the agent does side-effect tracing, pattern compliance, and push-back judgment, not pure typo work. Now also threads resolution replies inline via `gh api ... in_reply_to=`.
- **Three agents** (`ia-best-practices-researcher`, `ia-bug-reproduction-validator`, `ia-code-simplicity-reviewer`) added explicit `model: sonnet` instead of inheriting the default.
- **Three agents** (`ia-infrastructure-engineer`, `ia-figma-design-sync`, `ia-design-iterator`) added explicit `tools:` allowlists for auditable capability surfaces.
- **Three agent descriptions** tightened for trigger differentiation: architecture-strategist now triggers on multi-module refactors, simplicity-reviewer on YAGNI suspicion, kieran-reviewer on line-level Py/TS quality.
- **Stale slash-command refs eliminated** across `ia-review`, `ia-feature-video`, `ia-test-browser`, `ia-triage`, `ia-work`: `/feature-video` → `/ia-feature-video` (×4), `/test-browser` → `/ia-test-browser` (×6), `/resolve-todo-parallel` → `/ia-resolve-todo-parallel` (×4), `/triage` removed (no such command), and a corrupted mid-sentence injection at `ia-review.md:35` rewritten cleanly.
- **STATUS enum deduplicated**: DONE / DONE_WITH_CONCERNS / BLOCKED / NEEDS_CONTEXT now defined once in `ia-verification-before-completion`; `ia-debugging` and `ia-orchestrating-swarms` link instead of redefining.
- **`ia-meta-prompting`**: `/ia-verify` pattern renamed to `/verify-think` to resolve collision with the `/ia-verify` slash command. `/flip` directive rewritten with concrete trigger ("identify the default approach, then propose an alternative using a different mechanism").
- **`ia-react-frontend`**: removed two restated AbortController/ignore-flag cancellation lists in race-class items 2 and 4; canonical hierarchy lives in Effect rules only.
- **`ia-frontend-design`**: dropped overly broad `paths` trigger (was firing on every TSX/JSX edit, not just visual design work). Banned-AI-patterns body collapsed to one-line summary; reference owns the explanations.
- **`ia-debugging`**: process steps renumbered from `0/1/1b/1c/2/3/4` to flat `0–6`. Description triggers expanded to include "broken" and "not working as expected".
- **`ia-orchestrating-swarms`**: file-overlap detection now ships as a runnable bash one-liner, not just prose.
- **`ia-document-review`**: hard ceiling at 4 refinement passes ("converged — further changes require new direction"). Was previously unbounded on user "continue".
- **`ia-postgresql`**: "drop unused indexes" rule gained the uptime caveat (`pg_stat_database.stats_reset` check): prevents dropping a primary key on a freshly restarted DB or read replica.
- **`ia-rust-systems` and `ia-nodejs-backend`**: removed "2-3x faster" benchmark claims (date-pinned and unverified).
- **`ia-nodejs-backend`** description: appended trigger keywords (REST endpoints, middleware, Koa, tRPC, Bun).
- **`ia-md-docs`** report format: replaced Unicode `✓` / `⊘` with `[OK]` / `[--]` to keep AI-tells out of generated output.
- **`ia-reflect`**: 10-item cap consolidated to single source with rationale (drop noise rather than batch/split).
- **`ia-resolve-todo-parallel`**: subagent contract spelled out (todo path, verification command, structured STATUS return); references `ia-orchestrating-swarms` for the dispatch contract.
- **`ia-review` and `ia-verify`** now state their boundary explicitly: verify is the pre-PR static gate, review is the multi-agent design-level analysis.
- **README rewrite**: hero/before-after images, tightened structure, emoji section headers, plain-text star CTA.
- **9 trigger-pattern blind spots** tightened in `skill-patterns.sh` based on Tier 1 backfill evidence.
- **`ia-agent-native-architecture/references/mobile-patterns.md`** split by lookup need into `mobile-cost.md`, `mobile-execution.md`, `mobile-storage.md`: easier to load just the relevant slice.

### Fixed

- **`distillery/scripts/test_distiller.py::test_perfect_fixture_passes`**: pre-existing unit test that predated the coverage-floor gate; updated fixture from 1+1 to 5+5 cases to match the contract that's now enforced.
- **Trigger fixtures** for 22 skills bumped to meet the new 5+5 coverage floor.



Fixes a meta-task injection misfire surfaced by session-based audit: plugin-maintenance prompts (`/sync-from-repos`, `/audit-plugin`, `distiller.py` runs) were injecting ia-brainstorming, ia-writing-tests, and ia-planning whenever those skill names appeared as file-path or command references, even though the user wasn't invoking them. Session evidence: 85% / 100% / 100% of each skill's negative-signal sessions were maintenance prompts, not genuine usage.

### Changed

- **`hooks/inject-skills.sh`**: added maintenance-context detection. The hook now inspects the prompt for plugin-internal markers (`plugins/compound-engineering/{skills,agents,commands}/`, `distiller.py`, `skill-patterns.sh`, `/sync-from-repos`, `/audit-plugin`, `/analyze-misfires`, `/diagnose-negatives`, `/evolve-skill`, `/eval-skills`). When any match, skills listed in the new `SKILL_MAINT_SUPPRESS` array are skipped.
- **`hooks/skill-patterns.sh`**: new `SKILL_MAINT_SUPPRESS` associative array listing `ia-brainstorming`, `ia-writing-tests`, `ia-planning`. Complements the existing `SKILL_PROJECT_TYPES` negative filter. Additions go here when future audits surface skills whose names over-match in maintenance contexts.
- **AGENTS.md**: directory tree updated to reflect the flat `agents/` layout (the straggler from v3.0.2 that release.sh's staging list didn't pick up).

### Fixed

- **Injection misfires on plugin-maintenance tasks**: three skills that used to fire whenever their name was mentioned in a sync/audit/distiller prompt now correctly stay out of the way. Expected impact: brainstorming's global negative rate drops from 38.2% toward ~5%; writing-tests 22.7% → near-zero; planning 50% → near-zero.

### Added

- **`distillery/tests/fixtures/semantic-triggers.jsonl`**: three regression cases locking in the maint-context suppression. Each exercises a distinct maintenance marker (skill path reference, distiller command, repo comparison) and asserts the three suppressed skills stay out.

## [3.0.2] - 2026-04-24

Flattens the agents directory. All 19 agents move from `agents/<category>/ia-X.md` to `agents/ia-X.md`, shortening each agent's fully-qualified identifier from `compound-engineering:<category>:ia-X` to `compound-engineering:ia-X` and freeing another ~43 tokens in the session system prompt. Category grouping survives editorially in README.md.

### Changed

- **Agent layout flattened**: the `review/`, `workflow/`, `research/`, `design/` subdirectories are gone; all agents live directly under `plugins/compound-engineering/agents/`. This matches the existing flat `skills/` convention.
- **Link paths in agents** updated from `../../shared-references/X.md` → `../shared-references/X.md` and `../../skills/Y/references/Z.md` → `../skills/Y/references/Z.md` in the four agents that load cross-tree references (ia-security-sentinel, ia-database-guardian, ia-infrastructure-engineer, ia-learnings-researcher).
- **README.md agent tables** keep the Review/Research/Design/Workflow grouping manually: the categories remain useful for human navigation even though the filesystem no longer reflects them. Agent link paths updated from `agents/<category>/<name>.md` → `agents/ia-<name>.md`, also fixing pre-existing broken links that were missing the `ia-` prefix.
- **AGENTS.md / CLAUDE.md** directory tree and naming rules updated to reflect the flat layout.

### Notes

- Anyone invoking agents via `Task(compound-engineering:<category>:ia-X, ...)` must drop the category segment. No files in this repo used the fully-qualified form, so internal callers are unaffected.

## [3.0.1] - 2026-04-24

Patch release bundling v3.0.0 migration stragglers with plugin-hygiene cleanup. Fixes six phantom subagents registered from `agents/*/references/`, trims four over-budget agent descriptions, rewrites `/ia-setup` as a diagnostic-first command with a bundled health check, and adds local tag-sync to `release.sh` so `git tag` stays consistent with remote after each ship.

### Added

- **`plugins/compound-engineering/scripts/check-health.sh`**: declarative deps array (git, gh, jq, python3, claude recommended; node, npm, codex, playwright, edge-cdp optional) with traffic-light diagnostic output. Platform-aware (apt vs brew) and supports `--version` for plugin version display.
- **Validator checks** (`distillery/scripts/distiller.py validate-plugin`): `PHANTOM_AGENT` (HIGH) flags `.md` files under `agents/*/references/` that get auto-registered by Claude Code as phantom subagents; description-length check on agents mirrors the existing skill check at >80 tokens (HIGH).
- **`plugins/compound-engineering/shared-references/`**: new plugin-root directory for cross-agent reference content that shouldn't be scanned as invokable agents. Six files relocated from `agents/*/references/`.
- **v3.0.0 migration stragglers** finally landing in git: `src/commands/cleanup.ts` Bun CLI subcommand for stale Codex/OpenCode installs, AGENTS.md ia- naming convention section with the "No personal-machine paths" and "description-as-shortcut" rules, and `.claude/commands/*.md` reference updates from `workflows:` → `ia-` and wiki paths → `docs/audit/`.

### Changed

- **`/ia-setup`** rewritten as diagnostic-first. Phase 1 runs `check-health.sh` and offers per-tool install loop with approval and post-install verification. Phase 2 preserves the existing review-agent wizard so `/ia-review` and `/ia-work` keep reading `compound-engineering.local.md` unchanged. Adds PHP to stack detection.
- **Agent descriptions trimmed** to fit the 80-token budget (freed ~195 tokens in every session's system prompt):
  - `ia-infrastructure-engineer`: 157 → 74 tokens
  - `ia-deployment-verification-agent`: 117 → 65 tokens
  - `ia-bug-reproduction-validator`: 101 → 58 tokens
  - `ia-architecture-strategist`: 85 → 68 tokens
  - Common pattern cut: inline cross-agent routing ("For X, use Y-agent"). Routing belongs in dispatching commands, not every agent's description.
- **`scripts/release.sh`** appends `git fetch --tags` after `gh release create`. Previous releases created tags on the remote via GitHub releases, but local never auto-fetched them, so local `git tag` drifted far behind origin (7 local vs 15 remote as of v3.0.0).

### Fixed

- **Phantom subagents**: Claude Code's plugin loader recursively registers every `.md` under `agents/` as an invokable subagent. Six reference files under `agents/review/references/` and `agents/workflow/references/` were polluting `/context` and the agent tool list as `compound-engineering:*:references:*` entries with no frontmatter. Moved to `shared-references/` outside the agents tree; link paths in three parent agents updated from `./references/X.md` to `../../shared-references/X.md`. ~260 tokens freed per session.

## [3.0.0] - 2026-04-23

**Breaking**: every skill, agent, and command now carries an `ia-` prefix. The `workflows:` command namespace is gone: `/workflows:plan` is now `/ia-plan`. Any project referencing `compound-engineering:code-review` or similar must update to `compound-engineering:ia-code-review`. See migration note below.

The release bundles the prefix rename with a heavy sync + audit pass: 19 new reference files across 10 skills and 3 agents, walker fixes in the validator, a new Bun CLI `cleanup` subcommand for stale Codex/OpenCode installs, and substantial content additions sourced from EveryInc's compound-engineering-plugin and openai/claude-code-security-review.

### Migration

- Replace every `/workflows:<name>` with `/ia-<name>`.
- Replace every `compound-engineering:<name>` plugin-namespaced reference with `compound-engineering:ia-<name>`.
- ClawHub slugs (`compound-eng-<name>`) and the `ai-skills` mirror (`npx skills add iliaal/ai-skills -s <name>`) are unchanged: existing installs keep working. The `ia-` prefix lives only inside the plugin directory.
- External-project refs already updated for known sites: `~/.claude/commands/dual-review.md`, `~/ai/codesage/.claude/commands/release.md`, `~/ai/php/.claude/commands/{php-improve,php-respond}.md`, `~/ai/php/.claude/skills/php-bug-fixer/SKILL.md`, `~/ai/last30days-skill/REFACTOR_TODO.md`.
- Historical artifacts (`docs/brainstorms/*`, `.claude-cycles/*`) left as-is: frozen records.

### Added

- **Bun CLI `cleanup` subcommand** (`src/commands/cleanup.ts`): moves stale installs to a timestamped backup under `~/.cache/compound-engineering/legacy-backup/`. Supports `--target codex|opencode|kilocode|agents` and `--dry-run`.
- **README install sections**: per-target Codex and OpenCode headings with copy-paste commands and cleanup instructions. Acknowledgements section crediting EveryInc/compound-engineering-plugin and ComposioHQ/awesome-claude-skills.
- **code-review/references/review-traps-catalog.md**: 15 portable review-trap patterns with Trap / Reality / Fix: reachability-before-severity, docs-idiom smoke test, convention-from-3-files, speculative future-design, paired-enum drift, cross-repo contract staleness, PHP 8 null-property-access semantics, Laravel 11+ UUID-v7 chronological sort.
- **code-review/references/{check-categories,action-routing,severity-and-confidence}.md**: What-to-Check lists, 4-tier fix-application taxonomy, 5-band confidence rubric extracted for load-on-demand.
- **security-sentinel references**: `security-fp-suppression.md` (hard exclusions, confidence floor, severity gates, project-level overrides), `security-threat-modeling.md` (STRIDE process + output format), `security-adversarial-pass.md` (happy-path hunt, silent failures, trust-boundary tracing), `security-requirements-checklist.md` (13-item pre-report pass).
- **rust-systems references**: `build-profiles.md` (release/release-dbg/release-min + mold linker), `ci-pipeline.md` (rustsec audit, cargo-llvm-cov, rust-cache, matrix strategy), `production-resilience.md` (fail-fast config, health endpoints, graceful shutdown, retries, timeouts), `observability.md` (tracing init recipe, correlation IDs, metrics, distributed tracing).
- **orchestrating-swarms references**: `resilience-patterns.md` (cascade prevention, recovery strategy, mid-pipeline compensation, post-failure synthesis), `anti-sycophancy.md` (cold-start isolation, fresh instances per round, label randomization, convergence detection), `quick-reference.md` (spawn/message/task/shutdown snippets), `primitives.md` (glossary + file layout), `dispatch-anti-patterns.md` (router persona, persona-calls-persona, sequential paraphraser, deep persona trees).
- **frontend-design references**: `premium-details.md` (`<kbd>` keystroke rendering, faux-OS window chrome, hero image fade, banned meta-labels, baseline alignment, browser-automation safety boundary), `mobile-and-performance.md` (single-column below `md:`, 44x44 touch targets, rotation-on-mobile, GPU-composited animation, z-index discipline).
- **planning/references/plan-deepening.md**: `/deepen-plan` workflow, per-section enhancement format, Enhancement Summary block.
- **writing-tests/references/rationalization-table.md**: 13 rationalization-vs-reality rows for test-skipping pressure.
- **php-laravel/references/production-performance.md**: OPcache, JIT, preloading, Laravel deploy caches. Plus new **Common Pitfalls** section in the main SKILL.md documenting four Laravel-specific recurring bugs (mass-update event bypass, observer parent-scope cleanup, jsonb migration clobber, date-cast wire-format).
- **agents/review/references/database-review-triggers.md**: grep-first review triggers for JSON-column migration clobber, query-builder update skipping observers/audit, column rename missing JSON copies, DynamoDB FilterExpression+Limit pagination, full-attribute replace, paired-enum drift.
- **agents/workflow/references/docker-containerization.md**: Dockerfile best practices, image optimization, container security, graceful shutdown, Docker Compose dev-setup extracted from infrastructure-engineer.

### Changed

- **All skill / agent / command names renamed with `ia-` prefix**. 30 skills + 19 agents + 22 commands. The `workflows:` command namespace is dropped; those 6 commands now live directly under `commands/`. See migration.
- **`hooks/skill-patterns.sh`**: all array keys prefixed with `ia-`; regex strings unchanged (they match user speech, not skill names).
- **30 trigger regression fixture files** renamed to match (`distillery/tests/fixtures/triggers/ia-<name>.jsonl`).
- **security-sentinel**: three-phase methodology (Phase 0 project baseline, Phase 1 comparative analysis, Phase 2 category scans) replaces generic OWASP-style scanning. FP suppression is now a structured framework with hard exclusions, confidence floor (≥0.8), language-gated exclusions, and project-level override honoring: explicitly stricter than `code-review`'s general rubric for a deliberate precision trade-off. Exploit Scenario is now a required field for Critical/High findings.
- **verification-before-completion**: Verification Strategies by Change Type table (Frontend / Backend / CLI / Infra / DB migration / Refactoring). Mandatory adversarial probe for production-logic changes (boundary value, concurrency, idempotency, or orphan op).
- **orchestrating-swarms**: four named dispatch anti-patterns (router persona, persona calls persona, sequential paraphraser, deep persona trees) with why-it-fails for each.
- **code-review**: AI-generated code lens (over-engineering, defensive noise, cost bloat, scope drift) in the Adversarial pass with pointer to `code-simplicity-reviewer` for the 6-trap taxonomy. Project-level override discipline in Anti-Patterns in Reviews.
- **brainstorming**: info-dump + numbered clarifiers pattern for when user opens with rich context.
- **planning**: Execution Handoff section offering explicit Subagent-driven vs Inline choice after plan approval.
- **writing-tests**: Silent Failure Coverage subsection (empty catch, swallowed rejections, converted errors, missing async, no rollback) with assertion-pattern guidance. AI-Generated Test Smells anti-pattern section.
- **rust-systems**: `bytes::Bytes` zero-copy idiom, workspace-level `[workspace.lints.*]`, hot-path allocation reduction (`SmallVec`, `ArrayVec`, `dashmap`+`Box::leak` interning), Tower resilience layer stack naming, `cargo fuzz` for parsers.
- **writing**: `[CURLY-QUOTES]`, `[EMOJI]`, `[FALSE-RANGE]` tags added to long-form audit vocabulary.
- **frontend-design**: Premium Detail Patterns and Browser-Assisted Verification boundary folded in (both extracted to references for body-size discipline).
- **code-simplicity-reviewer**: six named over-production traps (while-I'm-here, for-future-flexibility, defensive-coding, modernization, consistency, cleanup) with scope self-check template.
- **reflect**: `remember:` high-confidence capture marker convention; optional UserPromptSubmit hook pattern documented.
- **document-review**: Step 7 Reader Test strengthened with concrete methodology. Predict 5-10 questions, dispatch fresh subagent, interpret confident-correct / confident-wrong / hedged / ambiguity-flagged outcomes.
- **Review and research agents**: `tools: Read, Grep, Glob, Bash` restriction added to accessibility-tester, architecture-strategist, cloud-architect, database-guardian, kieran-reviewer, performance-oracle, security-sentinel, git-history-analyzer. `tools: Read, Grep, Glob` (no Bash) on learnings-researcher.
- **CLAUDE.md working agreement**: added "no personal-machine paths in plugin files" rule (grep -rn '~/ai/' plugins/ pre-flight). Skill compliance checklist now documents the description-as-shortcut failure mode with concrete evidence.
- **Scripts**: `update-metadata.sh` walker excludes `*/references/*` (count fix). `publish-clawhub.sh` strips `ia-` before composing slug (existing URLs preserved). `mirror-to-ai-skills.sh` strips `ia-` on mirror write and rewrites SKILL.md frontmatter (existing `npx skills add` commands preserved). `generate-skill-hooks.sh` TIER_MAP and PROJECT_TYPE_MAP keys prefixed.
- **`distillery/scripts/distiller.py`**: walker skips `*/references/*` when enumerating commands and agents. Placeholder detection strips code blocks and skips forbidding-context sentences (`never use "TBD"`, `Forbid: TBD...`) before matching.

### Fixed

- **`commands/verify.md`**: YAML parse error from unquoted colon in description; frontmatter is now double-quoted.
- **security-sentinel Reporting Protocol** no longer conflicts with Audit Deliverable Format: bridge sentence clarifies the outer-envelope vs SS-NNN finding relationship.
- **`hooks/skill-patterns.sh`**: stale `Total skills: 29` annotation corrected to 30.
- **Body-size discipline**: 10 components brought at-or-near budget through reference extraction: `security-sentinel` 4793 → 3017 tokens; `orchestrating-swarms` 5818 → under 4K; `code-review` 5572 → 4021; `rust-systems` 5282 → 4179; `frontend-design` 5110 → 4183; `planning` 4481 → 4051; `writing-tests` 4254 → under 4K; `php-laravel` 4007 → under 4K; `database-guardian` 3671 → under 3K; `infrastructure-engineer` 3249 → under 3K.
- **Mechanical false positives** eliminated from validate-plugin output (4 reference-file EMPTY_DESCRIPTION walker bugs, 2 TBD-in-forbidding-rule placeholder bugs).
- Edge CDP framework migration (Edge launcher + `post-thread.py` now use the shared `edge-cdp` package).
- Announce tooling: marketing-hook pattern, top-N condensing, `.announce/` thread persistence instead of `/tmp`.
- Audit-plugin VAGUE_DESCRIPTION check, AGENTS.md workflow-description warning.
- README badges added; LICENSE mirrored to ai-skills.

### Removed

- **`workflows:` command namespace**: the 6 commands (`brainstorm`, `plan`, `work`, `review`, `compound`, `document-release`) moved from `commands/workflows/` to flat `commands/` with `ia-` prefix.
- **security-sentinel Operational Guidelines vague bullets**: "Always assume worst-case" and "Don't just find problems" removed; redundant with Adversarial Pass and Remediation Roadmap.
- **Compound-engineering sync log**: relocated to `docs/audit/audit-log.md` (in-repo, gitignored operational log).

## [2.56.1] - 2026-04-18

Broad hardening pass. Sync + audit cycle applied ~56 refinements across 10 skills, 3 agents, 1 command, and the root context files, plus two new reference files. No new components; existing content got sharper rules, tighter cross-references, and structural fixes exposed by the audit.

### Added

- **orchestrating-swarms/references/context-carry-forward.md**: decision table for long orchestrated sessions: Continue / Rewind / `/compact` / Subagent / `/clear`+brief. Rewind beats "correcting in place" because it drops the failed path from context instead of leaving it as a negative anchor.
- **writing/references/pr-descriptions.md**: PR/MR description style guide. Sizing matrix (1 sentence for trivial, full narrative for architecturally significant), Before / After / Scope-rationale frame, Mermaid-for-topology / table-for-grid rule, GitHub `#NN` auto-link trap, self-check list.
- **agent-native-architecture/references/dynamic-context-injection.md**: new Trust Levels principle. Three-tier model (trusted / semi-trusted / untrusted) with a concrete prompt-injection defense test: inject "ignore all prior rules" into a retrieved document and confirm the agent refuses.

### Changed

- **react-frontend**: 5-class race taxonomy. Lifecycle cleanup gaps, remount-timing mistakes, boolean-as-state when UI has more than two modes, stale promises / timers without cancel, per-element handlers where delegation is safer. Each class framed around its production signal, not the rule. Data-fetching cancellation unified: `AbortController` for fetch, `ignore`-flag for non-cancellable promises, React Query covers both.
- **code-review**: Fix-First Classification renamed to Action Routing with a 4-tier split (`safe_auto` / `gated_auto` / `manual` / `advisory`) plus a conservative-route merge rule so a loose classification never promotes a boundary-crossing change to auto-fix. Integration section maps these to `receiving-code-review`'s AUTO-FIX / ESCALATE vocabulary. Configuration profile in `language-profiles.md` promoted from 4 prose bullets to numbered CFG-001 through CFG-006 checks (magnitude-change, timeout hierarchy inversion, pool mismatch, env drift, rollback gap, observability gap).
- **code-review/references/deep-review.md**: reviewer prompt gains DO / DON'T preamble. Read the actual code, don't take the PR description at face value, don't rubber-stamp sections you didn't open. Merge algorithm gains a fingerprint-first preamble; two-agent overlap now tags `MULTI-SPECIALIST CONFIRMED (s1 + s2)` with +0.05 confidence, three-agent with +0.10 (applied once per group). Output header reports K-at-3+ / M-at-2 counts so reviewers can scan for convergent signal without reading every finding.
- **code-review/references/reliability-patterns.md**: double-retry stacked anti-pattern. Application `@retry` on an auto-retrying SDK multiplies attempts (3×3 = 9) and the backoff compounds; audit the client's default retry policy before wrapping it, and retry at exactly one layer.
- **orchestrating-swarms**: BLOCKED triage decision tree. Missing context re-dispatches same agent, reasoning ceiling escalates model, task-too-large splits, spec-wrong escalates to human. Pre-dispatch file-intersection check as a runnable safety gate with a "no git / no test suite in parallel" constraint embedded in dispatch prompts. Fresh-agent rule on every reviewer re-dispatch across rounds: reviewers carrying memory from a prior round anchor on their earlier verdicts and miss regressions from fixes. NEEDS_CONTEXT aligned to "start or continue" across orchestrating-swarms / verification-before-completion / debugging.
- **deployment-verification-agent**: Rollout Decision Thresholds table with quantified advance / hold / rollback bands for error-rate delta, p95 latency delta, client JS errors, and business metric delta. Stages protocol with SEV-level calibration note. Feature-Flag Lifecycle requirements: owner, expiration date, 2-week cleanup after 100% rollout, no nested flags, both states exercised by CI.
- **performance-oracle**: Core Web Vitals thresholds section. LCP (≤2.5s / ≤4.0s / >4.0s), INP (≤200ms / ≤500ms / >), CLS (≤0.1 / ≤0.25 / >) with Poor-band classification as Critical and Needs-improvement as Important.
- **verification-before-completion**: Scope Confirmation pre-Edit gate for ambiguous-scope imperatives ("migrate my project", "refactor everywhere", "update across the app"). Surface concrete blast radius with `rg` breakdown before any Write or Edit: imperative phrasing is not the same as defined scope.
- **agent-native-architecture**: Context Injection checklist gains a trust-levels bullet pointing at the new Trust Levels principle. Tool Design checklist adds Eval Gate (10 Q/A pairs, 9/10 CI threshold, closed-data multi-hop tests) surfaced into the body from the MCP tool-design reference.
- **receiving-code-review**: 4-tag false-positive taxonomy for dismissed suggestions (FP-ASSUMPTION / FP-CONVENTION / FP-ALREADY-HANDLED / FP-OUT-OF-SCOPE) with a push-back mapping column so dismissals cite structured reasoning. Integration section cross-maps to code-review action-routing tiers.
- **workflows:review**: per-agent `.review/NN-<agent>.md` artifact persistence for large reviews (8+ agents OR diff with more than 500 changed lines per `git diff --shortstat`). Missing-file recovery rule so a crashed specialist doesn't silently lose coverage at synthesis. `.review/` is transient scratch (gitignored), NOT a Protected Artifact.
- **repo-research-analyst**: iterative retrieval pattern. Cycle 1 uses broad terms to discover the repo's own vocabulary ("throttle" not "rate-limit"); cycle 2 refines with learned terminology; stop at 3+ relevant hits or 3 cycles.
- **frontend-design**: H1 2-3 line iron rule (ultra-wide containers like `max-w-5xl`, `clamp(3rem, 5vw, 5.5rem)` for fonts that scale down instead of wrapping). Mobile Collapse Mandate: asymmetric layouts above `md:` must collapse to `w-full px-4` below 768px, 44×44px minimum touch targets, no rotations or negative-margin overlaps on mobile. Bento-grid `grid-flow-dense` rule and hero scroll-filler ban added to `banned-ai-patterns.md`. Cross-card baseline alignment check added to `redesign-audit.md`.
- **md-docs**: Monorepo Context Loading section. Ancestors load at startup walking up, descendants lazy-load on subtree access, siblings never load: put shared conventions at the root, package-specific at each package root.
- **simplifying-code**: Step 6 pre-submit scope audit. Walk every changed line and ask "does the task explicitly require this?" If no, revert and list as a follow-up.
- **writing**: PR / MR Descriptions section cross-references the new reference file.
- **CLAUDE.md / AGENTS.md**: description must describe *when* to invoke the skill (trigger conditions), never *how* the skill proceeds step-by-step. Restating the body's procedure in the description causes Claude to follow the description and skip the skill content.
- Description refinements on `brainstorming`, `meta-prompting`, `planning`, `verify`, `agent-native-audit`, `deepen-plan`, and `workflows:compound` for sharper trigger fit.
- **distillery**: new `analyze-outcomes` command surfaces (skill, project) pairs whose negative rate exceeds the global average by more than 10pp. `model_baseline_prefixes` tracking in the skill manifest filters stale sessions from retired runtime models. `VAGUE_DESCRIPTION` added to the validator's anti-pattern taxonomy.
- Keep a Changelog reference updated from 1.0.0 to 1.1.0.

### Fixed

- `deployment-verification-agent`: Rollout Decision Thresholds and Feature-Flag Lifecycle promoted from H3 inside the Go/No-Go checklist template to H2 peers after it. Restored "Sample console verification" as the tail of section 6 Post-Deploy Monitoring: the earlier insertion had orphaned it.
- `workflows:review`: heading renamed "Per-phase artifact persistence" to "Per-agent artifact persistence" (files are per-agent; "phase" already means the command's numbered sections). "500 lines" threshold made measurable as "500 changed lines per `git diff --shortstat`".
- `code-review/references/deep-review.md`: merge-algorithm preamble clarifies that fingerprinting runs before the numbered rules, so the single-agent rule has a defined basis to operate on. Confidence boost applied once per group, not stacked across rules 6 and 7.
- `code-review/references/language-profiles.md`: dropped the false "same way as TS-003 or PY-002" precedent claim: sibling profiles have no numbered IDs, so the comparison didn't hold.
- `frontend-design/references/redesign-audit.md`: check #16 reformatted from 3-sentence declarative to single-question interrogative matching siblings 1 through 15.
- `announce` (internal): Edge profile moved to the Windows path. `post-thread.py` now defaults to draft-only.
- `README`: `rust-systems` row added to the skills table; `release.sh` now stages the README so documentation ships with each release.

## [2.56.0] - 2026-04-14

New `rust-systems` skill brings the language-skill roster to four (Python, Node, PHP, Rust). Covers edition-2024 Rust across CLI tools, axum services, and cargo workspaces, with discipline that targets the gaps LLMs consistently miss in Rust code: `unwrap` creep, unsafe without SAFETY comments, silent feature-flag degradation, and `tokio::sync::Mutex` where `RwLock` or `ArcSwap` would fit. Two focused references for clap-derive CLIs and axum service layout.

### Added

- **rust-systems skill**: new language skill for application-layer Rust (no embedded / no_std). Core SKILL.md covers cargo/clippy/rustfmt/nextest tooling, workspace layout with inward-only deps, `thiserror` in libraries / `anyhow` in binaries, ownership signatures, tokio patterns (JoinSet, CancellationToken, bounded mpsc, Semaphore, RwLock for read-heavy state), unsafe discipline with SAFETY comments and miri, production resilience (fail-fast config, `/health` vs `/ready`, graceful shutdown, backon retries, connection pools), tracing+metrics observability. Feature gates must error on runtime mismatch, never silently degrade.
- **rust-systems/references/cli-tools.md**: clap derive patterns, layered `LowArgs → HiArgs` parsing for non-trivial CLIs (ripgrep-style), config layering (defaults → XDG → project → env → flags), stderr logging with TTY-aware progress, `assert_cmd` CLI testing.
- **rust-systems/references/axum-service.md**: project layout (routes → services → repos), AppState with `Arc` inside, `IntoResponse` error envelope from `thiserror`, `ValidatedJson` extractor, tower middleware order, `tokio::signal` graceful shutdown, `sqlx::query_as!` compile-time macros with offline `.sqlx/` cache, `tower::ServiceExt::oneshot` for router tests.
- **rust-systems trigger pattern**: added to `hooks/skill-patterns.sh` (Tier 2) with 18 regression fixtures at precision 1.0 / recall 1.0. Handles `cargo`, `clippy`, `tokio`, `axum`, `clap`, `async rust`, `JoinSet`, and `Cargo.toml` triggers without misfiring on Python/Node/PHP/bash/Terraform prompts.

### Changed

- **code-review**: merged Maintainability and Readability subsections under "What to Check". Three of five Maintainability items (naming, function length, nesting depth) duplicated the Readability list. Consolidated section preserves Readability's measurable thresholds ("3 levels of indentation", "forces scrolling") and keeps Maintainability-unique items (God classes / SRP, leaky abstractions).
- **code-review**: test-file exclusion added to Review Mode Selection signals. Lines/files/directory counts now exclude `tests/`, `__tests__/`, `*.test.*`, `*.spec.*`, `*_test.*` paths so boilerplate-heavy test expansions don't falsely trigger deep review. Both totals reported for transparency.
- **code-review/references/false-positive-suppression.md**: clarified the vague "already addressed in the diff" example under Readability-aiding redundancy. Now explicit: author fixed it in a later commit within the same diff, flagged it in their own PR comments, or a prior reviewer resolved it.

## [2.55.1] - 2026-04-12

Model tier review and full plugin audit. Haiku was assigned to review tasks that require reasoning about absence (untested paths, missing error handling, breaking API changes), producing shallow or missed findings. Upgraded all deep-review specialists and key agents to appropriate tiers. Cleaned up dead references, dangling cross-refs, and redundant content.

### Changed

- **deep-review specialists**: all 6 former-haiku slots (testing, maintainability, performance, reliability, cloud-infra, api-contract) upgraded to opus. These reason about what's absent in code, not pattern-match what's present.
- **pr-comment-resolver**: haiku → opus. Implementing PR review comments is authoring-level work.
- **accessibility-tester**: haiku → sonnet, description updated to WCAG 2.1/2.2 (2.2 current since Oct 2023).
- **infrastructure-engineer**: added `model: sonnet` (CI/CD, Docker, tracing, incident triage).
- **deployment-verification-agent**: added `model: sonnet` (runbooks with SQL queries and rollback procedures).
- **php-laravel**: replaced ambiguous "Fat models, thin controllers" with clear boundary. Models own domain behavior, services own orchestration.
- **react-frontend**: React Compiler install instruction updated to framework-first config path (Next.js `reactCompiler: true`).
- **python-services**: added `uv run ty check .` to Verify section; `ty` was listed as a tool but never enforced.
- **repo-research-analyst**: replaced off-stack Ruby ast-grep example with PHP.
- **code-simplicity-reviewer**: removed "Great!" filler from invocation example.
- **orchestrating-swarms**: trimmed redundant "Best Practices" section (3 items already covered by Dispatch Discipline and QA retry loop) down to 2 unique "Integration Rules" (post-integration verification, spawned-session behavior).
- **verification-before-completion**: collapsed 6-row Rationalization Prevention table into a 2-sentence paragraph: the Gate Function already covers these rules.
- **workflows:review**: removed ~90 lines of generic "Ultra-Thinking" checklists (stakeholder perspectives, scenario exploration, multi-angle reviews) that duplicated specialist agent coverage. Sections renumbered 1-4.
- **update-plugin.sh**: modernized to use `claude` CLI commands.

### Fixed

- 5 dead references to `agent-native-reviewer` (removed in v2.55.0) cleaned up across `workflows/review.md`, `setup.md`, `README.md`, and `orchestrating-swarms/agent-types.md`. The dispatch at review.md:92 would error at runtime.
- Brainstorming skill: dangling "see Question Clustering below" forward reference. No such section existed. Rule folded inline.

## [2.55.0] - 2026-04-10

Cross-repo sync (14 external references) + full plugin audit + command delegation cleanup. Agent count: 20 → 19 (deployment-engineer + devops-engineer merged into infrastructure-engineer).

### Added

- **tools** restriction added to 5 analysis-only agents (`bug-reproduction-validator`, `spec-flow-analyzer`, `repo-research-analyst`, `best-practices-researcher`, `code-simplicity-reviewer`): all are explicitly read-only but previously inherited full write access.
- **model: sonnet** declared on `design-iterator`, `figma-design-sync`, `repo-research-analyst`, `spec-flow-analyzer`: mechanical or low-judgment work where sonnet is sufficient and cheaper than opus.
- **Agent model tier policy**: `model: opus` declared on `architecture-strategist`, `kieran-reviewer`, `database-guardian`, `cloud-architect`, `performance-oracle`, and `security-sentinel` to guarantee high-judgment agents use Opus regardless of the calling session's default model.
- **Postgresql trigger regression fixtures** (5 new cases) covering the actual misfire samples from session harvesting (letter-review, plugin-audit, PHP-extension-upgrade contexts).

### Changed (skills)

- **writing**: Named-tag lookup table with severity suffixes (`+H`, `+S`). `[STACCATO]`, `[FALSE-AGENCY]`, `[BINARY-CONTRAST]`, `[ELEGANT-VAR]`, `[EM-DASH]`, `[META-COMMENTARY]`, `[INFLATED]`, `[VAGUE-DECLARATIVE]`. Per-tag fix action table and structured AUDIT/CORRECTED TEXT/CHANGELOG output format. Cross-referenced the "Kill on Sight" and "Long-form audit workflow" vocabulary sections (short-form vs long-form use). Sourced from `ai-writing-audit` and `stop-slop`.
- **orchestrating-swarms**: Preset Team Compositions table extracted to `references/team-compositions.md` (Review, Debug, Feature, Fullstack, Migration, Security, Research). Cardinal `subagent_type` rule added calling out read-only agents silently failing on writes. Sourced from agents repo.
- **frontend-design**: Mandatory Interactive States section (loading/empty/error/tactile press), Performance Guardrails (grain filter on scrolling containers, `transform`/`opacity` only, z-index restraint, perpetual animation isolation), and RSC/Client Component boundaries extracted to `references/rsc-client-boundaries.md` (`useMotionValue` vs `useState`, `'use client'` leaf isolation, `staggerChildren` parent-child colocation). Typography and Backgrounds bullets split from ~200-word run-on paragraphs into sub-bulleted rules. Sourced from `taste-skill`.
- **brainstorming**: Phase 3b inline spec self-review checklist (placeholder scan, internal consistency, scope containment, ambiguity sweep, assumption validation, non-goals) before handing off to planning. Sourced from `superpowers`.
- **code-review**: Merge algorithm for multi-agent output moved to `references/deep-review.md` (same-line-same-issue = merge higher severity, same-line-different-issue = co-located, conflicting severity = take higher, conflicting recommendations = `NEEDS DECISION`, convergence = boost confidence). Findings use `CR-001` IDs (previously the output template used `**1.**` which contradicted the CR-numbering instruction: fixed). Review Process step 1 (Context) split from a dense 5-sentence paragraph into sub-bulleted actions (Scope Drift Check, intent read, existing-discussion fetch, automated gates). Sourced from gstack, agents repo.
- **verification-before-completion**: Structured Completion Report Format with `DONE/DONE_WITH_CONCERNS/BLOCKED/NEEDS_CONTEXT` status, mandatory `Things I didn't touch (intentionally)` section for visible scope discipline, and verification evidence block. Rationalization table collapsed from 14 rows to 6 by consolidating near-identical entries. Sourced from gstack, google-agent-skills.
- **simplifying-code**: Orchestrator Mode section with canonical `Resolved scope` fenced block passed verbatim to every chained sub-skill, preventing scope drift and double work. Sourced from `agent-skills/code-polish`.
- **receiving-code-review**: Batched clarification pattern for ambiguous critical-path findings (up to 4 items in one `AskUserQuestion` call with `Valid / False positive / Defer` options); documents fallback behavior when `AskUserQuestion` tool isn't available. Sourced from `agent-skills/coderabbit`.
- **debugging**: STATUS line gained `NEEDS_CONTEXT` option to match the canonical 4-status taxonomy used by `orchestrating-swarms` and `verification-before-completion`. Verify section corrected from "all five fields" to "all seven fields" (Debug Report has 7 fields: SYMPTOM, ROOT CAUSE, FIX, EVIDENCE, REGRESSION, RELATED, STATUS). Anti-patterns table collapsed from 12 rows to 6 by merging duplicate "guessing / shotgun / fixing symptoms" rationalizations.
- **planning**: Execution Posture Signals clarified. **tests-after is the default**, test-first/characterization-first/external-delegate are opt-in annotations. Added the per-section enhancement format and Enhancement Summary block to Plan Deepening (content moved from the `/deepen-plan` command). Removed redundant Anti-Patterns table: content was already enforced by Plan Quality Rules and Phase Sizing Rules.
- **postgresql**: Removed duplicated slow-query and table-bloat SQL from Query Optimization section (the full versions already exist in Detection Queries below). Trigger pattern tightened to require SQL/database context anchors: previously matched bare keywords like `trigger`, `function`, `extension`, causing **90% misfire rate** (9/10 injections) on letter-review and plugin-audit sessions.
- **debugging**: Trigger pattern tightened to require the word "debug" within 30 chars of a failure indicator (error/bug/fail/crash/issue/broken/problem/trace/stack/regression), avoiding matches on "debug mode" or "debug output" in non-bug contexts.
- **reflect**: Memory path placeholder `~/.claude/projects/.../memory/` replaced with concrete `<project-slug>` placeholder explanation.
- **refine-prompt**: Removed duplicate "Never invent" rule (was stated in both Rules and Constraints sections).
- **md-docs**: Writing Style section rewritten. Replaced vague meta-instructions ("terse", "accurate") with measurable criteria (lead-with-answer, verify-every-command, no-passive-voice in directives, headings every ~20 lines).
- **php-laravel**: Converted cross-skill markdown link `[writing-tests](../writing-tests/SKILL.md)` to prose reference matching the plugin's cross-skill convention.

### Changed (agents)

- **Merged `deployment-engineer` + `devops-engineer` → `infrastructure-engineer`**. The split between CI/CD and containerization/observability created routing ambiguity: both agents were called in similar contexts and contained cross-reference preambles pointing at the other. Merged agent covers CI/CD pipelines, deployment strategies (blue-green, canary, rolling, feature flags), Docker and containerization, observability (metrics/logs/traces), and incident management. Scope boundary defers database-migration verification to `deployment-verification-agent`, cloud architecture to `cloud-architect`, and IaC to the `terraform` skill.
- **security-sentinel**: Security Test Coverage Checklist extracted to `references/security-test-coverage.md` as an explicit audit deliverable: auth edge cases (`alg=none`, wrong issuer), IDOR, mass assignment, TOCTOU, file upload magic-byte validation, session cookie flags, business-logic bypass. Each finding requires CVSS 3.1, exploit proof, and copy-paste-ready remediation. Promoted to `model: opus`. Sourced from `agency-agents`.
- **bug-reproduction-validator**: Description clarified as "reproduce-first stage" with explicit handoff to `debugging` skill for fixing.
- **deployment-verification-agent**: Description sharpened to distinguish from `database-guardian`: this agent builds the deploy *runbook*; database-guardian reviews the migration *code*. Run database-guardian first.
- **best-practices-researcher** and **repo-research-analyst**: Descriptions trimmed to remove bloated cross-reference preambles.

### Changed (commands)

- **workflows:review**: Always-on red-team adversarial pass after parallel specialists return, targeting cross-category compound vulnerabilities, happy-path assumptions, silent failures in auth/payment code, and trust boundary violations. Severity taxonomy aligned with `code-review` skill's 4-level scale (Critical / Important / Medium / Minor): previously used a P1/P2/P3 scale with "Nice-to-Have" that didn't match the skill's merge algorithm. Sourced from gstack.
- **workflows:work**: Subagent Execution Discipline section replaced with a one-line delegation to `orchestrating-swarms` skill (which owns the fresh-agent-per-task rule, two-stage review gate, model-selection-by-complexity table, and four-status reporting protocol). Phase 2 Test Continuously explicitly sets tests-after as the default for new features; test-first is opt-in via the `planning` skill's posture signal. Command drops from ~4300 to 3774 tokens.
- **workflows:plan**: Idea Refinement (Phase 0) trimmed by ~65 lines. Delegation to `brainstorming` skill for the interview protocol. Step 2 (Plan Structure & Naming) consolidated from three checklists to the orchestration essentials. Command drops from ~4100 to 3234 tokens.
- **workflows:brainstorm**: Further thinned to defer Phase 2-3 details to `brainstorming` skill; removed duplicated "NEVER CODE" line (the skill's Hard Gate owns this).
- **workflows:compound**: Phase 2 changed from prose instruction ("Invoke the compound-docs skill") to an explicit `Skill({ skill: "compound-docs", args: ... })` tool call, making the delegation actionable rather than advisory.
- **deepen-plan**: Step 4 learnings-discovery replaced with a single `learnings-researcher` agent dispatch (removed ~90 lines of inline filesystem traversal, frontmatter filtering, and example prompts). Step 8 enhancement format replaced with a pointer to `planning` skill's Plan Deepening section. Command drops from ~3900 to 3006 tokens.
- **agent-native-audit**: Collapsed 8 per-principle sub-agent prompts (~230 lines) into a single parameterized template that references the `agent-native-architecture` skill for principle definitions. Command drops from ~2500 to 1637 tokens.
- **adr**: Added explicit Argument handling section covering empty, `list`, short title, longer topic, and `deprecate <NNNN>` cases.

### Removed

- **deployment-engineer** agent and **devops-engineer** agent: consolidated into `infrastructure-engineer`.

## [2.53.2] - 2026-04-08

### Changed

- **orchestrating-swarms**: Task description template with file ownership and interface contracts. Controller-curates-context principle. Spawned-session behavior for subagent skills. Circuit-breaker, bulkhead isolation, and saga compensation for mid-pipeline failures.
- **code-review**: Fix-First heuristic (AUTO-FIX vs ASK classification table). Red-team adversarial pass (silent failures, trust exploits, edge cases). Comment labels for inline review feedback. LLM-specific false-positive rule. Numbered findings for easier referencing.
- **security-sentinel agent**: Threat Modeling Mode with STRIDE analysis, risk matrix, and focus paths. Referenced from planning, code-review, and brainstorming.
- **agent-native-architecture**: MCP tool annotations, structured output with actionable errors, transport selection matrix, pagination contract, multi-server tool naming.
- **planning**: Session continuity protocol. Threat modeling reference for security-sensitive designs.
- **git-worktree**: Branch completion ceremony (4-option flow with discard confirmation). Change Summary with "DIDN'T TOUCH" section.
- **brainstorming**: Seven ideation lenses, "Not Doing" list, assumptions-with-validation format. Threat modeling reference.
- **writing**: Wh- sentence openers, Narrator-from-a-distance, lazy extremes, meta-commentary tells.
- **writing-tests**: Three-source QA inventory (requirements, features, claims).
- **simplifying-code**: Chesterton's Fence in read-first step. Over-simplification failure modes. Function length threshold tightened to >20 lines.
- **frontend-design**: Utility copy discipline for product UI vs marketing copy.
- **debugging**: RELATED and STATUS fields in debug report. CI failure investigation pattern in specialized-patterns.md.
- **verification-before-completion**: Pre-verification dirty-tree check. Don't-trust-implementer rule for delegated work.
- **reflect**: Operational learnings step with 5-minute filter.
- **postgresql**: Migration Safety section with expand-contract pattern, batch UPDATE with FOR UPDATE SKIP LOCKED, dangerous operations guide.
- **nodejs-backend**: Fail-fast env validation, health endpoints (shallow vs deep), migration patterns, third-party response validation, pre-ship endpoint checklist.
- **php-laravel**: Fail-fast config validation, health endpoints, migration discipline, third-party response validation.
- **python-services**: Fail-fast config validation via Pydantic BaseSettings, health endpoints, migration patterns, uv upgrade workflow, third-party response validation.

## [2.53.1] - 2026-04-08

### Added

- **inject-skills hook**: Project-context filtering for skill injection. Detects project type from marker files (composer.json, package.json, pyproject.toml, Cargo.toml, go.mod, *.tf) and suppresses domain skills that don't match the project stack. Monorepo-safe (multiple types detected simultaneously). No filtering when no markers found.
- **distillery**: `analyze-outcomes` command correlates skill injection with session signal per project. Surfaces (skill, project) pairs where negative rate exceeds the skill's global average by >10 percentage points.
- **generate-skill-hooks.sh**: `PROJECT_TYPE_MAP` for auto-generating `SKILL_PROJECT_TYPES` entries during pattern regeneration.

## [2.53.0] - 2026-04-05

### Added

- **code-review**: Three new deep-review specialists: api-contract (breaking changes, versioning, error consistency), data-migration (reversibility, lock duration, backfill strategy), red-team (adversarial second pass finding integration gaps). Change sizing guidance with 4 splitting strategies. Readability as explicit review dimension.
- **writing**: Two-phase audit workflow (detect all tells first, then rewrite) with citation auditing tags ([OAICITE], [LINK-ROT], [ISBN-DOI-FAIL], [REF-BUG]). New `references/audit-workflow.md`.
- **frontend-design**: Expanded AI slop detection to 6 prioritized patterns plus 15 additional tells. Motion patterns extracted to `references/motion-patterns.md` with spring physics values, stagger recipes, and GPU-safe animation rules.
- **orchestrating-swarms**: Cold-start agent isolation, label randomization for judge panels, convergence detection. Two-stage review gate for subagent outputs. Resilience patterns (cascade prevention, recovery strategy, post-failure synthesis).
- **verification-before-completion**: Three new rationalization table entries and red flags list for detecting skipped verification.
- **planning**: Vertical slicing taxonomy, checkpoint system (verify every 2-3 tasks), strengthened no-placeholders rule.
- **writing-tests**: Prove-It Pattern for bug fixes (reproduce bug with failing test before fixing). Test pyramid level definitions.
- **md-docs**: Context hierarchy for CLAUDE.md files (Rules > Tech stack > Commands > Conventions > Boundaries).
- **python-services**: Sync vs async decision guide. API design patterns with FastAPI idioms.
- **php-laravel**: API design patterns with Laravel idioms (API Resources as contracts, Form Requests for boundary validation).
- **nodejs-backend**: API design patterns with TypeScript/Express idioms (Zod schemas, consistent error envelopes). Expanded Express trigger to cover endpoints/routes/APIs.
- **react-frontend**: Tailwind integration section with cross-reference to tailwind-css skill. JSX class sorting with `useSortedClasses` config.
- **agent-native-architecture**: Hooks patterns reference (`references/hooks-patterns.md`) covering agent-context hook limitations, decision control, MCP matchers, async hooks, two-tier config.
- **database-guardian** agent: Migration risk patterns (reversibility, data loss, lock duration, backfill, multi-phase safety).
- **security-sentinel** agent: Adversarial pass section (happy-path assumptions, silent failures, trust boundary violations, cross-category compound issues).
- **spec-flow-analyzer** agent: 12-dimension scenario coverage sweep (happy path through state transitions).
- **performance-oracle** agent: 8 grep-able detection patterns with thresholds (N+1 queries, missing indexes, O(n^2), bundle size, rendering waterfalls, lazy loading, pagination, blocking sync).
- **deployment-verification-agent**: SEV1-SEV4 severity matrix with response times and 4-step rollback runbook template.
- **architecture-strategist** agent: 6 structured review dimensions with dimension assessment in output format.
- **workflows:work** command: Subagent execution discipline (fresh agent per task, two-stage review, model selection by complexity, status protocol).
- **workflows:compound** command: Post-mortem structure (5 Whys, impact quantification, timeline, action items with owners, blameless framing).
- **workflows:review** command: Scope resolution fallback chain, two-stage review gate, scope drift check.
- **verify** command: 4 new verification phases (performance, accessibility, infrastructure, documentation) with applicability detection.
- **ideate** command: 7 ideation lenses for divergent thinking (Inversion, Constraint removal, Audience shift, Time shift, Scale shift, Simplification, Combination).
- 20 new trigger regression test cases covering expanded content areas.
- 6 regex pattern expansions (md-docs, nodejs-backend, planning, writing, agent-native-architecture, frontend-design).

### Changed

- **code-review**: Removed Fix-First Heuristic and auto-fix instructions. Skill is diagnostic only, identifies and reports issues without fixing.
- **frontend-design**: Condensed motion bullet in SKILL.md, moved detailed rules to references/motion-patterns.md. Replaced inline "Additional tells" with reference link.
- **orchestrating-swarms**: Removed duplicate "fresh agent" and "provide full context" directives that appeared in both Dispatch Discipline and later sections.
- **verification-before-completion**: Removed duplicate "zero issues found" row from rationalization table (already covered in Rules section).
- **agent-native-architecture**: Rephrased "Primitives not Workflows" to positive form.
- **nodejs-backend**: Added positive alternative to sync method ban (use fs.promises/streams).
- **php-laravel**: Clarified "don't explain" rule to specifically target generated code comments.
- **python-services**: Discipline section references Verify section instead of restating commands.
- **planning**: Removed redundant anti-pattern row (covered by Phase Sizing Rules).
- **tailwind-css**: Removed out-of-scope React 19 forwardRef note (belongs in react-frontend).
- **database-guardian** agent: Fixed duplicate section numbering in Phase 1.

## [2.52.1] - 2026-04-04

### Changed

- **planning**: Vertical slicing principle in anti-patterns table and verify checklist. Task duration heuristic (>2h = split) in phase sizing rules.
- **frontend-design**: Four new banned AI patterns. Colored icon circles, left-border accent cards, cookie-cutter section rhythm, bubbly rounded containers. Fixed stock imagery alternative.
- **writing-tests**: DAMP over DRY principle and test pyramid ratios (~80/15/5) as separate subsections. DAMP caveat added to "When Stuck" table.
- **debugging**: Reduce step (1c) with stopping criterion. Strip to minimal failing case before investigating.
- **nodejs-backend**: Contract-first principle with named artifact (route schemas). Reconciled with existing OpenAPI generation guidance.
- **verification-before-completion**: Removed duplicate empty Integration heading.

## [2.52.0] - 2026-04-02

### Added

- **debugging**: Three new reference docs. `defense-in-depth.md` (4-layer validation pattern), `competing-hypotheses.md` (full ACH methodology with 6 failure categories and evidence scoring), `root-cause-tracing.md` (backward call-chain tracing with test pollution detection).
- **code-review**: `reliability-patterns.md` reference. Error handling, timeouts, retries, circuit breakers, resource cleanup, queue resilience. New reliability agent in deep-review specialist roster.
- **code-review**: `false-positive-suppression.md` reference. 8 suppression categories with override rules.
- **frontend-design**: `redesign-audit.md` reference. 60+ checks across typography, color, layout, interactivity, content, and component patterns for existing UI improvement.
- **writing**: Quality Gate section with 5-dimension scoring rubric (Directness, Rhythm, Trust, Authenticity, Density) and 8-item quick audit checklist.
- **writing/phrases.md**: Three structural anti-pattern categories (Dramatic Fragmentation, Formulaic Constructions, Narrator-from-a-Distance).
- **writing-tests**: Four new rationalization table entries (hard-to-test code, understanding-first delay, prototype excuse, deadline pressure).
- **postgresql**: Expanded anti-patterns table (7 patterns) with 3 detection queries (slow queries, table bloat, unused indexes).
- **simplifying-code**: Two AI slop patterns (redundant error wrapping, verbose stdlib reimplementations).
- **verification-before-completion**: `system-wide-test-check.md` reference. Blast-radius verification for task completion.
- **resolve-pr** command: merged `resolve-pr-parallel` + `resolve-pr-feedback` into single smart command with cluster analysis (3+ comments) and parallel agent dispatch.
- **deep-review**: `cloud-infra` specialist agent dispatched conditionally when diff touches infrastructure files.
- **receiving-code-review**: Headless mode extracted to `references/headless-mode.md`.
- **commands/references**: Shared `adr-templates.md` (extracted from adr command) and `agent-browser-cli.md` (shared between test-browser and feature-video).

### Changed

- **agent-native-audit**: Absorbed `agent-native-reviewer` agent as `quick` mode. One component instead of two.
- **pr-comment-resolver**: Model set to haiku (mechanical work).
- **git-history-analyzer**: Model set to haiku (git read operations).
- **accessibility-tester**: Model set to haiku (WCAG pattern-matching). Added cross-reference from frontend-design.
- **devops-engineer**: Added `autoApprove: read` for consistency with other analysis agents.
- **meta-prompting**: Description trimmed to under 80 tokens while preserving all 15 slash command triggers.
- **code-review**: Description trimmed. FP suppression consolidated into reference file. "Also suppress" list moved from main body to reference.
- **verification-before-completion**: Description trimmed with "Use when" trigger.
- **planning**: Clarified `.plan/` overwrite scope (between features vs within multi-phase). Strengthened no-placeholder rule.
- **brainstorming**: Phases 4-5 trimmed to delegate orchestration to `workflows:brainstorm` command.
- **orchestrating-swarms**: Best Practices trimmed from 7 to 4 items (removed generic agent hygiene).
- **writing**: Self-Check trimmed from 11 to 5 items (merged overlap with Quality Gate).
- **workflows:work**: System-Wide Test Check extracted to verification-before-completion reference.
- **workflows:compound**: Description differentiated from compound-docs skill.
- **adr**: Templates extracted to `commands/references/adr-templates.md` (-109 lines).
- **test-browser**: CLI reference extracted to shared file (-31 lines).
- **figma-design-sync**: Phase 2 trimmed to reference Phase 1 results (-30 lines).
- **performance-oracle**: Removed redundant "Code Review Approach" section.
- **lfg**: Added empty-arguments guard.
- **changelog**: Added explicit output destination instruction.
- **compound-docs**: "BLOCK until valid" replaced with actionable "fix and re-run" fallback.

### Removed

- **agent-native-reviewer** agent: absorbed into agent-native-audit command.
- **resolve-pr-parallel** command: merged into resolve-pr.
- **resolve-pr-feedback** command: merged into resolve-pr.

## [2.51.0] - 2026-03-31

### Added

- **distiller**: `validate-plugin` command. Deterministic validation of all plugin components (frontmatter gates, anti-pattern detection, reference integrity, README/hook count accuracy). Replaces manual AI checks in `/audit-plugin` Phase 1.
- **distiller**: `test-triggers` command. Regex trigger regression suite with JSONL fixture files per skill (29 skills, 179 test cases). Release gate in `release.sh`.
- **distiller**: `test-semantic` command. Claude-cli injection tests (Sonnet) that verify skills trigger organically from natural language prompts via `TEST_INJECTION_LOG` env var.
- **distiller**: Skill change manifest (`distillery/.skill-versions.json`). Tracks SHA256 hashes of SKILL.md content and trigger patterns per skill. Enables staleness filtering in analysis commands.
- **planning**: Execution posture signals (test-first, characterization-first, external-delegate) for phase-level implementation sequencing.
- **planning**: Plan deepening section for targeted strengthening of existing plans.
- **frontend-design**: Design variance parameters (DESIGN_VARIANCE, MOTION_INTENSITY, VISUAL_DENSITY) to prevent aesthetic convergence.
- **frontend-design**: `references/banned-ai-patterns.md`: banned AI design patterns (layout, color, typography, decoration, interaction, content).
- **hooks**: `TEST_INJECTION_LOG` env var in `inject-skills.sh` for test observability (zero overhead in normal operation).

### Changed

- **audit-plugin**: Phase 1 now runs `validate-plugin` + `test-triggers` deterministically before AI analysis. Phase 2 adds `analyze-misfires` and `diagnose-negatives` as trigger coverage checks. Phase 7 runs full test suite (pytest + triggers + semantic).
- **sync-from-repos**: Phase 1 launches `harvest-sessions` in background. Phase 6 runs `discover-signals` for negative pattern discovery. Body budget threshold raised to 4K tokens for skills.
- **release.sh**: Pre-commit gates added. `test-triggers` (blocking), `test-semantic` (warning), `generate-manifest.py` (auto-updates manifest).
- **harvest-sessions/analyze-misfires/diagnose-negatives**: Stale data filtering by default (exclude examples from before skill/pattern was last changed). `--include-stale` flag to override.

### Removed

- **distiller**: `ab_eval()`, `test_skill()`, `DEFAULT_TEST_MODELS`. Stale OpenRouter-dependent A/B testing code, CLI commands, and tests.

## [2.50.0] - 2026-03-29

### Added

- **code-review**: Deep multi-agent review mode. Auto-detects complex diffs (3+ signals) and dispatches parallel specialist agents (correctness, security, testing, maintainability, performance). New `references/deep-review.md` with agent prompt templates, merge algorithm, and model selection.
- **code-review**: Confidence rubric (0.0-1.0 scoring) with false-positive suppression categories. Intent verification in review process.
- **receiving-code-review**: Headless mode for programmatic triage (AUTO-FIX / AUTO-DECLINE / ESCALATE classification). Prior-feedback check on re-reviews.
- **document-review**: 5 conditional review lenses (Product, Design, Security, Scope guardian, Adversarial) activated by document signals.
- **orchestrating-swarms**: Handoff protocol for structured agent-to-agent transfers. Coordination models comparison (stateless vs stateful). Reference map table.
- **frontend-design**: 6 banned AI design patterns (purple gradient, centered-cards layout, uniform corners, accent lines, emoji headers, generic placeholder copy).
- **git-worktree**: Environment detection (existing worktree, sandbox, bare repo).
- **planning**: Test discovery phase for existing projects. Verify section with 6 measurable criteria.
- **verification-before-completion**: 3 new rationalization entries (just this once, CI will catch it, zero issues on first pass).
- **Verify sections** added to 9 skills: receiving-code-review, simplifying-code, tailwind-css, md-docs, meta-prompting, refine-prompt, debugging, react-frontend, writing-tests (renamed from Test Quality Checklist). Also nodejs-backend and python-services.
- **brainstorming**: Success criteria section.
- **writing**: Short-form/long-form mode labels for self-check. Two new self-check items (contrast structures, vague declaratives).

### Changed

- **agent-native-architecture**: Converted non-standard XML tags (`<intake>`, `<routing>`, `<architecture_checklist>`) to standard markdown. Added H1 heading. Removed duplicate References section. Linked orphan `quick-start.md`.
- **orchestrating-swarms**: Removed duplicate Best Practices rules 1 and 8 (covered by Verify and Dispatch Discipline).
- **php-laravel**: Removed duplicate Anti-Patterns section (4/5 entries already covered; moved unique entry to Discipline).
- **postgresql**: Removed 10 duplicate Anti-Patterns entries (kept 1 genuinely new).
- **linux-bash-scripting**: Compressed Linux-Specific section to non-obvious items only (GNU coreutils differences, timeout).
- **compound-docs**: Replaced verbose Integration Points block with slim Integration section.
- **reflect**: Replaced vague "auto memory system" with concrete file path. Folded Proactive Trigger into Process step.
- **document-review**: Renumbered steps 1-8 sequentially (was 1, 2, 2b, 3, 4, 5, 5b, 6). Broadened description to cover specs, ADRs, and any doc.
- **workflows:plan**: Extracted issue formatting and creation logic to `references/issue-formatting.md` (was over 4K token budget). Removed hardcoded year. Fixed non-standard namespaced agent call.
- **resolve-todo-parallel**: Removed dead dependency diagram code.
- **lfg**: Normalized namespaced command references to short names. Added auto-detect note for deepen-plan.
- **agent-native-audit**: Added argument anchor at top of body.
- **deployment-verification-agent**: Replaced emoji section headers with text. Fixed stale "Data Migration Expert" reference to `database-guardian`. Made examples stack-neutral.
- **devops-engineer**: Removed incorrect `autoApprove: read` (agent writes Dockerfiles).
- **figma-design-sync**: Removed `autoApprove: read` (Phase 2 writes code).
- **kieran-reviewer**: Sharpened description with persona-driven focus. Added code-review cross-reference.
- **pr-comment-resolver**: Removed emoji from output template.
- **bug-reproduction-validator**: Replaced "add temporary logging" with "inspect existing logs" (permission-safe).
- **security-sentinel**, **learnings-researcher**: Added OWASP/schema fallback notes for cross-reference paths.
- **Cross-references**: Added bidirectional Integration entries across simplifying-code, verification-before-completion, debugging, code-review, and 4 description-level pointers.
- **Description triggers**: Added missing synonyms to verification-before-completion, nodejs-backend, code-review, meta-prompting, simplifying-code, debugging, compound-docs, devops-engineer.

### Removed

- All Rails/Ruby-specific examples replaced with TypeScript/PHP/generic equivalents across 18 files (agents, commands, skills). Plugin no longer assumes a Rails stack.

## [2.49.4] - 2026-03-27

### Fixed

- **agent-native-audit**: removed Step 1 skill invocation that deadlocked on interactive `<intake>` menu; command now references `agent-native-architecture` skill as canonical source
- **feature-video**: replaced hardcoded personal rclone remote (`r2:kieran-claude/`) with configurable `$R2_REMOTE`, `$R2_BUCKET`, `$PUBLIC_BASE_URL` env vars; upload step aborts gracefully if rclone not configured
- **resolve-todo-parallel**: rewrote garbled Step 2 run-on sentence into structured imperative bullets
- **deepen-plan**: consolidated duplicate skill/agent discovery (was in Steps 2 and 5) into single upfront step; added soft cap of 10 agents per category; removed unbounded "40+ parallel agents is fine" directives; net -118 lines

## [2.49.3] - 2026-03-27

### Changed

- **Deep audit: 35 findings fixed, 2 agent consolidations, net -381 lines**
- Merged `data-integrity-guardian` + `data-migration-expert` into `database-guardian` (two-phase: schema review, then migration validation)
- Absorbed `design-implementation-reviewer` into `figma-design-sync` as Phase 1 (review-only with stop condition)
- Renamed `resolve_todo_parallel` to `resolve-todo-parallel` (naming convention compliance)
- Fixed wrong agent namespace in workflows:plan (`workflow:` -> `review:spec-flow-analyzer`)
- Fixed wrong maintainer name in report-bug command
- Removed stale `resolve-pr-parallel` hook pattern (deleted in v2.49.1)
- Removed dead `schema.yaml` link in compound-docs, dead `/research` ref in compound, dead rclone skill ref in feature-video
- Removed inert `paths:` frontmatter from 8 skills, `allowed-tools`/`preconditions` from compound-docs
- Removed stale "Task tool" references from performance-oracle and spec-flow-analyzer agents
- Resolved brainstorming directive contradiction (one-at-a-time vs clustering)
- Replaced vague "elegant" directive in nodejs-backend, php-laravel, python-services with measurable criteria
- Trimmed deepen-plan (~64 lines), workflows:work (~123 lines), changelog directives (21 -> 10 rules)
- Removed XML wrapper tags from workflows:review and workflows:work
- Fixed phase numbering gap in workflows:review (Phase 3,4 -> Phase 1,2)
- Removed emoji directive from workflows:plan, hardcoded year from brainstorm/deepen-plan
- Added verify sections to orchestrating-swarms, terraform, pinescript, git-worktree
- Added constraints to refine-prompt, success criteria to document-review
- Moved oversized content to references/: frontend-design, debugging, brainstorming
- Clarified descriptions: repo-research-analyst, deployment-verification-agent
- Fixed bare backtick skill refs in php-laravel, react-frontend
- Removed duplicate `frontend-design` reference in design-iterator

## [2.49.2] - 2026-03-27

### Changed

- **Token budget optimization**: debugging skill 3089t -> 2832t (-257t, environment diagnostics + intermittent issues + postmortem moved to `references/specialized-patterns.md`); planning skill 2557t -> 2195t (-362t, context management + error protocol + iterative refinement + 5-question check moved to `references/operational-patterns.md`)
- **Command argument fixes**: `$ARGUMENTS` interpolation added to report-bug, workflows:compound, workflows:document-release (3 more commands that had argument-hint but never used the value)

## [2.49.1] - 2026-03-27

### Changed

- **Migrated `resolve-pr-parallel` from skill to command**: was already `disable-model-invocation: true` with `argument-hint`, now properly lives in `commands/` with `$ARGUMENTS` interpolation and `receiving-code-review` skill delegation
- Scripts moved to `commands/scripts/`; cross-references updated in code-review, pr-comment-resolver, file-todos

## [2.49.0] - 2026-03-27

### Added

- **Security detection patterns** reference (`code-review/references/security-patterns.md`) covering 11 vulnerability classes with grep-able signatures: deployment entrypoints, config/secrets, auth/authz, CSRF, XSS, cache, file handling, SQL/NoSQL injection, SSRF, open redirects, CORS
- **Review dispatch templates** for orchestrating-swarms: Stage 1 (spec compliance) and Stage 2 (code quality) prompt templates for subagent review handoffs
- **Core principles reference** for agent-native-architecture: moved 95-line prose to `references/core-principles.md`, replaced with summary table (saves ~320 tokens per invocation)
- 3 missing commands added to README tables: `/adr`, `/compound-refresh`, `/ideate`

### Changed

- **Cross-repo sync improvements** across 30 skills, 12 agents, 8 commands:
  - Skill descriptions: removed workflow leaks from 5 skills (CSO pattern from superpowers). Descriptions now contain only trigger conditions
  - Research verification triggers added to react-frontend, tailwind-css, nodejs-backend, pinescript (search current docs before implementing version-sensitive patterns)
  - Writing skill: 5 new anti-slop sections (lazy extremes, negative listing, performative emphasis, telling-instead-of-showing, rhythm rules)
  - Code review: findings now require `quoted code` for Critical/Important severity
  - Planning: anti-gold-plating rule, ADR cross-reference for architectural decisions
  - Brainstorming: deep interview layer now selective (not blanket "always runs"), design doc template collapsed from 30 lines to 3
  - Orchestrating swarms: status signals now instructed (not just expected) in teammate prompts
  - Review deduplication made specific: same file:line + same issue class = merge, keep higher severity
  - Compound docs: trigger synonyms added (post-mortem, lessons learned, knowledge base)
  - File todos: trigger synonyms added (task tracking, backlog)
- **Agent category corrections**: cloud-architect moved to review/, deployment-verification-agent to workflow/, spec-flow-analyzer to review/
- **Agent quality**: 5 agents fixed from "you will:" to imperative style; pr-comment-resolver Example 2 fixed (was multi-comment, contradicted single-comment description); design-iterator and figma-design-sync now reference verification-before-completion; deployment-engineer and devops-engineer descriptions now exclude each other's domains; best-practices-researcher Example 4 fixed (was debugging question); repo-research-analyst raw `rg` reference replaced with Grep tool; agent-native-reviewer duplicated TypeScript block replaced with skill reference
- **Command fixes**: `$ARGUMENTS` interpolation added to adr, changelog, triage, resolve_todo_parallel (all had argument-hint but never used the value); workflows:compound Phase 2 now delegates to compound-docs skill instead of reimplementing; triage inline naming conventions removed (delegates to file-todos skill); workflows:plan now references planning skill; agent-native-audit persists report to docs/audits/; reproduce-bug and bug-reproduction-validator descriptions differentiated
- **Skill refinements**: debugging anti-patterns table rendering bug fixed (blank line splitting table); document-review naked negations replaced with paired constraints; pinescript anti-patterns restricted to coding patterns (trading advice removed); postgresql stale PG11/PG12 version markers removed
- README command count corrected: 18 -> 21
- Global CLAUDE.md: output completeness rule added (banned placeholder comments in code)

## [2.48.0] - 2026-03-22

### Added

- **Deep interview protocol** in brainstorming, planning, and deepen-plan: probes assumptions, second-order effects, research-backed challenges with citations, contradiction tracking, completeness assessment
- **User context calibration** in brainstorming: reads vocabulary/framing signals to adapt question style
- **Decision authority principle** in planning: Claude decides technical implementation, user decides experience-affecting tradeoffs
- **Experiential progress framing** in workflows:work. Milestones reported as user-visible changes, not technical diffs
- **Post-research interview** in deepen-plan (Step 6.5): surfaces agent contradictions with cited evidence before enhancing the plan
- **Skills.sh marketplace scan** in sync-from-repos (Phase 2b): cross-references existing skills against marketplace for improvements
- **Post-sync audit recommendation** in sync-from-repos (Phase 6): suggests running audit after applying external changes
- **Three audit checks** from distiller: temporal accuracy (stale version pins), description keyword gaps, trigger pattern accuracy
- **Language review profiles** for code-review: TypeScript, Python, PHP, Shell, Config, Data Formats, Security, LLM Trust Boundaries in references/language-profiles.md
- **Four-level severity** in code-review: added Medium between Important and Minor for maintainability issues
- **Orchestration best practices** #9-13: two-stage per-task review, implementer status signals (DONE/BLOCKED/NEEDS_CONTEXT), worktree-based parallel dispatch, post-integration verification, context provision
- **File structure table** in planning template: map all files before defining tasks
- **pytest patterns** in python-services: flags, fixtures, conftest, autospec, markers, Protocol typing, context managers, project layout
- **Routing + migrations** sections in php-laravel: scoped model binding, anonymous migrations, JSON response envelope
- **Security hardening** in php-laravel ecosystem reference: session hardening, security headers middleware, encrypted casts, signed URLs, composer audit
- **ESLint integration** in tailwind-css: eslint-plugin-better-tailwindcss rules
- **CSS Modules + animate patterns** in tailwind-css: @reference "#tailwind", z-index tokens, tw-animate-css
- **Circuit breaker** in nodejs-backend: opossum for outbound service calls, Clean Architecture dependency rule
- **Double-bezel depth technique** in frontend-design: nested container pattern, blur scroll entry, staggered --index reveals, IntersectionObserver mandate
- **Button-in-button CTA pattern** + hero construction + content register + eyebrow tags in frontend-design
- **Five anti-slop checks** in writing: cut quotables, Wh-word openers, meta-joiners, same-length sentence detection, one-liner variation
- **Common mistakes table** + approved response templates in receiving-code-review
- **Output contract** in simplifying-code: scope, key changes, verification, residual risks

### Improved

- **brainstorming**: explore project context before questions, isolation/clarity design principles in Phase 3, collapsed redundant YAGNI/Incremental Validation/Integration sections
- **debugging**: under-pressure inoculation in Iron Law, trimmed Common Patterns to 3 non-obvious entries, removed duplicate anti-pattern row
- **verification-before-completion**: "I'm tired" and spirit-over-letter rationalization rows
- **receiving-code-review**: deleted redundant Forbidden Responses (covered by Common Mistakes table)
- **planning**: zero-context engineer framing for tasks, merged Relationship + Integration sections
- **postgresql**: pg_stat_statements slow-query detection, table bloat check
- **php-laravel**: DatabaseTransactions/DatabaseMigrations distinction, Http::fake(), Gate::forUser(), coverage target, dropped stale "since Laravel 9" pin, fixed Kernel.php framing for Laravel 11+

### Fixed

- Em dashes replaced with double hyphens across all 82 plugin markdown files (skills, references, agents, commands)
- Stale `/doc-fix` reference replaced with `/workflows:compound`
- PHP 8.2+ version pin in md-docs init template updated to 8.4+
- Duplicate `workflows:work` entry in verification-before-completion Integration merged
- bug-reproduction-validator description updated to match body (includes RCA, not "reproduction only")
- Description overlap disambiguated for frontend-design/react-frontend and document-review/brainstorming pairs

## [2.47.2] - 2026-03-21

### Improved

- **code-review**: scope drift check integrated into review process step 1, search-before-recommending anti-pattern
- **debugging**: sanitize-before-search rule, scope lock on hypothesis, structured debug report format, recurring fix site detection
- **writing**: changelog voice section (sell test, contributor subsection, verb tense)
- **verification-before-completion**: review staleness check, merged Red Flags into Rationalization Prevention
- **planning**: scope challenge trigger (8+ files or 2+ new classes)
- **nodejs-backend**: new `references/api-design.md` (cursor pagination, filtering, sorting, deprecation)
- **react-frontend**: flaky test quarantine workflow in e2e-testing reference
- **simplifying-code**: placeholder stub bans in AI Slop Removal
- **frontend-design**: extracted Creative Arsenal and Redesigning to references
- **agent-native-architecture**: extracted quick-start template to references, flattened reference index
- **linux-bash-scripting**: added output format definition

### Fixed

- Stale `agent-browser` skill references in feature-video and test-browser commands
- `refine-prompt` now asks before writing to `.ai/PROMPT.md`
- README MCP tool names corrected (`search_docs`/`fetch_doc`)
- Invalid JSON in meta-prompting `/json` schema
- Removed incorrect `disable-model-invocation: true` from orchestrating-swarms
- `workflows:review` step numbering fixed (1-6), file-todos duplication cut (~137 lines)
- `workflows:plan` templates extracted to `references/plan-templates.md` (~277 lines)
- `triage` file-todos duplication cut (~100 lines)
- `deepen-plan` agent-filtering clarified, MCP references updated context7 → docfork
- `resolve_todo_parallel` agent scope fixed (general-purpose instead of pr-comment-resolver)
- Cross-references added between 6 component pairs
- `code-simplicity-reviewer` and `agent-native-reviewer` agents trimmed of duplicated skill content
- Removed inert frontmatter (`color:`, `license:`) from 4 files
- Stale `spec-reviewer` → `spec-flow-analyzer` in brainstorming skill and brainstorm command
- Removed orphaned `tailwind-css/manifest.json` and `compound-docs/schema.yaml`
- `best-practices-researcher` MCP reference updated context7 → docfork

## [2.47.1] - 2026-03-18

### Fixed

- README component counts (23 agents, 18 commands, 30 skills), Review heading (10 not 11), added missing `/workflows:document-release` to commands table
- Stale "LFG/SLFG" references in `workflows:plan`. Replaced with "LFG"
- Added Before/After Screenshots table to `workflows:work` PR template
- Updated `skill-patterns.sh` total count comment

## [2.47.0] - 2026-03-18

### Changed

- **Merged `/lfg` + `/slfg`** into single `/lfg` command with `--swarm` flag for parallel execution
- **Absorbed `finishing-branch` skill** into `workflows:work` Phase 4. PR template, safety rules, and ship options now inline. Saves 1542 tokens per session.
- **Moved `setup` from skill to command**: invoked explicitly via `/setup`, no longer in trigger-matching pool. Saves 1257 tokens per session.
- **`reproduce-bug` command**: added Playwright MCP availability guard

### Removed

- **`/slfg` command**: merged into `/lfg --swarm`
- **`/generate_command` command**: generic scaffold with project-specific refs, Claude handles this natively
- **`/heal-skill` command**: reactive skill fixing absorbed into `/audit-plugin`
- **`finishing-branch` skill**: absorbed into `workflows:work`
- **`setup` skill**: moved to `/setup` command (still available, just not a skill)

## [2.46.0] - 2026-03-18

### Changed

- **Merged `kieran-python-reviewer` + `kieran-typescript-reviewer`** into single `kieran-reviewer` agent: ~1400 tokens saved, 50% shared content deduplicated
- **Disambiguated trigger descriptions**: pr-comment-resolver vs resolve-pr-parallel, code-simplicity-reviewer vs simplifying-code, architecture-strategist vs code-review, bug-reproduction-validator vs debugging now have clearly distinct descriptions
- **design-iterator agent**: removed false "skill auto-loaded" claims, collapsed duplicate screenshot sections
- **agent-native-reviewer agent**: replaced inline anti-pattern examples with skill reference, ~40% token reduction
- **learnings-researcher agent**: moved schema to external reference, removed duplicate efficiency guidelines
- **pr-comment-resolver agent**: aligned description and body to "pre-triaged mechanical" scope
- **agent-native-architecture skill**: removed "Why Now" filler block, fixed second-person heading
- **frontend-design skill**: added Verify section, removed preamble restating frontmatter
- **Trimmed filler** across compound-docs, file-todos, git-worktree, orchestrating-swarms (removed preambles restating frontmatter, redundant prose, stale timestamps)
- **php-laravel skill**: added missing verify command to Discipline section

## [2.45.9] - 2026-03-18

### Changed

- **reproduce-bug command**: made generic (removed project-specific rails/appsignal agent refs, uses debugging skill methodology)
- **workflows:brainstorm command**: trimmed to thin orchestration wrapper, delegates process knowledge to brainstorming skill
- **changelog command**: replaced stale EVERY_WRITE_STYLE.md reference with writing skill, documented intentional emoji override
- **agent-native-audit command**: added cross-reference to agent-native-reviewer agent
- **brainstorming skill**: trimmed verbose preamble
- **agent-native-architecture skill**: removed second person ("you should")
- **setup skill**: removed dead `plan_review_agents` config field
- **skill-distiller**: added triage-before-fetch step and manual npx fallback for fetch failures

## [2.45.8] - 2026-03-18

### Changed

- **code-review skill**: Fix-First Heuristic: classify findings as AUTO-FIX (mechanical) or ASK (judgment), batch-apply safe fixes. Added suppression list (things NOT to flag), LLM trust boundary checks, enum/value completeness tracing, evidence confidence levels, doc staleness detection
- **debugging skill**: formalized multi-component boundary instrumentation (enter/exit/verify at each layer), defined "attempt" for three-fix threshold, deepened root cause evidence requirement (two levels deep)
- **planning skill**: task granularity to 2-5 minutes with exact commands/code, subagent-based plan review loop (max 3 iterations), completeness rule (don't defer tests/edge cases)
- **brainstorming skill**: scope decomposition gate for multi-subsystem requests, spec review loop with subagent before user approval
- **writing-tests skill**: complete mock data structure rule, test pollution bisection technique, user journey-driven test case derivation
- **verification-before-completion skill**: ordered verification chain (build->types->lint->test->security, stop on first failure), periodic checkpoints during long sessions
- **simplifying-code skill**: explicit async/sync conversion prohibition, domain-step preservation rule, impact prioritization (control flow->naming->duplication->types)
- **receiving-code-review skill**: prescriptive YAGNI grep-before-implementing workflow
- **finishing-branch skill**: post-merge test failure recovery (revert merge, keep branch, diagnose)
- **writing skill**: person rules clarified (you/we/I usage, avoid third-person passive)

### Fixed

- **brainstorming/planning conflict**: explicit handoff: brainstorm outputs approved spec to `docs/brainstorms/`, planning takes it as input
- **code-review**: prior comments instruction bolded and repositioned for visibility
- **planning skill**: clarified `.plan/` (ephemeral working state) vs `docs/plans/` (committed formal plans) distinction
- **debugging skill**: added `bug-reproduction-validator` agent and `reproduce-bug` command to integration section

### Removed

- **`/resolve_parallel` command**: merged into `/resolve_todo_parallel` (was a near-duplicate)
- Stale references: `/technical_review` -> `/workflows:review` in deepen-plan and workflows:plan commands
- Stale references: `cora-test-reviewer` agent removed from workflows:compound (agent doesn't exist)
- Stale reference: `/compound command` -> `/workflows:compound` in compound-docs skill

## [2.45.7] - 2026-03-18

### Added

- **`/workflows:document-release` command**: post-ship documentation sync. After code ships and a PR exists, cross-references every doc file against the diff and brings README, ARCHITECTURE, CONTRIBUTING, CLAUDE.md/AGENTS.md up to date. Polishes CHANGELOG voice, cleans up completed TODOs, and asks about version bumps. Auto-applies factual updates; stops to ask only for narrative or risky changes. Commits modified docs as a single `docs:` commit and updates the PR body with a per-file change summary.

## [2.45.6] - 2026-03-18

### Changed

- **writing skill**: added False Agency section (inanimate actors → name the person), narrator-from-a-distance principle, throat-clearing openers and emphasis crutches to banned phrases, scoring rubric (Directness/Rhythm/Trust/Authenticity/Density, target 35/50) to self-check
- **writing skill**: added `references/phrases.md` (extended jargon table, adverb list, meta-commentary, sentence starters to avoid) and `references/examples.md` (7 before/after transformations)
- **frontend-design skill**: added dependency check policy (verify package.json before any import), explicit no-emoji rule, form layout rule (label above, error below), GSAP/Framer Motion separation guidance, Creative Arsenal section (navigation, layout, card, typography, micro-interaction patterns)

## [2.45.5] - 2026-03-17

### Changed

- **code-review skill**: fetch MR/PR discussions before writing findings to avoid re-raising resolved issues
- **code-review skill**: use diff content directly for added files instead of reading from working tree on remote branches

## [2.45.4] - 2026-03-14

### Changed

- **meta-prompting skill**: added output format awareness to intro line (pattern results now marked inline)
- **writing skill**: converted Self-Check from prose to 4-step procedural checklist with done definition
- **pinescript skill**: added Workflow section with 4-step development cycle and overfit detection
- **linux-bash-scripting skill**: added Verify section (shellcheck + shfmt + edge case testing)
- **nodejs-backend skill**: added verify line to Discipline section (tsc + npm test)
- **postgresql skill**: added Verify section (EXPLAIN ANALYZE + unindexed FK check)
- **python-services skill**: added verify line to Discipline section (pytest + ruff)

### Added

- **CLAUDE.md**: added SkillsBench Quality Dimensions checklist (output format, success criteria, constraints, procedural content, optimal length)
- **md-docs init-agents.md**: added SkillsBench quality rules for generated AGENTS.md files
- **distiller.py**: added `token-budget` command with SkillsBench effectiveness rating (OPTIMAL/VERBOSE/OVER_BUDGET)

## [2.45.3] - 2026-03-14

### Changed

- **code-review skill**: added untracked files to scope resolution fallback chain (new files were invisible to review)
- **receiving-code-review skill**: added `gh api` reply command for inline PR thread replies
- **brainstorming skill**: added trivially-scoped escape hatch and multi-subsystem decomposition signal
- **planning skill**: added execution handoff line pointing to `workflows:work`
- **simplifying-code skill**: added dense transform chain pattern to Smell-to-Fix table
- **frontend-design skill**: added Motion library performance guardrails (useMotionValue, leaf client components), strengthened Tailwind version check in redesign section
- **tailwind-css skill**: expanded border radius v3-to-v4 rename table (5 explicit mappings replacing 1 vague row)
- **refine-prompt skill**: added missing-context sub-checklist to Context assessment row
- **verification-before-completion skill**: added verification phase order (build, typecheck, lint, test, diff)
- **react-frontend skill**: added RSC safety rules to App Router decision section

## [2.45.2] - 2026-03-10

### Fixed

- **php-laravel skill**: tightened trigger pattern to stop false positives on bare "PHP" mentions (php-src, prose about PHP). Removed standalone `\bphp\b` match; now requires Laravel/framework context (eloquent, blade, artisan, phpunit, phpstan, "php controller", etc.). Updated skill description to exclude PHP internals.

## [2.45.1] - 2026-03-08

### Changed

- **frontend-design skill**: enriched with anti-slop rules from taste-skill research: forbidden AI patterns (no pure black, no Inter, no 3-card rows, no AI purple), content realism rules (organic data, no generic names/brands/cliches), performance guardrails (transform/opacity only, z-index discipline), interactivity requirements (skeleton loaders, empty states, tactile feedback), and a prioritized 7-step redesign audit checklist for upgrading existing interfaces

## [2.45.0] - 2026-03-07

### Added

- **`/verify` command**: pre-PR verification pipeline with 4 modes (quick, full, pre-commit, pre-pr). Runs build, types, lint, tests, security scan, and diff review. Produces structured READY/NOT READY report.
- **`scripts/validate-cross-refs.sh`**: CI validation script that checks agents, commands, skills, and README for broken cross-references to nonexistent components. Strips code blocks to avoid false positives.

### Changed

- **writing skill**: added explicit banned phrases list ("In today's rapidly evolving landscape", "game-changer", "Moreover" as sentence starter, etc.) with "delete and rewrite on sight" instruction
- **best-practices-researcher agent**: merged `framework-docs-researcher` into this agent. Now covers best practices, framework docs, source code analysis, and deprecation checks in one agent.
- **architecture-strategist agent**: merged `pattern-recognition-specialist` into this agent. Now covers architecture, design patterns, naming conventions, and structural integrity.
- **design-iterator agent**: removed verbatim `frontend-design` skill aesthetics block; now references the skill instead of duplicating it
- **figma-design-sync agent**: removed 80+ lines of Tailwind CSS patterns and Rails ERB examples; now references the `tailwind-css` skill
- **design-implementation-reviewer agent**: removed persona filler, added `tailwind-css` skill reference
- **performance-oracle agent**: removed hardcoded benchmarks (200ms API, 5KB bundle), removed persona filler, added `postgresql` and `react-frontend` skill references
- **pr-comment-resolver agent**: added references to `receiving-code-review` and `verification-before-completion` skills, removed generic professional conduct filler
- **bug-reproduction-validator agent**: stripped persona filler ("meticulous Bug Reproduction Specialist"), now opens with mission statement
- **spec-flow-analyzer agent**: stripped persona filler ("elite User Experience Flow Analyst"), kept scope/mission
- **security-sentinel agent**: stripped persona opener and motivational closer, replaced with direct instructions
- **data-integrity-guardian agent**: stripped persona filler, kept mission statement

### Fixed

- **kieran-python-reviewer agent**: fixed malformed example block (two assistant responses in one example)
- **kieran-typescript-reviewer agent**: fixed malformed example block (same issue)
- **bug-reproduction-validator agent**: fixed duplicate section numbering (two sections numbered "6.")
- **git-history-analyzer agent**: rewritten with concrete step-by-step methodology, explicit Bash tool usage, structured output template, and scope boundaries
- **All 21 read-only agents**: added `autoApprove: read` for frictionless file access during reviews and research
- **4 agents** (`deployment-engineer`, `devops-engineer`, `cloud-architect`, `accessibility-tester`): added missing `<examples>` blocks for better routing

### Removed

- **framework-docs-researcher agent**: merged into `best-practices-researcher`
- **pattern-recognition-specialist agent**: merged into `architecture-strategist`

## [2.44.0] - 2026-03-07

### Changed

- **code-review skill**: added SOLID smell patterns (God classes, leaky abstractions), next-steps action menu, behavior-vs-implementation test check
- **brainstorming skill**: added non-goals topic, solution-first detection, 3-5 bullet summary gate before Phase 2, convergence loop cap
- **git-worktree skill**: auto-detect and install dependencies after worktree creation, `git worktree prune` guidance
- **python-services skill**: added `asyncio.TaskGroup` for structured concurrency, `lru_cache`/`cache` memoization, connection pooling mandate
- **md-docs skill**: actionable heading style, collapsible `<details>` depth pattern, README anti-patterns section
- **react-frontend skill**: Server Action auth/authz security warning, `<Activity>` component, `template.tsx`/`default.tsx` conventions, metadata templates, `after()` API, module-level I/O hoisting, `content-visibility: auto`, defer state reads
- **nodejs-backend skill**: Piscina for worker threads, new Production Resilience section (Redis caching, load shedding, response schema serialization)
- **php-laravel skill**: query scopes, `withCount`/`withExists`, `when()` conditional queries, `DB::transaction()`, `upsert()`, model pruning, Form Request `toDto()`, conditional validation rules
- **postgresql skill**: safe schema evolution, `NULLS NOT DISTINCT`, `jsonb_path_ops`, materialized views, `fillfactor`, approximate counts, `pg_try_advisory_lock`
- **meta-prompting skill**: steelmanning in `/adversarial`, new `/premortem` pattern, synthesis requirement for combos
- **agent-native-architecture skill**: governance checklist (approval gates, audit trail, scope boundaries), VBR pattern, context durability/WAL pattern
- **linux-bash-scripting skill**: `main()` + source guard, `PS4` debug tracing, named exit codes, `PIPESTATUS`, input validation, `umask 077`, signal traps
- **terraform skill**: `moved` blocks, troubleshooting section (force-unlock, refresh-only, replace, import), `state_key` for parallel tests, Stacks awareness, `cidrsubnet()`, multi-region provider aliases
- **resolve-pr-parallel skill**: severity classification, bot-comment filtering, batch commit strategy

## [2.43.0] - 2026-03-07

### Added

- **tailwind-css skill**: new skill for Tailwind CSS v4: CSS-first configuration (`@theme`, `@utility`, `@custom-variant`), v3→v4 breaking changes, coding rules, class merging with `cn()`, component variants (`tailwind-variants`/CVA), common errors, dark mode patterns. Includes reference files for component patterns and layout patterns. Distilled from 8 skills.sh sources.

### Changed

- **code-review skill**: added scope resolution fallback chain, language-specific checks (TypeScript, Python, PHP, security), verification step, confidence levels, merge-readiness verdict
- **verification-before-completion skill**: added "letter vs spirit" clause, broader trigger conditions, rationalization prevention table
- **debugging skill**: added architectural problem indicators, expanded pattern comparison, 2 new anti-patterns
- **receiving-code-review skill**: added "can't verify" escape hatch, 3 concrete good/bad examples
- **writing-tests skill**: explicit verify steps for bug-fix-first testing, "test passes immediately" heuristic
- **brainstorming skill**: hard gate blocking implementation until design approval, git commit for design docs
- **simplifying-code skill**: stop conditions, 2 new constraints against scope creep
- **git-worktree skill**: safety verification with `git check-ignore`, baseline test verification
- **refine-prompt skill**: persistence section for saving prompts to `.ai/PROMPT.md`
- **finishing-branch skill**: concise options, inline worktree cleanup
- **md-docs skill**: CONTRIBUTING.md auto-detection, DOCS.md awareness

## [2.42.2] - 2026-02-28

### Fixed

- **postgresql skill**: pgvector dimensions now model-agnostic instead of hardcoding OpenAI ada-002's 1536
- **php-laravel, react-frontend skills**: removed duplicated "tests expose bugs" directive, added cross-reference to `writing-tests` skill
- **code-review skill**: description clarified for performing reviews (vs receiving feedback)
- **receiving-code-review skill**: description clarified for responding to review comments
- **devops-engineer, cloud-architect agents**: "Use for" → "Use when" for consistent trigger phrasing
- **agent-native-reviewer agent**: added cross-reference to `agent-native-architecture` skill
- **bug-reproduction-validator agent**: added cross-references to `writing-tests` and `debugging` skills
- **4 research agents**: removed hardcoded "2026" year note (redundant with system context)

## [2.42.1] - 2026-02-27

### Changed

- **postgresql skill**: re-distilled from upstream sources (Supabase, PlanetScale, postgres-patterns). Added RLS, concurrency patterns (UPSERT, deadlock prevention, N+1, queue processing), connection pooling, unindexed FK detection. Split operations and full-text search into `references/` for progressive disclosure.
- **code-review skill**: added test coverage and resource cleanup review steps, expanded security terms (CSRF, SSRF, path traversal, unsafe deserialization), large diff handling guidance, clean review output.
- **planning skill**: added flat-list planning tier for medium tasks, session recovery with `git diff --stat` reconciliation.
- **debugging skill**: added stale state pattern, pattern comparison technique, explicit "no root cause found" escape hatch.

## [2.42.0] - 2026-02-27

### Added

- **Skill distillery**: absorbed `~/ai/skills` repo into `distillery/`. Skills are now generated, validated, and A/B tested directly in the plugin repo. Eliminates the 3-repo pipeline.
- **mirror-to-ai-skills.sh**: new script to mirror plugin skills to the `ai-skills` public repo (reverse of old bundle-skills.sh direction)
- **skill-distiller skill**: project-level skill (`.claude/skills/skill-distiller/`) for distillery workflow

### Removed

- **bundle-skills.sh**: replaced by direct skill editing + mirror-to-ai-skills.sh
- **.bundle-manifest.json**: all skills are now native; no native/bundled distinction

## [2.41.0] - 2026-02-27

### Added

- **planning skill**: bundled `scripts/init-plan.sh` to scaffold `.plan/` directory with pre-populated template files (task_plan.md, findings.md, progress.md) and auto-gitignore. Replaces inline bash snippets with a deterministic script.
- **debugging skill**: bundled `scripts/collect-diagnostics.sh` to gather environment diagnostics (system info, language versions, git state, project files, environment variables). Supports differential analysis of working vs broken environments.
- **compound-docs skill**: bundled `scripts/validate-frontmatter.sh` to validate solution doc YAML frontmatter against the schema (required fields, enum values, date format, array constraints). Replaces LLM-based validation with deterministic checking.

### Changed

- **frontend-design skill**: added "Design Philosophy (Write First, Code Second)" section requiring a 3-sentence design philosophy (Intent, Signature, Constraint) before implementation for full pages/apps. Small components skip the philosophy and match surrounding design. Inspired by Anthropic's philosophy-first pattern in algorithmic-art/canvas-design skills.

## [2.40.0] - 2026-02-24

### Changed

- **Skill consolidation (33 → 31 skills)**: absorbed `testing-laravel` into `php-laravel` and `testing-react` into `react-frontend`. Testing content moved to `references/` for progressive disclosure. Hook trigger patterns merged into parent skills.
- **Description trimming (23 skills)**: reduced system prompt overhead by trimming skill descriptions across 23 skills. Collapsed redundant quoted trigger phrases into concise keyword lists. Removed filler phrasing ("This skill should be used when"). Preserved all meaningful trigger keywords and behavioral anchors.
- **MR/merge request triggers**: added MR trigger coverage to `code-review` and `receiving-code-review` for GitLab workflows
- **planning skill**: added cross-references to `brainstorming` (for ambiguous requirements) and `writing` (for humanizing plan prose)
- **writing-tests skill**: updated cross-references from deleted `testing-laravel`/`testing-react` to `php-laravel`/`react-frontend`

### Fixed

- **update-metadata.sh**: fixed broken jq query for hook counting after hooks.json restructure (`[.[] | .[].hooks | length]` → `[.hooks[][] | .hooks | length]`)

### Removed

- **`testing-laravel` skill**: absorbed into `php-laravel` with testing content as references
- **`testing-react` skill**: absorbed into `react-frontend` with testing content as references

## [2.39.3] - 2026-02-24

### Fixed

- **inject-skills hook**: preserve all original `tool_input` fields in `updatedInput` response. `updatedInput` is a full replacement, not a merge; returning only `{prompt}` dropped `subagent_type`, `description`, and other Task fields, causing "Agent type 'undefined' not found" errors whenever skill patterns matched a subagent prompt.

## [2.39.2] - 2026-02-23

### Fixed

- **inject-skills hook**: added missing `hookEventName: "PreToolUse"` discriminator to hook JSON output, fixing schema validation failure that silently prevented skill injection into subagents

## [2.39.1] - 2026-02-22

### Fixed

- **hooks.json**: added missing top-level `hooks` wrapper key, fixing plugin hook loading error

## [2.39.0] - 2026-02-22

### Added

- **`verification-before-completion` skill** (native): enforces fresh verification evidence before any completion claim, commit, or PR. 5-step gate function, red flags list, agent delegation rules. Prevents the most common AI failure mode: asserting success without proof.
- **`receiving-code-review` skill** (native): process code review feedback critically: verify before implementing, push back on incorrect suggestions, no performative agreement. Source-specific handling for user, agents, and external reviewers.
- **`finishing-branch` skill** (native): workflow closer presenting 4 options (merge locally, push+PR, keep, discard) with safety checks. Handles worktree cleanup. Explicit final step in the workflow chain.
- **`writing-tests` skill** (native): generic test writing discipline: test quality, real assertions over mocks, anti-patterns, rationalization table. Complements tech-specific testing-laravel and testing-react skills.

### Changed

- **`debugging` skill**: added anti-rationalization framework (merged anti-patterns + red flags into single table), "signals you're off track" section, trivially obvious bug escape with cause-vs-symptom criteria, Integration section
- **`brainstorming` skill**: added workflow chain diagram (canonical source), mkdir instruction for output dir, standardized Integration header
- **`planning` skill**: moved planning files from project root to `.plan/` directory (auto-gitignored), replaced duplicate workflow chain with Integration section
- **`workflows:work` command**: replaced TodoWrite with TaskCreate/TaskUpdate/TaskList, added Phase 2.5 verification gate, delegated Phase 4 shipping to `finishing-branch`, removed stale references (linting-agent, agent-browser skill, imgup skill), removed Co-Authored-By per global rules
- **`code-review` skill**: added Integration section cross-referencing `receiving-code-review`, `workflows:review`, and `resolve-pr-parallel`
- **`verification-before-completion` skill**: softened "exit code 0" to handle pre-existing failures, added `writing-tests` to Integration

### Fixed

- **`finishing-branch` skill**: added guard against default branch invocation, added no-remote guard (disables push/PR when no remote), aligned prerequisites with verification-before-completion for test-free projects, added commit step before options, expanded PR template, delegated worktree cleanup to `git-worktree` skill
- **`receiving-code-review` skill**: added scope table distinguishing from `pr-comment-resolver` agent, fixed triage-then-implement ordering
- **`verification-before-completion` skill**: fixed "in this message" ambiguity to "immediately before the claim", added "When No Verification Command Exists" and "When Verification Fails" sections
- **`writing-tests` skill**: added framework test-double exception (Laravel facade fakes, React providers), added "Tests expose bugs, not the reverse" principle, added Integration section
- **`resolve-pr-parallel` skill**: fixed frontmatter name from underscores to hyphens per naming convention
- **Trigger patterns**: tightened `verification-before-completion` (removed overly broad `before.*(commit|push)`), deduplicated review skill triple-match, fixed `finishing-branch` merge collision, moved `finishing-branch` to Tier 1

---

## [2.38.0] - 2026-02-22

### Added

- **`inject-skills` hook**: PreToolUse hook that intercepts Task tool calls and injects relevant SKILL.md file paths into subagent prompts via `updatedInput`, ensuring subagents follow skill methodology instead of working manually
- **Skill pattern matching**: 29 skills mapped to regex trigger patterns with 3-tier priority system (methodology > domain > supporting), capped at 5 skills per injection
- **`scripts/generate-skill-hooks.sh`**: generation script that extracts trigger keywords from SKILL.md frontmatter to produce `hooks/skill-patterns.sh` as a draft for hand-tuning

---

## [2.37.3] - 2026-02-22

### Fixed

- **MCP server**: removed legacy `.mcp.json` that was installing Context7 MCP alongside Docfork; Docfork is now the sole MCP server, declared in `plugin.json` only
- **Docfork**: no API key required by default (1,000 free requests/month); API keys only needed for team Cabinets and shared indexes

## [2.37.2] - 2026-02-22

### Changed

- **MCP server**: replace Context7 with Docfork (9,000+ libraries, 1,000 free req/month, daily updates)
- **testing-laravel**, **testing-react**: add "review tests" and "check tests" trigger keywords

## [2.37.1] - 2026-02-22

### Fixed

- **H1: Review agent → skill scope clarity**: Added scope notes to security-sentinel, performance-oracle, pattern-recognition-specialist, architecture-strategist clarifying they provide deep specialized analysis while code-review skill handles general review workflows
- **H2: Data agent disambiguation**: Added mutual scope boundaries to data-integrity-guardian (schema/constraints), data-migration-expert (migration code validation), and deployment-verification-agent (deployment checklists) to prevent overlap confusion
- **H3: design-iterator boilerplate**: Replaced verbose generic boilerplate with one-line design-specific instruction
- **H4: php-laravel testing framework**: Changed from Pest to PHPUnit syntax (`test()`/`it()` → `TestCase` extends) to match project conventions
- **H5: Phantom skill reference**: Removed nonexistent `swiss-design` skill reference from design-iterator

## [2.37.0] - 2026-02-22

### Added

- **Bundle infrastructure**: `scripts/bundle-skills.sh` and `.bundle-manifest.json` for syncing generic skills from ai-skills repo into the plugin for distribution
- **19 bundled skills**: code-review, debugging, linux-bash-scripting, md-docs, meta-prompting, nodejs-backend, php-laravel, pinescript, planning, postgresql, python-services, react-frontend, refine-prompt, reflect, simplifying-code, terraform, testing-laravel, testing-react, writing
- **`accessibility-tester` agent**: WCAG 2.1 audit: keyboard navigation, screen reader, contrast, ARIA, forms, cognitive accessibility
- **`cloud-architect` agent**: Cloud infrastructure design: Well-Architected Framework, cost optimization, DR, migration strategies, secrets management
- **`deployment-engineer` agent**: CI/CD pipeline design, deployment strategies (blue-green, canary, rolling, feature flags), GitOps workflows
- **`devops-engineer` agent**: Docker containerization, monitoring/observability (RED/USE methods, OpenTelemetry), incident management
- **External agents analysis**: `docs/external-agents-analysis.md` documenting evaluation of 14 external agents (4 imported, 10 skipped with rationale)

### Changed

- **Agent/skill overlap resolution**: Resolved 6 overlap pairs between agents and skills with clear delegation boundaries (code-simplicity-reviewer→simplifying-code, kieran-typescript-reviewer→domain skills, bug-reproduction-validator→debugging, security-sentinel→nodejs-backend, and more)
- **`php-laravel` skill**: Updated to PHP 8.4 (property hooks, asymmetric visibility, array_find/any/all), added PHPStan level 8+, production performance section (OPcache, JIT, preloading), new `references/laravel-ecosystem.md` (Notifications, Task Scheduling, Custom Casts)
- **`debugging` skill**: Expanded concurrency coverage (deadlocks, async race conditions, pool exhaustion), added Postmortem template
- **`compound-docs` skill**: Generalized all Rails/CORA-specific schema enums, field names, and examples to be stack-agnostic
- **`orchestrating-swarms` skill**: Removed Rails-specific examples from prompts
- **`file-todos` skill**: Generalized Rails Todo model reference

---

## [2.36.0] - 2026-02-21

### Removed

- **Ruby/Rails agents**: Removed `dhh-rails-reviewer`, `kieran-rails-reviewer`, `schema-drift-detector`, `lint`, and `ankane-readme-writer` agents
- **Ruby/Rails skills**: Removed `dhh-rails-style`, `dspy-ruby`, and `andrew-kane-gem-writer` skills
- **Skill creation**: Removed `create-agent-skills` and `skill-creator` skills, and `/create-agent-skill` command
- **Xcode**: Removed `/xcode-test` command
- **Utility skills**: Removed `rclone`, `agent-browser`, and `gemini-imagegen` skills
- **Company-specific**: Removed `every-style-editor` agent and skill
- **Rails-specific**: Removed `julik-frontend-races-reviewer` agent (Hotwire/Turbo/Stimulus focused)
- **Keywords**: Removed `rails`, `ruby`, `image-generation`, `agent-browser`, `browser-automation` from plugin keywords

---

## [2.35.2] - 2026-02-20

### Changed

- **`/workflows:plan` brainstorm integration**: When plan finds a brainstorm document, it now heavily references it throughout. Added `origin:` frontmatter field to plan templates, brainstorm cross-check in final review, and "Sources" section at the bottom of all three plan templates (MINIMAL, MORE, A LOT). Brainstorm decisions are carried forward with explicit references (`see brainstorm: <path>`) and a mandatory scan before finalizing ensures nothing is dropped.

---

## [2.35.1] - 2026-02-18

### Changed

- **`/workflows:work` system-wide test check**: Added "System-Wide Test Check" to the task execution loop. Before marking a task done, forces five questions: what callbacks/middleware fire when this runs? Do tests exercise the real chain or just mocked isolation? Can failure leave orphaned state? What other interfaces need the same change? Do error strategies align across layers? Includes skip criteria for leaf-node changes. Also added integration test guidance to the "Test Continuously" section.
- **`/workflows:plan` system-wide impact templates**: Added "System-Wide Impact" section to MORE and A LOT plan templates (interaction graph, error propagation, state lifecycle, API surface parity, integration test scenarios) as lightweight prompts to flag risks during planning.

---

## [2.35.0] - 2026-02-17

### Fixed

- **`/lfg` and `/slfg` first-run failures**: Made ralph-loop step optional with graceful fallback when `ralph-wiggum` skill is not installed (#154). Added explicit "do not stop" instruction across all steps (#134).
- **`/workflows:plan` not writing file in pipeline**: Added mandatory "Write Plan File" step with explicit Write tool instructions before Post-Generation Options. The file is now always written to disk before any interactive prompts (#155). Also adds pipeline-mode note to skip AskUserQuestion calls when invoked from LFG/SLFG (#134).
- **Agent namespace typo in `/workflows:plan`**: `Task spec-flow-analyzer(...)` now uses the full qualified name `Task compound-engineering:workflow:spec-flow-analyzer(...)` to prevent Claude from prepending the wrong `workflows:` prefix (#193).

---

## [2.34.0] - 2026-02-14

### Added

- **Gemini CLI target**: New converter target for [Gemini CLI](https://github.com/google-gemini/gemini-cli). Install with `--to gemini` to convert agents to `.gemini/skills/*/SKILL.md`, commands to `.gemini/commands/*.toml` (TOML format with `description` + `prompt`), and MCP servers to `.gemini/settings.json`. Skills pass through unchanged (identical SKILL.md standard). Namespaced commands create directory structure (`workflows:plan` → `commands/workflows/plan.toml`). 29 new tests. ([#190](https://github.com/EveryInc/compound-engineering-plugin/pull/190))

---

## [2.33.1] - 2026-02-13

### Changed

- **`/workflows:plan` command**: All plan templates now include `status: active` in YAML frontmatter. Plans are created with `status: active` and marked `status: completed` when work finishes.
- **`/workflows:work` command**: Phase 4 now updates plan frontmatter from `status: active` to `status: completed` after shipping. Agents can grep for status to distinguish current vs historical plans.

---

## [2.33.0] - 2026-02-12

### Added

- **`setup` skill**: Interactive configurator for review agents
  - Auto-detects project type (Rails, Python, TypeScript, etc.)
  - Two paths: "Auto-configure" (one click) or "Customize" (pick stack, focus areas, depth)
  - Writes `compound-engineering.local.md` in project root (tool-agnostic: works for Claude, Codex, OpenCode)
  - Invoked automatically by `/workflows:review` when no settings file exists
- **`learnings-researcher` in `/workflows:review`**: Always-run agent that searches `docs/solutions/` for past issues related to the PR
- **`schema-drift-detector` wired into `/workflows:review`**: Conditional agent for PRs with migrations

### Changed

- **`/workflows:review`**: Now reads review agents from `compound-engineering.local.md` settings file. Falls back to invoking setup skill if no file exists.
- **`/workflows:work`**: Review agents now configurable via settings file
- **`/release-docs` command**: Moved from plugin to local `.claude/commands/` (repo maintenance, not distributed)

### Removed

- **`/technical_review` command**: Superseded by configurable review agents

---

## [2.32.0] - 2026-02-11

### Added

- **Factory Droid target**: New converter target for [Factory Droid](https://docs.factory.ai). Install with `--to droid` to output agents, commands, and skills to `~/.factory/`. Includes tool name mapping (Claude → Factory), namespace prefix stripping, Task syntax conversion, and agent reference rewriting. 13 new tests (9 converter + 4 writer). ([#174](https://github.com/EveryInc/compound-engineering-plugin/pull/174))

---

## [2.31.1] - 2026-02-09

### Changed

- **`dspy-ruby` skill**: Complete rewrite to DSPy.rb v0.34.3 API: `.call()` / `result.field` patterns, `T::Enum` classes, `DSPy::Tools::Base` / `Toolset`. Added events system, lifecycle callbacks, fiber-local LM context, GEPA optimization, evaluation framework, typed context pattern, BAML/TOON schema formats, storage system, score reporting, RubyLLM adapter. 5 reference files (2 new: toolsets, observability), 3 asset templates rewritten.

## [2.31.0] - 2026-02-08

### Added

- **`document-review` skill**: Brainstorm and plan refinement through structured review ([@Trevin Chow](https://github.com/trevin))
- **`/sync` command**: Sync Claude Code personal config across machines ([@Terry Li](https://github.com/terryli))

### Changed

- **Context token optimization (79% reduction)**: Plugin was consuming 316% of the context description budget, causing Claude Code to silently exclude components. Now at 65% with room to grow:
  - All 29 agent descriptions trimmed from ~1,400 to ~180 chars avg (examples moved to agent body)
  - 18 manual commands marked `disable-model-invocation: true` (side-effect commands like `/lfg`, `/deploy-docs`, `/triage`, etc.)
  - 6 manual skills marked `disable-model-invocation: true` (`orchestrating-swarms`, `git-worktree`, `skill-creator`, `compound-docs`, `file-todos`, `resolve-pr-parallel`)
- **git-worktree**: Remove confirmation prompt for worktree creation ([@Sam Xie](https://github.com/samxie))
- **Prevent subagents from writing intermediary files** in compound workflow ([@Trevin Chow](https://github.com/trevin))

### Fixed

- Fix crash when hook entries have no matcher ([@Roberto Mello](https://github.com/robertomello))
- Fix git-worktree detection where `.git` is a file, not a directory ([@David Alley](https://github.com/davidalley))
- Backup existing config files before overwriting in sync ([@Zac Williams](https://github.com/zacwilliams))
- Note new repository URL ([@Aarni Koskela](https://github.com/aarnikoskela))
- Plugin component counts corrected: 29 agents, 24 commands, 18 skills

---

## [2.30.0] - 2026-02-05

### Added

- **`orchestrating-swarms` skill**: guide to multi-agent orchestration
  - Covers primitives: Agent, Team, Teammate, Leader, Task, Inbox, Message, Backend
  - Documents two spawning methods: subagents vs teammates
  - Explains all 13 TeammateTool operations
  - Includes orchestration patterns: Parallel Specialists, Pipeline, Self-Organizing Swarm
  - Details spawn backends: in-process, tmux, iterm2
  - Provides complete workflow examples
- **`/slfg` command**: Swarm-enabled variant of `/lfg` that uses swarm mode for parallel execution

### Changed

- **`/workflows:work` command**: Added optional Swarm Mode section for parallel execution with coordinated agents

---

## [2.29.0] - 2026-02-04

### Added

- **`schema-drift-detector` agent**: Detects unrelated schema.rb changes in PRs
  - Compares schema.rb diff against migrations in the PR
  - Catches columns, indexes, and tables from other branches
  - Prevents accidental inclusion of local database state
  - Provides clear fix instructions (checkout + migrate)
  - Essential pre-merge check for any PR with database changes

---

## [2.28.0] - 2026-01-21

### Added

- **`/workflows:brainstorm` command**: Guided ideation flow to expand options quickly (#101)

### Changed

- **`/workflows:plan` command**: Smarter research decision logic before deep dives (#100)
- **Research checks**: Mandatory API deprecation validation in research flows (#102)
- **Docs**: Call out experimental OpenCode/Codex providers and install defaults
- **CLI defaults**: `install` pulls from GitHub by default and writes OpenCode/Codex output to global locations

### Merged PRs

- [#102](https://github.com/EveryInc/compound-engineering-plugin/pull/102) feat(research): add mandatory API deprecation validation
- [#101](https://github.com/EveryInc/compound-engineering-plugin/pull/101) feat: Add /workflows:brainstorm command and skill
- [#100](https://github.com/EveryInc/compound-engineering-plugin/pull/100) feat(workflows:plan): Add smart research decision logic

### Contributors

Huge thanks to the community contributors who made this release possible! 🙌

- **[@tmchow](https://github.com/tmchow)**: Brainstorm workflow, research decision logic (2 PRs)
- **[@jaredmorgenstern](https://github.com/jaredmorgenstern)**: API deprecation validation

---

## [2.27.0] - 2026-01-20

### Added

- **`/workflows:plan` command**: Interactive Q&A refinement phase (#88)
  - After generating initial plan, now offers to refine with targeted questions
  - Asks up to 5 questions about ambiguous requirements, edge cases, or technical decisions
  - Incorporates answers to strengthen the plan before finalization

### Changed

- **`/workflows:work` command**: Incremental commits and branch safety (#93)
  - Now commits after each completed task instead of batching at end
  - Added branch protection checks before starting work
  - Better progress tracking with per-task commits

### Fixed

- **`dhh-rails-style` skill**: Fixed broken markdown table formatting (#96)
- **Documentation**: Updated hardcoded year references from 2025 to 2026 (#86, #91)

### Contributors

Huge thanks to the community contributors who made this release possible! 🙌

- **[@tmchow](https://github.com/tmchow)**: Interactive Q&A for plans, incremental commits, year updates (3 PRs!)
- **[@ashwin47](https://github.com/ashwin47)**: Markdown table fix
- **[@rbouschery](https://github.com/rbouschery)**: Documentation year update

### Summary

- 27 agents, 23 commands, 14 skills, 1 MCP server

---

## [2.26.5] - 2026-01-18

### Changed

- **`/workflows:work` command**: Now marks off checkboxes in plan document as tasks complete
  - Added step to update original plan file (`[ ]` → `[x]`) after each task
  - Ensures no checkboxes are left unchecked when work is done
  - Keeps plan as living document showing progress

---

## [2.26.4] - 2026-01-15

### Changed

- **`/workflows:work` command**: PRs now include Compound Engineered badge
  - Updated PR template to include badge at bottom linking to plugin repo
  - Added badge requirement to quality checklist
  - Badge provides attribution and link to the plugin that created the PR

---

## [2.26.3] - 2026-01-14

### Changed

- **`design-iterator` agent**: Now auto-loads design skills at start of iterations
  - Added "Step 0: Discover and Load Design Skills (MANDATORY)" section
  - Discovers skills from ~/.claude/skills/, .claude/skills/, and plugin cache
  - Maps user context to relevant skills (Swiss design → swiss-design skill, etc.)
  - Reads SKILL.md files to load principles into context before iterating
  - Extracts key principles: grid specs, typography rules, color philosophy, layout principles
  - Skills are applied throughout ALL iterations for consistent design language

---

## [2.26.2] - 2026-01-14

### Changed

- **`/test-browser` command**: Clarified to use agent-browser CLI exclusively
  - Added explicit "CRITICAL: Use agent-browser CLI Only" section
  - Added warning: "DO NOT use Chrome MCP tools (mcp__claude-in-chrome__*)"
  - Added Step 0: Verify agent-browser installation before testing
  - Added full CLI reference section at bottom
  - Added Next.js route mapping patterns

---

## [2.26.1] - 2026-01-14

### Changed

- **`best-practices-researcher` agent**: Now checks skills before going online
  - Phase 1: Discovers and reads relevant SKILL.md files from plugin, global, and project directories
  - Phase 2: Only goes online for additional best practices if skills don't provide enough coverage
  - Phase 3: Synthesizes all findings with clear source attribution (skill-based > official docs > community)
  - Skill mappings: Rails → dhh-rails-style, Frontend → frontend-design, AI → agent-native-architecture, etc.
  - Prioritizes curated skill knowledge over external sources for trivial/common patterns

---

## [2.26.0] - 2026-01-14

### Added

- **`/lfg` command**: Full autonomous engineering workflow
  - Orchestrates complete feature development from plan to PR
  - Runs: plan → deepen-plan → work → review → resolve todos → test-browser → feature-video
  - Uses ralph-loop for autonomous completion
  - Migrated from local command, updated to use `/test-browser` instead of `/playwright-test`

### Summary

- 27 agents, 21 commands, 14 skills, 1 MCP server

---

## [2.25.0] - 2026-01-14

### Added

- **`agent-browser` skill**: Browser automation using Vercel's agent-browser CLI
  - Navigate, click, fill forms, take screenshots
  - Uses ref-based element selection (simpler than Playwright)
  - Works in headed or headless mode

### Changed

- **Replaced Playwright MCP with agent-browser**: Simpler browser automation across all browser-related features:
  - `/test-browser` command - Now uses agent-browser CLI with headed/headless mode option
  - `/feature-video` command - Uses agent-browser for screenshots
  - `design-iterator` agent - Browser automation via agent-browser
  - `design-implementation-reviewer` agent - Screenshot comparison
  - `figma-design-sync` agent - Design verification
  - `bug-reproduction-validator` agent - Bug reproduction
  - `/review` workflow - Screenshot capabilities
  - `/work` workflow - Browser testing

- **`/test-browser` command**: Added "Step 0" to ask user if they want headed (visible) or headless browser mode

### Removed

- **Playwright MCP server**: Replaced by agent-browser CLI (simpler, no MCP overhead)
- **`/playwright-test` command**: Renamed to `/test-browser`

### Summary

- 27 agents, 20 commands, 14 skills, 1 MCP server

---

## [2.23.2] - 2026-01-09

### Changed

- **`/reproduce-bug` command**: Enhanced with Playwright visual reproduction:
  - Added Phase 2 for visual bug reproduction using browser automation
  - Step-by-step guide for navigating to affected areas
  - Screenshot capture at each reproduction step
  - Console error checking
  - User flow reproduction with clicks, typing, and snapshots
  - Better documentation structure with 4 clear phases

### Summary

- 27 agents, 21 commands, 13 skills, 2 MCP servers

---

## [2.23.1] - 2026-01-08

### Changed

- **Agent model inheritance**: All 26 agents now use `model: inherit` so they match the user's configured model. Only `lint` keeps `model: haiku` for cost efficiency. (fixes #69)

### Summary

- 27 agents, 21 commands, 13 skills, 2 MCP servers

---

## [2.23.0] - 2026-01-08

### Added

- **`/agent-native-audit` command**: agent-native architecture review
  - Launches 8 parallel sub-agents, one per core principle
  - Principles: Action Parity, Tools as Primitives, Context Injection, Shared Workspace, CRUD Completeness, UI Integration, Capability Discovery, Prompt-Native Features
  - Each agent produces specific score (X/Y format with percentage)
  - Generates summary report with overall score and top 10 recommendations
  - Supports single principle audit via argument

### Summary

- 27 agents, 21 commands, 13 skills, 2 MCP servers

---

## [2.22.0] - 2026-01-05

### Added

- **`rclone` skill**: Upload files to S3, Cloudflare R2, Backblaze B2, and other cloud storage providers

### Changed

- **`/feature-video` command**: Enhanced with:
  - Better ffmpeg commands for video/GIF creation (proper scaling, framerate control)
  - rclone integration for cloud uploads
  - Screenshot copying to project folder
  - Improved upload options workflow

### Summary

- 27 agents, 20 commands, 13 skills, 2 MCP servers

---

## [2.21.0] - 2026-01-05

### Fixed

- Version history cleanup after merge conflict resolution

### Summary

This release consolidates all recent work:
- `/feature-video` command for recording PR demos
- `/deepen-plan` command for enhanced planning
- `create-agent-skills` skill rewrite (official spec compliance)
- `agent-native-architecture` skill major expansion
- `dhh-rails-style` skill consolidation (merged dhh-ruby-style)
- 27 agents, 20 commands, 12 skills, 2 MCP servers

---

## [2.20.0] - 2026-01-05

### Added

- **`/feature-video` command**: Record video walkthroughs of features using Playwright

### Changed

- **`create-agent-skills` skill**: Complete rewrite to match Anthropic's official skill specification

### Removed

- **`dhh-ruby-style` skill**: Merged into `dhh-rails-style` skill

---

## [2.19.0] - 2025-12-31

### Added

- **`/deepen-plan` command**: Power enhancement for plans. Takes an existing plan and runs parallel research sub-agents for each major section to add:
  - Best practices and industry patterns
  - Performance optimizations
  - UI/UX improvements (if applicable)
  - Quality enhancements and edge cases
  - Real-world implementation examples

  The result is a deeply grounded, production-ready plan with concrete implementation details.

### Changed

- **`/workflows:plan` command**: Added `/deepen-plan` as option 2 in post-generation menu. Added note: if running with ultrathink enabled, automatically run deepen-plan for maximum depth.

## [2.18.0] - 2025-12-25

### Added

- **`agent-native-architecture` skill**: Added **Dynamic Capability Discovery** pattern and **Architecture Review Checklist**:

  **New Patterns in mcp-tool-design.md:**
  - **Dynamic Capability Discovery**: For external APIs (HealthKit, HomeKit, GraphQL), build a discovery tool (`list_*`) that returns available capabilities at runtime, plus a generic access tool that takes strings (not enums). The API validates, not your code. This means agents can use new API capabilities without code changes.
  - **CRUD Completeness**: Every entity the agent can create must also be readable, updatable, and deletable. Incomplete CRUD = broken action parity.

  **New in SKILL.md:**
  - **Architecture Review Checklist**: Pushes reviewer findings earlier into the design phase. Covers tool design (dynamic vs static, CRUD completeness), action parity (capability map, edit/delete), UI integration (agent → UI communication), and context injection.
  - **Option 11: API Integration**: New intake option for connecting to external APIs like HealthKit, HomeKit, GraphQL
  - **New anti-patterns:** Static Tool Mapping (building individual tools for each API endpoint), Incomplete CRUD (create-only tools)
  - **Tool Design Criteria** section added to success criteria checklist

  **New in shared-workspace-architecture.md:**
  - **iCloud File Storage for Multi-Device Sync**: Use iCloud Documents for your shared workspace to get free, automatic multi-device sync without building a sync layer. Includes implementation pattern, conflict handling, entitlements, and when NOT to use it.

### Philosophy

This update codifies a key insight for **agent-native apps**: when integrating with external APIs where the agent should have the same access as the user, use **Dynamic Capability Discovery** instead of static tool mapping. Instead of building `read_steps`, `read_heart_rate`, `read_sleep`... build `list_health_types` + `read_health_data(dataType: string)`. The agent discovers what's available, the API validates the type.

Note: This pattern is specifically for agent-native apps following the "whatever the user can do, the agent can do" philosophy. For constrained agents with intentionally limited capabilities, static tool mapping may be appropriate.

---

## [2.17.0] - 2025-12-25

### Enhanced

- **`agent-native-architecture` skill**: Major expansion based on real-world learnings from building the Every Reader iOS app. Added 5 new reference documents and expanded existing ones:

  **New References:**
  - **dynamic-context-injection.md**: How to inject runtime app state into agent system prompts. Covers context injection patterns, what context to inject (resources, activity, capabilities, vocabulary), implementation patterns for Swift/iOS and TypeScript, and context freshness.
  - **action-parity-discipline.md**: Workflow for ensuring agents can do everything users can do. Includes capability mapping templates, parity audit process, PR checklists, tool design for parity, and context parity guidelines.
  - **shared-workspace-architecture.md**: Patterns for agents and users working in the same data space. Covers directory structure, file tools, UI integration (file watching, shared stores), agent-user collaboration patterns, and security considerations.
  - **agent-native-testing.md**: Testing patterns for agent-native apps. Includes "Can Agent Do It?" tests, the Surprise Test, automated parity testing, integration testing, and CI/CD integration.
  - **mobile-patterns.md**: Mobile-specific patterns for iOS/Android. Covers background execution (checkpoint/resume), permission handling, cost-aware design (model tiers, token budgets, network awareness), offline handling, and battery awareness.

  **Updated References:**
  - **architecture-patterns.md**: Added 3 new patterns: Unified Agent Architecture (one orchestrator, many agent types), Agent-to-UI Communication (shared data store, file watching, event bus), and Model Tier Selection (fast/balanced/powerful).

  **Updated Skill Root:**
  - **SKILL.md**: Expanded intake menu (now 10 options including context injection, action parity, shared workspace, testing, mobile patterns). Added 5 new agent-native anti-patterns (Context Starvation, Orphan Features, Sandbox Isolation, Silent Actions, Capability Hiding). Expanded success criteria with agent-native and mobile-specific checklists.

- **`agent-native-reviewer` agent**: Expanded review process covering all new patterns. Now checks for action parity, context parity, shared workspace, tool design (primitives vs workflows), dynamic context injection, and mobile-specific concerns. Includes detailed anti-patterns, output format template, quick checks ("Write to Location" test, Surprise test), and mobile-specific verification.

### Philosophy

These updates operationalize a key insight from building agent-native mobile apps: **"The agent should be able to do anything the user can do, through tools that mirror UI capabilities, with full context about the app state."** The failure case that prompted these changes: an agent asked "what reading feed?" when a user said "write something in my reading feed", because it had no `publish_to_feed` tool and no context about what "feed" meant.

## [2.16.0] - 2025-12-21

### Enhanced

- **`dhh-rails-style` skill**: Massively expanded reference documentation incorporating patterns from Marc Köhlbrugge's Unofficial 37signals Coding Style Guide:
  - **controllers.md**: Added authorization patterns, rate limiting, Sec-Fetch-Site CSRF protection, request context concerns
  - **models.md**: Added validation philosophy, let it crash philosophy (bang methods), default values with lambdas, Rails 7.1+ patterns (normalizes, delegated types, store accessor), concern guidelines with touch chains
  - **frontend.md**: Added Turbo morphing best practices, Turbo frames patterns, 6 new Stimulus controllers (auto-submit, dialog, local-time, etc.), Stimulus best practices, view helpers, caching with personalization, broadcasting patterns
  - **architecture.md**: Added path-based multi-tenancy, database patterns (UUIDs, state as records, hard deletes, counter caches), background job patterns (transaction safety, error handling, batch processing), email patterns, security patterns (XSS, SSRF, CSP), Active Storage patterns
  - **gems.md**: Added expanded what-they-avoid section (service objects, form objects, decorators, CSS preprocessors, React/Vue), testing philosophy with Minitest/fixtures patterns

### Credits

- Reference patterns derived from [Marc Köhlbrugge's Unofficial 37signals Coding Style Guide](https://github.com/marckohlbrugge/unofficial-37signals-coding-style-guide)

## [2.15.2] - 2025-12-21

### Fixed

- **All skills**: Fixed spec compliance issues across 12 skills:
  - Reference files now use proper markdown links (`[file.md](./references/file.md)`) instead of backtick text
  - Descriptions now use third person ("This skill should be used when...") per skill-creator spec
  - Affected skills: agent-native-architecture, andrew-kane-gem-writer, compound-docs, create-agent-skills, dhh-rails-style, dspy-ruby, every-style-editor, file-todos, frontend-design, gemini-imagegen

### Added

- **CLAUDE.md**: Added Skill Compliance Checklist with validation commands for ensuring new skills meet spec requirements

## [2.15.1] - 2025-12-18

### Changed

- **`/workflows:review` command**: Section 7 now detects project type (Web, iOS, or Hybrid) and offers appropriate testing. Web projects get `/playwright-test`, iOS projects get `/xcode-test`, hybrid projects can run both.

## [2.15.0] - 2025-12-18

### Added

- **`/xcode-test` command**: Build and test iOS apps on simulator using XcodeBuildMCP. Automatically detects Xcode project, builds app, launches simulator, and runs test suite. Includes retries for flaky tests.

- **`/playwright-test` command**: Run Playwright browser tests on pages affected by current PR or branch. Detects changed files, maps to affected routes, generates/runs targeted tests, and reports results with screenshots.
