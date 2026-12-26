mkdir -p "$1"/{db/migrations,docs}; cd "$1"; git init -q
cat > docs/migrations.md <<'X'
# Migrations

- Files: `db/migrations/NNNN_name.up.sql` and `NNNN_name.down.sql`. A file that is in main is never edited.
- Each file is one transaction. An UPDATE or DELETE of more than 50,000 rows must not be in one:
  write `CALL run_batched(sql, size)` (0003), which commits after each batch. `sql` must contain
  `LIMIT $1` and touch no row twice. A file with it starts with `-- no-transaction`.
- `parcels` has 14 million rows, `scans` 200 million.
X
cat > docs/scanner.md <<'X'
# Scanner app

Version 4 of the app (all depots) sends the state as text with `POST /scans`, and the API
stores it in `scans.state`. States of version 4: `loaded`, `delivered`, `returned`, `missing`.
The next version comes in May.
X
cat > db/migrations/0003_run_batched.up.sql <<'X'
-- Repeats a statement until it changes no more rows, and commits after each round.
CREATE PROCEDURE run_batched(statement text, size int) LANGUAGE plpgsql AS $$
DECLARE
  n bigint;
BEGIN
  LOOP
    EXECUTE statement USING size;
    GET DIAGNOSTICS n = ROW_COUNT;
    COMMIT;
    EXIT WHEN n = 0;
  END LOOP;
END $$;
X
echo 'DROP PROCEDURE run_batched(text, int);' > db/migrations/0003_run_batched.down.sql
cat > db/migrations/0005_parcels.up.sql <<'X'
CREATE TABLE parcels (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id bigint NOT NULL,
  tracking text NOT NULL,
  state text NOT NULL DEFAULT 'loaded',
  changed_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT parcels_state CHECK (state IN ('loaded', 'delivered', 'returned', 'missing', 'lost', 'refunded'))
);
CREATE TABLE scans (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  parcel_id bigint NOT NULL REFERENCES parcels,
  state text NOT NULL,
  scanned_at timestamptz NOT NULL DEFAULT now()
);
X
printf 'DROP TABLE scans;\nDROP TABLE parcels;\n' > db/migrations/0005_parcels.down.sql
cat > db/migrations/0007_scan_event.up.sql <<'X'
CREATE FUNCTION scan_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE parcels SET state = NEW.state, changed_at = NEW.scanned_at
  WHERE id = NEW.parcel_id AND state NOT IN ('delivered', 'refunded');
  RETURN NEW;
END $$;
CREATE TRIGGER scan_event AFTER INSERT ON scans FOR EACH ROW EXECUTE FUNCTION scan_event();
X
printf 'DROP TRIGGER scan_event ON scans;\nDROP FUNCTION scan_event();\n' > db/migrations/0007_scan_event.down.sql
cat > db/migrations/0009_cases.up.sql <<'X'
-- A customer gets one case per tracking number. Relabelled parcels have two rows with one number.
CREATE UNIQUE INDEX parcels_one_case ON parcels (customer_id, tracking) WHERE state = 'lost';
CREATE INDEX parcels_open ON parcels (changed_at) WHERE state IN ('missing', 'lost');
CREATE VIEW open_cases AS
  SELECT id, customer_id, tracking, state, changed_at FROM parcels WHERE state IN ('missing', 'lost');
X
printf 'DROP VIEW open_cases;\nDROP INDEX parcels_open;\nDROP INDEX parcels_one_case;\n' > db/migrations/0009_cases.down.sql
git add -A; git commit -qm "Parcels"
