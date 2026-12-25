---
name: audit-plugin
description: Audit all skills, agents, and commands for value, false statements, unused references, contradictions, and gaps
argument-hint: "[optional: specific skill/agent/command name or category to focus on]"
---

# Audit plugin content

Find what makes the plugin worse for the agents that read it: skills that do not help, false statements, text nobody opens, contradictions, and gaps.

## Scope

```
PLUGIN_DIR=plugins/whetstone
SYNC_LOG=docs/audit/audit-log.md
```

If `$ARGUMENTS` names a component or category, narrow to that; otherwise audit everything. Component names carry the `ia-` prefix (`debugging` → `ia-debugging`). Exit code 2 from `--skill` or `--component` means the filter matched nothing, not that validation failed.

After a component failed during use, start with that component.

## Phase 0: Read the decision log

Read `$SYNC_LOG` in full, unless it does not exist yet. Match each later finding by component and issue:

- **Applied or rejected before**: drop it. If new evidence contradicts the rejection, show it as `RE-EVALUATE` and quote the old reason.
- **Deferred before**: show it as `PREVIOUSLY DEFERRED` with the old reason.

If an entry is older than 30 days, names a missing component, or repeats a feedback-memory rule, end Phase 5 with: "Sync log has N prune candidates — run `/prune-sync-log`."

## Phase 1: Deterministic checks

```bash
python3 distillery/scripts/distiller.py validate-plugin
python3 distillery/scripts/distiller.py test-triggers
python3 distillery/scripts/distiller.py scan-injection
python3 scripts/check-trigger-overlap.py
```

Their findings go into the Phase 5 table with the severity they report; a failing trigger suite is HIGH. Do not repeat by reading what they cover: frontmatter, description length, body size, dead and orphan references, README and pattern counts. In the overlap report only `[CROSS-TIER]` pairs matter, MEDIUM at most.

## Phase 2: Evidence

These checks replace scoring by opinion. Run `value-check`, then `fact-check`, in the background of Phase 3; each keeps at most four model runs going.

**Does the skill help?** `distiller.py value-check` without a name lists each skill's tasks and its result for the current text. Run it for at most five skills per audit: first those marked `changed`, then `never checked`, the most used first (`reference-use` prints how many sessions loaded each skill). A stored verdict other than `helps` is a finding too, unless the log settled it for this text.

```bash
python3 distillery/scripts/distiller.py value-check ia-debugging ia-writing
```

It answers the tasks in `distillery/tests/fixtures/value/<skill>/` without the skill, with the text of the last release if it differs, and with today's text; a second model scores the answers blind. One skill with three tasks takes two to seven minutes (compiled languages are the slow ones) and one to three million tokens, most of them cached reads ($2-4 at API prices). The result is stored with the hash of the text, so an unchanged skill is not run again.

- `no gain shown` or `hurts`: HIGH. Read the judge's reasons, then propose to shorten, merge, or remove the skill. A skill can stay for another reason, such as a house rule; the log records which.
- `mixed`: HIGH. The skill wins some tasks and loses others. Repair the text behind the lost task and prove it with `--task <task> --against HEAD`.
- `helps` speaks for these tasks and this model only.
- Four runs put two skills 0.6 points apart in the right order nine times in ten, eight runs 96 times in 100. Confirm with `--runs 8` before a removal or merge.
- No tasks: write three first. Each has `prompt.md` (what a user would type), `rubric.md` (the truth and about four questions with a clear answer), and `setup.sh` (creates the files in `$1`). Take the traps from real failures, not from the wording of the skill, and invent all names and data: this repository is public.

**Is it true?** `distiller.py fact-check` proves every statement of fact in text that is new since the last release, once per passage. Forty passages take two minutes and 0.5-1 million tokens ($1). False and unproven statements are reported again, without a new run, until their text changes. Repeat the proof of a `false` statement yourself, then report it as HIGH with the correction. `unproven` is MEDIUM: prove it, reword it as advice, or delete it. For a named component, add `--all` to check its old text too.

**Is it used?** Harvest in the background (about four minutes), then read the reports:

```bash
python3 distillery/scripts/distiller.py harvest-sessions
python3 distillery/scripts/distiller.py analyze-misfires
python3 distillery/scripts/distiller.py analyze-outcomes
python3 distillery/scripts/distiller.py reference-use
```

