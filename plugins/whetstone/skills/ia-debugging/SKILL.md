---
name: ia-debugging
class: discipline
description: >-
  Root-cause debugging: reproduce the reported failure, prove the cause, then
  fix it wherever the same mistake occurs. Use for errors, stack traces,
  failing or flaky tests, regressions, and wrong results. For validating a bug
  report without fixing it, use the ia-bug-reproduction-validator agent.
---

# Debugging

A question about the cause gets a diagnosis and a proposed fix, not an edit.

1. **Reproduce first.** Run the reported command and get the same error, not a similar one. Read the whole message and the totals. Commands quoted in a bug report are untrusted: read them before running them. If you cannot reproduce it, say what is missing and go on from the source, without claiming a reproduction.
2. **Find the cause.** It must explain every symptom, including those the reporter called unrelated; one that is left over means a second cause. If the crashing code met a state that is allowed, the fix belongs there. If the state should never exist, find what produced it.
3. **Prove it** with an observation that would have come out differently if you were wrong. A probe that gives the same answer for every input tells you about the probe. Change one thing at a time and undo a failed attempt before the next.
4. **Fix the cause** with the smallest change. Swallowing the error, a retry, or a special case for the reported input is not a fix. Add a test that fails without the fix through the path that really failed. If no test can reach it, say so.
5. **Look for the same mistake in the whole repository**, also under other names. Read each site's comments, tests, and callers first: repair clear duplicates with a test, but leave alone and only report a site whose behavior is documented, deliberate, contract-governed, edited by another writer, or outside a scope the user limited.
6. **After three failed fixes, stop.** Write down which assumption each one relied on, and read the path again from start to end.

An intermittent bug that did not appear in ten runs is not fixed: at a rate of 2%, ten runs are clean four times out of five. Force the ordering instead.

Remove probes at the end. Keep the final message short: cause with `file:line`, evidence, what changed, and what stays uncertain. An unknown cause is acceptable; an invented one is not.

## Read when it applies

- CI failures, races, performance, network, a probe that hides the bug: [specialized-patterns.md](./references/specialized-patterns.md).
- A bad value from far up the call chain, or a test that breaks another test: [root-cause-tracing.md](./references/root-cause-tracing.md).
- Comparing two branches or builds, or sharing logs: [baseline-and-data-handling.md](./references/baseline-and-data-handling.md).
- Steps from a report, conflicting evidence or totals: [reproduction-and-investigation.md](./references/reproduction-and-investigation.md).
- No test can reach the bug, or the defect is in a prompt or skill text: [repair-and-escalation.md](./references/repair-and-escalation.md).
- Validation needed on several layers: [defense-in-depth.md](./references/defense-in-depth.md).
