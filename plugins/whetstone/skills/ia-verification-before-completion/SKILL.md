---
name: ia-verification-before-completion
class: discipline
description: >-
  Checks that a completion claim rests on a run of the real entry point, not on
  a green exit code. Use before claiming "done", "fixed", or "tests pass",
  before a commit, push, or handoff, and for requests to change something
  everywhere.
---

# Verification before completion

Say only what a run after the last change has shown.

## Procedure

1. **Before the first run**, look at `git status` and at what the tests connect to. Leave the user's unfinished work alone: do not commit, stash, or revert it. A suite that could reach a database or service that is not disposable does not run; ask ([how to check](./references/proof-integrity.md#pre-verification-check)).
2. **Run what the user runs.** Use the original command, endpoint, or built artifact, not only the unit test beside the change. Check that it loads the code you changed and not a committed build, an installed copy, or a cache.
3. **Read the counts, not the exit code.** A suite that ran nothing, or skipped everything, can be green too. If the project's own test command proves nothing, tell the user.
4. **"Everywhere" means a search after the change**: other spellings, configuration, scripts, CI, documentation, and ignored or untracked files. Name what lies outside the repository.
5. **A failure that was there before** counts as such only after it also fails without your change. Report it with its cause. Do not change a test, an expected output, or a limit to get green, and do not use `--no-verify`.
6. **Report** in a few sentences: what works now, how it was checked, what was not checked, and what the user must do. No checklist and no empty sections.

Use the checks the project declares. Do not add tools or configuration only to verify. Check a subagent's claim against the diff and a run of your own.

## Read when it applies

- Upgrades, migrations, stricter parsing: [proof-integrity.md](./references/proof-integrity.md).
- What proves a certain kind of change; rebases; old reviews: [change-strategies.md](./references/change-strategies.md).
- A clean run without the user's unrelated edits: [isolated-verification.md](./references/isolated-verification.md).
- A result that looks empty, too clean, or comes from the wrong binary: [verification-oracles.md](./references/verification-oracles.md).
- Callbacks, retries, state left behind: [system-wide-test-check.md](./references/system-wide-test-check.md).
- Benchmarks: [performance-measurement.md](./references/performance-measurement.md).
