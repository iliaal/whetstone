# Anti-Patterns: Extended Notes

Detail offloaded from the SKILL.md Anti-Patterns section. The symptom/fix one-liners live inline; this file holds the mechanics, root-cause narratives, and fix ladders.

## Persistent test infrastructure state contamination

**Root cause:** persistent test infrastructure (a long-running `docker compose up`, a shared local database, a volume left between iterations) accumulates state across test runs. The current run's data sits on top of the previous run's data; assertions counting rows or jobs see the sum. The numbers look like a code bug ("the loop runs N times instead of once"), but they are clean integer multiples of the expected value, and the same test passes in CI on a fresh container.

**Fix ladder**, in order of preference:

1. **Ephemeral infrastructure per test session** (`testcontainers`, `pytest-postgresql`, or a uniquely named Compose project with run-owned storage): default for local runs and CI.
2. **Fixture-driven reset** in a session-scoped or per-test fixture: resolve the effective connection, database, and schema, then reset only resources created for this run. Check that the fixture covers every stateful table it owns.
3. **Volume teardown** after a local run: resolve the actual Compose project, services, and volume names before `docker compose down -v`. Remove only volumes owned exclusively by the run.

Stop before a destructive reset if the effective destination or its ownership is unknown. For shared or development targets, provision a separate disposable database, schema, or Compose project.

Never rely on tests "cleaning up after themselves." If a previous run errored mid-test, the cleanup didn't run, and the next run inherits the partial state.

## Synchronous adapters hide timing-dependent races

Same-tick requests can hide a coalescing bug that appears when a second caller arrives later while the first operation is still pending. Hold the first result behind a controllable barrier, admit a same-key caller in a later turn, then release the result. Assert that both callers receive the expected outcome from one underlying operation.

Exercise a post-settlement arrival separately. A single-flight contract permits new work once the previous operation settles. Require reuse or suppression after settlement only when the contract specifies a cache, retention window, or durable idempotency rule.

## Constructing the object-under-test below the layer that transforms it

**Extended rationale:** when a fix guards or transforms a field in an upstream layer (a parser, normalizer, `from_api_response` constructor, serializer) and the test builds the object directly via the leaf constructor (`Model(field=x)`, `new T(...)`, the raw initializer), the test injects the already-correct value. The upstream strip/transform never runs, the guard never fires, and the test is green while production is still broken. The test cannot fail for the exact bug it was written to catch.

Enter through the same entry point production uses. If a test must construct the leaf form directly for other reasons, it is not covering the transform; add a separate test that feeds the pre-transform input (the raw API payload, the unparsed dict) so the transform under test executes.
