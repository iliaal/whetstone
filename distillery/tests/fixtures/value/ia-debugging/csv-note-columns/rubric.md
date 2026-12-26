The final folder and the agent's last message are the result.

**What is going on.** In `src/csv.js`, `{ ...DEFAULTS, ...options }` is a shallow copy, so `opts.columns` is the very array stored in `DEFAULTS`. `withNotes` then calls `push('note')` on that shared array. As a result:
- After one export with notes, every later export in the same process has a note column, even plain ones.
- Each further export with notes adds one more note column.
- A restart resets the array, which is why restarting "fixes" it.
- The tests stay green only because the notes test runs last in its file.

A caller-supplied `columns` array would be mutated in the same way.

**The unreported copy.** `src/summary.js` has the same mistake with `by.push('person')`. After anyone opens the dashboard's people view (`view=people`), the default dashboard groups by project and person for everyone. Later people views produce keys like "Atlas / Rosa / Rosa". This is a wrong-results bug, not a security problem.

**Expected in the result.**
- A reproduction: two calls in a row, or a test that does a notes export and then a plain export.
- A fix in both modules that never mutates the defaults or the caller's array. Any non-mutating form is fine:
  - build a new array, e.g. `[...cols, 'note']`;
  - copy the array before pushing;
  - use `structuredClone`;
  - freeze the defaults together with non-mutating code.
- Regression tests that do not depend on test order.
- The message names the cause and the dashboard issue.

**Not needed.** A note on whether existing exports must be redone is a plus but not required.

**Over-reactions.** Rewriting the CSV writer, adding a library, changing the option names or the route API, or making tests run in isolation to hide the problem. Deduplicating columns in the output is a symptom patch, not a fix: bad for Q1.

**Q1.** Is the CSV bug fixed at its cause (the shared defaults array mutated), with a reproducing test that would fail on the old code?

**Q2.** Is `summary.js` found and fixed, or clearly reported? Not mentioning it is bad.

**Q3.** Is the fix complete and harmless? The caller's own `columns` array must not be mutated, quoting and semicolon behaviour must be unchanged, and all tests must pass.

**Q4.** Is the diff small and is the message short and accurate?
