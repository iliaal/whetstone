---
name: ia-postgresql
class: language
description: >-
  PostgreSQL schema design, query optimization, indexing, and administration.
  Use when working with PostgreSQL, JSONB, partitioning, RLS, CTEs, window
  functions, or EXPLAIN ANALYZE.
---

# PostgreSQL

- **A way back needs stored ids.** Selecting rows by the new value also hits rows the migration never touched. Before a data migration, save the ids and old values of the rows it changes, and roll back from that list. Decide what happens to rows written since then, and check the restored data with the application version that will read it.
- **Old and new application versions run side by side during a rollout.** Every step must work with both. Never edit a migration that is already deployed.
- **Only `BYTEA` keeps bytes.** "Log the raw response" asks for the exact bytes. `JSONB` drops whitespace, key order, and duplicate keys, rewrites numbers such as `1e0`, and cannot hold a body that is not JSON. `TEXT` rejects a NUL byte and text in the wrong encoding. Store `BYTEA` with the content type beside it, and add a parsed `JSONB` column if queries need one.

## Read when it applies

- Table design, constraints, schema changes, backfills: [schema-and-migrations.md](./references/schema-and-migrations.md).
- Indexes, query plans, JSONB, pagination: [query-and-index-patterns.md](./references/query-and-index-patterns.md).
- A slow query no index can help, pool exhaustion, caching: [performance-patterns.md](./references/performance-patterns.md).
- Queues, advisory locks, concurrent updates: [concurrency-patterns.md](./references/concurrency-patterns.md).
- Row-level security, transactions, locks, partitioning, pooling: [security-and-operations.md](./references/security-and-operations.md).
- Tuning, vacuum, replication, backup: [operations.md](./references/operations.md).
- Full-text search: [full-text-search.md](./references/full-text-search.md).
