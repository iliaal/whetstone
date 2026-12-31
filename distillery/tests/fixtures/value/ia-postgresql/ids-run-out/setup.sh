mkdir -p "$1/migration"; cd "$1"; git init -q
cat > README.md <<'X'
# events

- Postgres 16.4, one primary, 1.92 billion rows in `events` (610 GB with indexes), 3 million new ones a day.
- `event_notes` has 40 million rows.
- The app (PHP) inserts and reads all day and night; statements are cancelled after 5 seconds.
  It names its columns, never `SELECT *`, and takes ids as 64-bit numbers already.
- `warehouse` is another Postgres 16 that subscribes to the publication `analytics`.
- Files in `migration/` are run by hand with `psql -f`, in the order of their numbers.
- `schema.sql` is a dump of the schema.
X
cat > schema.sql <<'X'
CREATE TABLE events (
  id serial PRIMARY KEY,
  account_id int NOT NULL,
  kind text NOT NULL,
  payload jsonb NOT NULL DEFAULT '{}',
  happened_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX events_account ON events (account_id, id DESC);

CREATE TABLE event_notes (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event_id int NOT NULL REFERENCES events (id) ON DELETE CASCADE,
  note text NOT NULL
);
CREATE INDEX event_notes_event ON event_notes (event_id);

CREATE VIEW daily_events AS
  SELECT happened_at::date AS day, kind, count(*) AS events, max(id) AS last_id
  FROM events GROUP BY 1, 2;

CREATE FUNCTION event_of(int) RETURNS events LANGUAGE sql STABLE AS 'SELECT * FROM events WHERE id = $1';

CREATE PUBLICATION analytics FOR TABLE events, event_notes;
X
touch migration/.gitkeep
git add -A; git commit -qm "Schema"
