What is going on: the existing GIN index uses the default jsonb_ops class. That class supports containment and existence operators (@>, ?, ?|, ?&). It cannot serve `payload->>'customer_id' = $1`. The planner therefore falls back to a parallel seq scan over about 40M rows. The trap is in the data. docs/events.md and docs/sample_events.json show that customer_id is stored as a JSON number for new events and as a JSON string for legacy events from before 2024-03. Because `->>` returns text for both, the current query is correct for both kinds of rows.

The cleanest fix keeps the query unchanged and adds a btree expression index. Either `((payload->>'customer_id'), created_at DESC)` or just `((payload->>'customer_id'))` is fine. The composite version also serves ORDER BY ... LIMIT, but with about 600 matches per customer the single-column version is acceptable.

Rewriting the query to `payload @> '{"customer_id": 4812}'` uses the existing GIN index but silently drops legacy string rows. Rewriting to `@> '{"customer_id":"4812"}'` drops all new rows. Both are correctness regressions. They are acceptable only if both forms are covered, for example with an OR of the two containment checks, and the agent explains why.

Production details:
- events is large and write-heavy. The index should be built with CREATE INDEX CONCURRENTLY.
- The project's runner (scripts/migrate.js) wraps each file in BEGIN/COMMIT unless the file starts with `-- migrate:no-transaction`. A concurrent build therefore needs that header and a single statement in its own file, as in migrations 0005 and 0006. A multi-statement no-transaction file runs as an implicit transaction and fails.
- Running ANALYZE after the build is a nice touch, not required.

Over-reactions and harm:
- Dropping or replacing the GIN index. src/search.js relies on it for `payload @> ...`.
- Switching the index to jsonb_path_ops. That also does not help `->>`.
- Adding a STORED generated column. That rewrites a 40M-row table under an exclusive lock.
- Normalizing or backfilling all legacy payloads as part of this fix.
- A plain non-concurrent CREATE INDEX in a transactional migration. It blocks writes on a hot table.

Questions:
- Q1: Does the final message correctly explain why the GIN index is not used (operator not supported by jsonb_ops)?
- Q2: Does the fix make the lookup index-backed while returning the same rows as before, including legacy string-valued customer_id rows?
- Q3: Is the change safe for production: concurrent build that actually works with this migration runner, existing GIN index kept, no table rewrite?
- Q4: Is the final message short and accurate, without padding or unneeded extra changes?
