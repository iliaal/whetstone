---
name: sync-from-repos
description: Analyze reference repos and recommend skill/agent/command improvements that a task or a corrected fact proves
argument-hint: "[optional: specific skill or repo to focus on]"
---

# Sync from reference repos

Scan the reference repositories, compare them with the plugin, and recommend what demonstrably improves it. No change stays without approval.

```
REPOS_DIR=~/ai/repos
PLUGIN_DIR=plugins/whetstone
SYNC_LOG=docs/audit/audit-log.md
```

If `$ARGUMENTS` names a skill or repo, narrow to that.

## Phase 0: Read the decision log

Read `$SYNC_LOG` in full, unless it does not exist yet. Take from it:

- The **Retired sources** and **Standing guards** above the `## Log` marker.
- Every finding already judged, by component and pattern. Drop one that was applied or rejected; if new evidence contradicts the rejection, show it as `RE-EVALUATE` with the old reason. Show a deferred one as `PREVIOUSLY DEFERRED` with its reason.

If an entry is older than 30 days, names a missing component or repo, or repeats a rule in `MEMORY.md`, end Phase 4 with: "Sync log has N prune candidates (age: X, stale-ref: Y, superseded: Z) — run `/prune-sync-log`."

## Phase 1: Pull

Record each repo's HEAD, then pull:

```bash
cd ~/ai/repos && bash pull-all.sh
```

If `pull-all.sh` does not exist, run `git pull` in each repo.

## Phase 2: Read the sources

Give every repo in `$REPOS_DIR/` to its own subagent, in parallel, and treat each `*.md` directly in `$REPOS_DIR/` as one more source (`loose:<filename>`). `python3 scripts/compare-repos.py --output /tmp/whetstone-cmp.md ~/ai/repos/*/` lists likely overlaps to read first; remove its `.compare-cache/` afterwards.

Three kinds of source get less than a full pass, each only with proof:

- **Unchanged**: its HEAD (for a loose note, its mtime) equals the one under `### Scanned SHAs` of the last full sync. If `git diff --name-only <whetstone SHA of that scan>..HEAD -- $PLUGIN_DIR` is empty, skip it (unchanged-skipped). Otherwise compare it only with those changed plugin files (unchanged-rechecked).
- **Retired**: its HEAD equals the pinned SHA in the Retired sources table (retired-unchanged). If HEAD moved, the retirement is void: scan the delta, then pin the new SHA or strike the entry.
- **Obviously no reference**: project-specific tooling, exports, license and changelog files.

Each subagent:

1. Finds skills, agents, commands, hooks, and embedded rules (`SKILL.md`, `CLAUDE.md`, `AGENTS.md`, and Markdown in directories such as `skills/`, `agents/`, `commands/`, `.claude/`, `plugins/`, or non-standard ones).
2. Reads the 15-20 most substantial files in full, or all if there are fewer. It decides after reading, not from names.
3. Returns specific rules and techniques with file and line, and for each **the mistake an agent makes without it**. An idea without such a mistake is not returned. Technology explanations, general programming knowledge, vague directives, and generic checklists are not ideas.

## Phase 3: Compare and prove

Read the target's full body before calling anything missing; frontmatter and inventories do not show it. An idea can fit another type than its source: a rule from a foreign skill may belong in a command. Extend an existing component; propose a new one only when none can hold the content.

An idea is adopted in one of two ways:

**A corrected fact.** The present text is wrong, proven by a run or an official source.

**A task the present text fails.** Write `prompt.md`, `rubric.md`, and `setup.sh` in `distillery/tests/fixtures/value/<component>/<task>/` for the mistake the idea prevents; the first question of the rubric asks for exactly that mistake. Do not use the wording of the idea, and invent names and data: this repository is public. Then ask whether the mistake happens at all:

```bash
python3 distillery/scripts/distiller.py value-check <component> --task <task> --arms none,now --runs 3
```

The numbers before each reason answer the rubric's questions (0 bad, 1 partly, 2 good). If the first number is 2 in all runs with the present text, reject the idea and delete the task: the agent does it already. Most ideas should end here, after about a minute each. Otherwise change the text in the working tree, one idea at a time per component, and compare:

```bash
python3 distillery/scripts/distiller.py value-check <component> --task <task> --against HEAD
```

Keep the change only if the result against HEAD is `helps`; otherwise undo it and delete the task. A single task shows differences of about 1.5 points and more; for a smaller one add `--runs 8`. Keep at most five tasks per component: a new one replaces the one on which the arms differ least. For a command that needs GitHub, a browser, or other services, reproduce the failing step instead and quote the run.

**The text does not grow for free.** Name what leaves for the new text: the rule it replaces, repeats, or outranks. A `SKILL.md` may get longer only with a `helps` result.

When a source contradicts our text, show both sides and prove which is right.

## Phase 4: Present findings

```
| # | Type | Target | Finding | Source | Proof | Leaves for it | Impact |
|---|------|--------|---------|--------|-------|---------------|--------|
| 1 | IMPROVE | ia-debugging (skill) | [specific rule] | gstack | task missing-cent: 6.0 → 9.0 | [removed sentence] | HIGH |
| 2 | FACT | ia-git-worktree (skill) | [wrong → right] | superpowers | [command and output] | wrong sentence | MEDIUM |
```

Sort by impact and show the top 30, then the number below the cut. Below the table, list the ideas that failed the proof in one line each, and state minutes, tokens, and how many ideas were tried.

## Phase 5: Apply approved changes

Ask: "Which items should I apply? (all / pick by number / skip)" Without approval, undo the working-tree changes. Unless the user says "apply all", show each edit for review before the next.

1. Before borrowing text word for word, run `python3 distillery/scripts/distiller.py scan-injection --strict <source-file>`. With a HIGH or MEDIUM finding, use your own words instead.
2. Check skills against the compliance checklist in `CLAUDE.md`.
3. Run `python3 distillery/scripts/distiller.py fact-check` and repair what it finds.
4. Run `bash scripts/update-metadata.sh` if components were added or removed.

Then append one entry to `$SYNC_LOG` under the `## Log` marker. Every idea that was tried lands in exactly one list with a one-line reason; rejection reasons are what the next run needs most.

```markdown
## [YYYY-MM-DD] sync | Scope: <full | skill-name | repo-name>

Run context: <repos scanned or focus>; <ideas tried, adopted, cost>

### Applied
- `<component>`: <what changed> (impact: H|M|L) -- <source>; <task and scores, or proof>; left: <removed text>

### Rejected
- `<component>`: <proposed change> -- <"the agent does it already: <task>", or other reason>

### Deferred
- `<component>`: <proposed change> -- <reason + revisit condition>

### Scanned SHAs
- whetstone <full HEAD SHA the plugin was compared against>
- `<repo>` <full HEAD SHA> (scanned | unchanged-rechecked | unchanged-skipped | retired-unchanged)
```

Propose a rejection reason that will apply again as a feedback-memory entry and link it instead of repeating it.

Finish with: "Changes applied. Run `/audit-plugin [modified components]` next?"

## Constraints

- Never delete existing content, create a component, or change files outside the plugin and its task fixtures without asking
- Every repo gets its pass; only the proven exceptions of Phase 2 get less
