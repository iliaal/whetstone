# Scope and mode selection

Read for a standalone review whose scope or review mode is not already fixed by the caller.

## Scope Resolution

**Pre-flight**: verify `git rev-parse --git-dir` exists before anything else. If not in a git repo, ask for explicit file paths via AskUserQuestion (Claude Code; load with ToolSearch `select:AskUserQuestion` if not loaded) or request_user_input (Codex); fall back to numbered options in chat. Later asks reuse this channel.

When no specific files are given, resolve scope via this fallback chain:
1. User-specified files/directories (explicit request)
2. Session-modified files, attributed from session records rather than Git alone
3. All uncommitted files
4. Untracked files (`git ls-files --others --exclude-standard`), often the most review-worthy
5. **Zero files → stop.** Ask what to review (ask channel above).

For local scope covering staged and unstaged changes, enumerate both
`git diff --cached --no-textconv --no-ext-diff --name-status <selected-base>`
and `git diff --no-textconv --no-ext-diff --name-status`. Use the caller's frozen
base, defaulting to HEAD. Add selected untracked files. Keep each transition's
status and fingerprint separate; a net diff can hide an index defect undone in
the working tree. Retain any caller-selected version or file boundary. Capture
the corresponding patches as described in [scope-resolution.md](./scope-resolution.md).

Exclusions: apply the canonical list in [scope-resolution.md](./scope-resolution.md); that file owns which categories drop out and which stay selected. Do not keep a local copy of the categories here.

### Base-branch resolution for branch reviews

When the review target is a branch (not a working-tree diff), the comparison range is the **merge-base**, not the working-tree delta; resolve it before reading any diff. Fallback chain (PR base → default-branch inference → `origin/*` → `git merge-base` → unshallow retry), stacked-branch detail, and the "never fall back to `git diff HEAD`" rule in [scope-resolution.md](./scope-resolution.md). Stacked branches: prefer the platform's `base_sha` (`gh pr diff`); a local merge-base over-covers.

**Off-scope filter (always, after any branch review): intersect finding anchors with the change's `--name-only` set; discard non-intersecting findings.** A finding the change takes part in (a new caller, route, or input into an old sink, a removed guard) is anchored at that changed line and survives; the unchanged sink's `file:line` is context in its body. A flaw with no changed line on its path is pre-existing: list it as "predates change" per [false-positive-suppression.md](./false-positive-suppression.md) category 1.

### Coverage gate

Enumerate changed files **before** exclusions and track each `(path, change-status)` entry through `selected -> pending -> covered | failed` or `excluded(reason)` per [scope-resolution.md](./scope-resolution.md). Qualify local change statuses by their transition so index and working-tree versions remain distinct. Keep tests and deletions reviewable. Give each selected entry one correctness owner; any pending or failed entry forces **Not ready**. List exclusions under Residual Risks.

## Review Mode Selection

**Run this BEFORE reading the full diff.** Use metadata only (`--stat` and the file list for the selected transitions or frozen range); reading the diff first creates analysis momentum that bypasses mode selection. For local scope covering both transitions, include both in line totals and count each path once for file/directory signals.

**Exceptions first**: passive prose and mechanical refactors with no behavior change usually need only a single pass. Classify files by their role: agent instructions, configuration, executable examples, and policy/gate definitions remain subject to correctness/security review even in Markdown. A short diff or `.md` extension alone does not override material risk signals.

**Verification-mechanism carve-out:** even when a change stays single-pass by the exceptions above, if it *is* a verification mechanism (CI/CD gate, merge-block check, coverage/lint gate, build/deploy step, or test infra/mock that could mask a real failure), apply the "can this silently false-pass?" lens during the single-pass review: the mechanism can go green while the thing it guards is red. In deep review this same lens runs as a size-independent red-team trigger (see [deep-review.md](./deep-review.md)). A diff that modifies a documented-standards file (including CLAUDE.md, AGENTS.md, CONTRIBUTING.md, STYLE.md, STANDARDS.md, CODING_STANDARDS.md, lint configs, standards discovered under docs, and files named as standards by repo instructions) gets the same treatment: it is not "pure documentation", so apply deep-review's standards-disclosure rule (quote each rule added or loosened and the findings it would suppress in this same diff, which still report) during the single-pass review.

### Outcome-integrity lens

Apply these checks to tests, validators, CI gates, specifications, golden files, dependency policy, demos, and conformance tooling regardless of diff size:

- Compare the base and head oracle. Flag weakened assertions, removed discriminating cases, narrower subjects, relaxed validators, or changed acceptance criteria that make the same defect pass.
- Review golden and expected-output changes semantically. A regenerated file and a green suite do not prove that the new output is intended.
- Require each new check, matrix, report, or process artifact to name the observed defect class or release capability it gates. Flag speculative verification machinery as scope without a deliverable.
- Reject vendoring, wrappers, or shims that bypass an explicit dependency or runtime policy unless the policy itself changed through the repository's authorized decision path.
- Look for demo identities, fixed records, special SKUs, or hard-coded subjects that prove only the showcased path. Require varied or runtime-selected subjects when general behavior is claimed.
- Treat process-only changes as process changes. Do not describe them as feature delivery unless the requested deliverable is the process artifact itself.

| Signal | Threshold |
|--------|-----------|
| Lines changed (excluding test files) | >300 |
| Files touched (excluding test files) | >8 |
| Top-level directories spanned (non-test) | >3 |
| Security-sensitive paths (auth, crypto, payments, permissions) | any |
| Database migrations | any |
| API surface changes (public endpoints, exported interfaces) | any |

**Test file exclusion:** apply `-- ':!tests/' ':!*.test.*' ':!*.spec.*' ':!*_test.*'` to each selected diff's `--stat` command. Report both totals: "450 lines changed (280 excluding tests)."

**3+ signals → deep review.** Inform the user, then dispatch parallel specialist agents per [deep-review.md](./deep-review.md). Pass the diff to agents; do NOT read it first. **Stop here and skip the standard review.**

**2 signals → suggest** (ask channel above): "This touches N files across M modules. Deep review?"

**0-1 signals → standard review.** Proceed with the skill's standard review.

**Consequence trace within standard review.** When the standard pass traces, from the changed code or the code it newly calls, a credible failure with material consequence (money moved twice or wrongly, access granted or data disclosed wrongly, persistent data corrupted or lost, or an irreversible external effect), suggest deep review the same way as the 2-signal case: ask through the same channel and cite the traced scenario as the reason. The trace must come from code behavior; path names, keywords, and diff size are not trace evidence, although security-sensitive paths still count as signals in the table above.

Override: `deep` forces multi-agent, `quick` forces single-pass.
