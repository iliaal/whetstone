# Test design: fixtures, timing, contracts

## Fixtures

- **Go in where production goes in.** If a parser or normalizer upstream was fixed, a test that builds the finished object with its constructor never runs the fix. Feed the raw input.
- **Every setup step needs a counterpart in production.** A seeder or factory default that nothing in production provides hides the first-request failure.
- **Containers.** A change inside a container type needs a case whose keys, size, or contents force the other internal representation; sequential keys and short strings take the packed or inline one.
- **Captured responses.** Replace credentials and tokens before saving, keep related fields consistent, recompute checksums, and note which coverage is lost.
- **State left by an earlier run.** If counts are too high locally and right on a fresh database, use a disposable database per run. A clean multiple alone does not prove leftovers: a join that fans out gives one too. Reset or delete only what this run created, and stop if you cannot tell.

## Actions on records with a kind and a state

When an owner action settles a pending record (approvals, holds, invitations), list every kind and action, and derive the resulting row from what the kind means. A test of another kind through the same function does not cover the cell; one destructive path shared by several kinds is the usual defect.

## Replacing dependencies

Cut at the adapter the project owns: the payment client, not `fetch`. When the adapter is the subject, run its real serialization against a loopback server or a transport interceptor and check path, query, headers, and body, with reserved characters such as `+/=` in cursors. A fake returns the complete structure of the real one, generated from its schema where there is one.

## Two programs, one contract

If client and server are tested separately, both suites can be green and incompatible, because each checks itself against its own types. Validate the provider's serialized response against the shared schema and generate the consumer's fixtures from the same schema.

## Time and races

- Wait for a condition with a deadline, not for a duration. The condition must not be able to match while the producer is still writing.
- Test a delay policy through an injected clock: the requested delay, its cap, and the order. For complexity, count calls; do not compare times.
- **Reproduce a race with a hook between the check and the act** that lets the second actor in. Starting threads from a barrier aligns only their start, so an unguarded check-then-act depends on timing (often failing rarely or never on narrow windows) instead of reproducing deterministically. With the guard removed, the test must fail every time.
- For merged requests, hold the first result, let a second caller with the same key arrive later, then release. Test a call after completion separately.
- If tests pass alone and fail together, keep the failing order and bisect the predecessors together with the victim in one process.
- A flaky test is a defect in the test or in the code. Do not retry it to green.

## Failures

For code that catches, substitutes, or rolls back, check the state afterwards and the signal an operator would see. When every item of a batch fails, the summary must say "unavailable", not 0% or 100%.

## No test can reach the defect

Say so, name what is missing, and report what you checked instead. Effort or a deadline is not such a reason. For a race, try the hook above first.
