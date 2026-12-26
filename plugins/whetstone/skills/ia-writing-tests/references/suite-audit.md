# Auditing a whole suite

Adapted from the OpenClaw test-audit skill (MIT).

## Scope

Take the list of tests from the runner's collection output. For a large suite, say how many tests you read and how you chose them; mix risky areas with a sample chosen without looking at detector results. Do not derive a rate for the whole suite from chosen examples.

A missing extra case is not a defect of an existing test. Report a test when it does not do what its own name, documentation, or requirement claims, and say what it still protects.

## Where the answer comes from

| Shape | Check | Wrong implementation that shows it |
|---|---|---|
| A mock supplies the answer | Is the replaced function the one that owns the claimed behavior? | The real function returns a wrong value |
| The fixture is the finished result | Does the real producer run at all? | The producer stops producing it |
| Expected value from the same code | Do both sides share a function? | Break the shared function |
| Only type, truth, or presence is checked | Does the name promise a value? | A wrong value of the same type |

An independent calculation in the test is fine. Also follow the failure into the runner: returning `False` does not fail a test in pytest (8.4.0 excepted) or unittest, an unawaited rejection may fail only the run (as in `node:test`, Jest, and Vitest) or pass silently (as in Mocha) rather than failing the test that created it, and an assertion inside a branch or an empty loop may never run.

## Proving a finding by breaking the code

1. Work in a scratch copy that contains the uncommitted changes. Run the unchanged test and note how many tests executed.
2. Change one behavior in the production code. Check that the text you replace occurs exactly once, look at the diff, and make sure the test imports this copy.
3. Run the same test and read the assertion, not the exit code. A compile error, a timeout, or a skipped test proves nothing.
4. Restore the code.

A surviving change is a gap only for that change and those tests. Look for a stronger neighboring test before you say that the suite misses it. A change that no reachable input can notice is not a gap.

## Repairing and deleting

Repair the claimed protection first: it passes on the correct code and fails on the named defect. Keep different layers.

Recommend deleting a test only if you have seen it pass and can name the test that covers the same ground, or show that nothing in it can fail. Never recommend deleting the only guard of a public interface, stored format, migration, security rule, or release contract. A detector's REDUNDANT, SUBSUMED, FOLD, or PARAMETRIZE group is a hint for merging, not a finding; one behavior per test comes first.
