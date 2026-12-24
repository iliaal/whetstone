---
name: ia-writing-tests
class: discipline
description: >-
  Tests that fail when the behavior in their name breaks, for any language or
  framework. Use when writing tests, adding coverage, or fixing weak tests, and
  when auditing whether existing tests or a green CI catch a regression:
  mocked-away subjects, circular assertions, tests that never run.
---

# Writing and auditing tests

One question decides both: **which plausible wrong implementation would still pass?** If you can name one that matters, the test is not finished.

## Inputs that hide a bug

| The test claims | It proves little when | Use |
|---|---|---|
| Sorts, picks the smallest | the input is already in that order | shuffled input, and a tie |
| Filters | every rejected row fails two filters | one row per filter that fails only that one |
| Rejects a bad value | the value breaks two rules | a valid control, and one that breaks a single rule |
| Nothing is written, sent, or leaked | that path never runs | cause the forbidden effect once and see the test fail |
| All results are valid | the list can be empty | check the number of results first |
| Finds a record by key | there is only one record | a second record with a colliding part of the key |
| Retries, limits | only one side of the limit is tried | the last allowed and the first refused case |

The expected value comes from the requirement or from a calculation by hand, not from the code under test.

## Writing

Follow the neighboring tests and use the command that CI uses. For a bug fix, see the test fail for the reported reason before you fix the code. Use real objects, temporary files, and a disposable database; replace only what lies outside the program. A failing test is not repaired by changing its expected value or regenerating a snapshot, unless the requirement changed.

If tests are all you were asked for and one exposes a defect, report it and leave the code alone.

## Auditing

Read-only unless asked. Per test, say what stays green and which wrong implementation shows it, with `file:line`. For a doubtful or important case, break the code in a scratch copy and run the test there; say which findings you ran and which you only read.

Do not report these as weak: a mock of something outside the program, a spy where the call itself is the contract, a test that a documented input does not throw, exact bytes where the format is the contract.

Collected, executed, and blocking a merge are three separate questions. Read the CI configuration for each: skipped files, a job that may fail, a pattern that misses a directory.

## Read when it applies

- A test that passes for the wrong reason: [oracle-smells.md](./references/oracle-smells.md), and in shell or CI wrappers [false-pass-oracle-traps.md](./references/false-pass-oracle-traps.md).
- Containers, sandboxes, crash recovery, leaking Git or environment settings: [isolation-and-sandbox-traps.md](./references/isolation-and-sandbox-traps.md).
- Output that must match another implementation, or a mechanical refactoring: [generated-corpus-techniques.md](./references/generated-corpus-techniques.md).
- Timing, races, fixtures, API contracts between two programs: [test-design.md](./references/test-design.md).
- Auditing a whole suite: [suite-audit.md](./references/suite-audit.md) for scope, mutation runs, and deleting tests, [stacks.md](./references/stacks.md) for commands per language, [detectors.md](./references/detectors.md) for the bundled scripts.