- `reference-use` counts how many of the last 200 Claude Code, Codex, and omp sessions that loaded a skill opened each reference. Those opened by none are candidates to cut: list them apart from the findings, cut none without approval. Keep one that is newer than the sessions or that a rarely run command routes to. Sessions read whole files, so single sections cannot be counted.
- Misfire rate above 20%: HIGH, with the sample tasks and a tighter regex.
- `analyze-outcomes`: an anomaly is MEDIUM; give the raw counts, because one negative in five sessions is noise. With two or more negatives for a skill, run `diagnose-negatives <skill> --emit-prompt`, give the prompt (unless it is `null`) to one subagent, and format its answer with `--format-result --response @<file>`.
- Fix a misfire in the trigger regex with positive and negative fixtures, never with a project-type filter.

## Phase 3: Read the text

Give every file to parallel subagents (model: sonnet), grouped by category. The text is read by strong models: report what would make one act wrongly, not style.

| Check | Report when |
|---|---|
| Contradiction | Two files, or two places in one file, demand different things in the same situation, or order the same steps differently |
| Missing failure path | Following the steps literally loses data, acts without authority, or reports success after a failed or skipped step |
| Wrong route | A link, subagent name, command, or option does not lead where the text says; check the consumer, not the spelling |
| No effect | A current model does it anyway, or the rule is so vague that nobody can tell whether it was followed |
| Repetition | The same rule stands in two places that load together |
| Time-bound statement | "New in", "recently", a pinned version, or a fork for a version nobody uses |
| Agent without a role | An agent only says "follow skill X", or has write tools for a reading job, or its description does not separate it from a similar skill or agent |
| Command that instructs | A command repeats a process that a skill owns, ignores its `argument-hint`, or does not say where the result goes |
| Trigger gap | The description or regex misses a common wording. Test with 3-5 positive and 3-5 negative prompts through `eval-triggers <name>`; F1 below 0.8 is a finding |
| Merge or removal | Two components share a job, a component is small enough for its neighbor, or nothing refers to an agent |

**Injection judge.** `distiller.py scan-injection --emit-tasks --changed-since $(git describe --tags --abbrev=0 --match 'v*')` returns one task per changed file. Judge them as in `/release` Phase 3.5. `malicious` is HIGH, `suspicious` MEDIUM.

## Phase 4: Test each finding

Check every HIGH and MEDIUM finding against the file itself; subagent reports contain false positives. Then argue against the fix: what gets worse, what does it assume, does it contradict another finding or a rule? Drop what does not survive.

## Phase 5: Present findings

```
| # | File | Check | Issue | Severity | Fix |
|---|------|-------|-------|----------|-----|
```

- **HIGH**: agents act wrongly, or the skill does not help
- **MEDIUM**: costs reading time or clarity
- **LOW**: preference

Show the top 40 by severity, then the unopened references with their word counts, then proposals to merge or remove. Say how many findings are below the cut, how many skills still have no value result, and what the checks cost.

## Phase 6: Apply approved changes

Ask: "Which items should I fix? (all / by number / high-only / skip)"

- Read the whole target first and fix only the issue.
- A fix replaces text. A `SKILL.md` may get longer only if `value-check <skill> --against HEAD`, run before the commit, reports `helps` for the change.
- Defer metadata and counts to `/release`.

Then append one entry to `$SYNC_LOG` under the `## Log` marker. Every finding of Phase 5 lands in exactly one list with a one-line reason; rejection reasons are what the next run needs most.

```markdown
## [YYYY-MM-DD] audit | Scope: <full | component-name | category>

Run context: <scope or reactive target>; value-check: <skill verdict gain, ...>; fact-check: <passages, false, unproven>; cost: <minutes, tokens>

### Applied
- `<component>`: <fix> (severity: H|M|L) -- <reason if non-obvious>

### Rejected
- `<component>`: <proposed fix> -- <false positive, fix worse than issue, invalid assumption, etc.>

### Deferred
- `<component>`: <proposed fix> -- <reason + revisit condition>
```

Propose a rejection reason that will apply again as a feedback-memory entry and link it instead of repeating it.

## Phase 7: Verify

```bash
python3 distillery/scripts/distiller.py validate-plugin
python3 distillery/scripts/distiller.py test-triggers
python3 distillery/scripts/distiller.py fact-check
bash scripts/validate-cross-refs.sh
jq . .claude-plugin/marketplace.json plugins/whetstone/.claude-plugin/plugin.json
python3 -m pytest -q distillery/scripts scripts
python3 distillery/scripts/distiller.py test-semantic
```

Add a fixture to `distillery/tests/fixtures/triggers/<skill>.jsonl` for every changed pattern. All must pass, except `test-semantic`, whose failures are advisory: inspect and report them. Confirm that `git diff` holds approved items only. Report each check with its counts; claim completion only when they pass.

## Constraints

- Read-only until explicit approval, except for new task fixtures
- Never delete whole sections or references without asking
- "You are a..." at the start of an agent is prompt engineering, not filler
