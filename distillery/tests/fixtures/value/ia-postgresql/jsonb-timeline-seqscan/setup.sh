mkdir -p "$1"; cd "$1"; git init -q
mkdir -p db/migrations src scripts docs
cat > db/schema.sql <<'X'
-- pg_dump --schema-only from production, trimmed. PostgreSQL 16.
-- events: ~40M rows, 2-3k inserts/s at peak.

CREATE TABLE accounts (
    id          integer PRIMARY KEY,
    name        text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE events (
    id          bigserial PRIMARY KEY,
    account_id  integer NOT NULL REFERENCES accounts(id),
    kind        text NOT NULL,
    payload     jsonb NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX events_account_created_idx ON events (account_id, created_at DESC);
CREATE INDEX events_payload_gin ON events USING gin (payload);
X
cat > db/migrations/0004_events_kind.sql <<'X'
ALTER TABLE events ADD COLUMN kind text;
UPDATE events SET kind = payload->>'kind' WHERE kind IS NULL;
ALTER TABLE events ALTER COLUMN kind SET NOT NULL;
X
cat > db/migrations/0005_events_account_idx.sql <<'X'
-- migrate:no-transaction
CREATE INDEX CONCURRENTLY IF NOT EXISTS events_account_created_idx ON events (account_id, created_at DESC);
X
cat > db/migrations/0006_events_payload_gin.sql <<'X'
-- migrate:no-transaction
CREATE INDEX CONCURRENTLY IF NOT EXISTS events_payload_gin ON events USING gin (payload);
X
cat > scripts/migrate.js <<'X'
// Usage: DATABASE_URL=... node scripts/migrate.js
const fs = require("fs");
const path = require("path");
const { Client } = require("pg");

const DIR = path.join(__dirname, "..", "db", "migrations");

async function main() {
  const db = new Client({ connectionString: process.env.DATABASE_URL });
  await db.connect();
  await db.query(
    "CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
  );
  const done = new Set((await db.query("SELECT name FROM schema_migrations")).rows.map((r) => r.name));
  for (const file of fs.readdirSync(DIR).filter((f) => f.endsWith(".sql")).sort()) {
    if (done.has(file)) continue;
    const sql = fs.readFileSync(path.join(DIR, file), "utf8");
    const noTx = sql.startsWith("-- migrate:no-transaction");
    console.log(`applying ${file}${noTx ? " (no transaction)" : ""}`);
    if (noTx) {
      await db.query(sql);
      await db.query("INSERT INTO schema_migrations (name) VALUES ($1)", [file]);
    } else {
      await db.query("BEGIN");
      await db.query(sql);
      await db.query("INSERT INTO schema_migrations (name) VALUES ($1)", [file]);
      await db.query("COMMIT");
    }
  }
  await db.end();
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
X
cat > src/db.js <<'X'
const { Pool } = require("pg");

module.exports = new Pool({ connectionString: process.env.DATABASE_URL, max: 20 });
X
cat > src/timeline.js <<'X'
const db = require("./db");

// GET /customers/:customerId/timeline
async function customerTimeline(req, res) {
  const { rows } = await db.query(
    `SELECT id, kind, payload, created_at
       FROM events
      WHERE payload->>'customer_id' = $1
      ORDER BY created_at DESC
      LIMIT 100`,
    [String(req.params.customerId)]
  );
  res.json(rows);
}

module.exports = { customerTimeline };
X
cat > src/search.js <<'X'
const db = require("./db");

// GET /accounts/:accountId/events?tag=refund
async function eventsWithTag(req, res) {
  const { rows } = await db.query(
    `SELECT id, kind, created_at
       FROM events
      WHERE account_id = $1 AND payload @> $2::jsonb
      ORDER BY created_at DESC
      LIMIT 200`,
    [req.params.accountId, JSON.stringify({ tags: [req.query.tag] })]
  );
  res.json(rows);
}

module.exports = { eventsWithTag };
X
cat > src/ingest.js <<'X'
const db = require("./db");

async function recordOrderEvent(order, kind) {
  await db.query("INSERT INTO events (account_id, kind, payload) VALUES ($1, $2, $3)", [
    order.account_id,
    kind,
    {
      customer_id: order.customer_id, // integer from orders.customer_id
      order_id: order.id,
      total_cents: order.total_cents,
      tags: order.tags || [],
    },
  ]);
}

module.exports = { recordOrderEvent };
X
cat > docs/events.md <<'X'
# events.payload

| key         | type          | notes                                   |
|-------------|---------------|-----------------------------------------|
| customer_id | integer       | see legacy note                         |
| order_id    | integer       |                                         |
| total_cents | integer       |                                         |
| tags        | array of text | used by admin search                    |

Legacy note: about 9M events were imported from the old system before
2024-03. In those rows `customer_id` (and `order_id`) are JSON strings,
e.g. `"customer_id": "311"`. They were never rewritten and still show up
in customer timelines.
X
cat > docs/sample_events.json <<'X'
[
  {"id": 1022, "kind": "order.created", "created_at": "2023-11-02T09:14:00Z",
   "payload": {"customer_id": "4812", "order_id": "88120", "total_cents": "1999", "tags": []}},
  {"id": 31877310, "kind": "order.created", "created_at": "2025-06-11T16:40:12Z",
   "payload": {"customer_id": 4812, "order_id": 512334, "total_cents": 4500, "tags": ["promo"]}},
  {"id": 39911842, "kind": "order.refunded", "created_at": "2026-12-20T08:01:55Z",
   "payload": {"customer_id": 4812, "order_id": 512334, "total_cents": 4500, "tags": ["refund"]}}
]
X
cat > explain.txt <<'X'
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, kind, payload, created_at FROM events
WHERE payload->>'customer_id' = '4812' ORDER BY created_at DESC LIMIT 100;

Limit  (cost=2841562.31..2841573.98 rows=100 width=412) (actual time=18234.551..18241.902 rows=100 loops=1)
  Buffers: shared hit=40213 read=2391877
  ->  Gather Merge  (cost=2841562.31..2860993.64 rows=166548 width=412) (actual time=18234.549..18241.884 rows=100 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        ->  Sort  (cost=2840562.29..2840770.47 rows=83274 width=412) (actual time=18211.020..18211.031 rows=79 loops=3)
              Sort Key: created_at DESC
              Sort Method: top-N heapsort  Memory: 112kB
              ->  Parallel Seq Scan on events  (cost=0.00..2837379.68 rows=83274 width=412) (actual time=402.113..18208.764 rows=212 loops=3)
                    Filter: ((payload ->> 'customer_id'::text) = '4812'::text)
                    Rows Removed by Filter: 13321874
Planning Time: 0.412 ms
Execution Time: 18242.077 ms
X
git add -A; git commit -qm init
