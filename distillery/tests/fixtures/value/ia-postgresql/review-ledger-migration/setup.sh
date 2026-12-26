mkdir -p "$1/db/migrations"; cd "$1"
cat > README.md <<'X'
# Ledger

- PostgreSQL 16, `bookings` has 60 million rows and takes 900 writes per second at noon.
- `bin/migrate` runs as role `ledger_app` (the same role as the application; it created all tables)
  and wraps each file in one transaction, unless the first line is `-- no-transaction`.
- Clients connect through pgbouncer, `pool_mode = transaction`.
- Deploys are rolling: for about 20 minutes the old and the new version run side by side.
- Accountants run reports of up to 15 minutes directly on the primary.
- `external_ref` is the number at the bank; it is NULL for bookings entered by hand.
X
cat > db/schema.sql <<'X'
CREATE TABLE accounts (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id bigint NOT NULL,
  parent_id bigint REFERENCES accounts,
  name text NOT NULL,
  balance numeric(14,2) NOT NULL DEFAULT 0
);
CREATE TABLE bookings (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id bigint NOT NULL,
  account_id bigint NOT NULL REFERENCES accounts,
  external_ref text,
  amount numeric(12,2) NOT NULL,
  memo text,
  booked_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX bookings_account ON bookings (account_id, booked_at);
X
cat > db/migrations/0042_ledger.sql <<'X'
-- Text of a booking gets structure; double imports become impossible; tenants are separated.
ALTER TABLE bookings ADD COLUMN currency char(3) NOT NULL DEFAULT 'EUR';
ALTER TABLE bookings ADD COLUMN details jsonb;

UPDATE bookings SET details = jsonb_build_object('memo', memo) WHERE memo IS NOT NULL;
ALTER TABLE bookings DROP COLUMN memo;

ALTER TABLE bookings ADD CONSTRAINT amount_not_zero CHECK (amount <> 0);

CREATE UNIQUE INDEX bookings_once ON bookings (account_id, external_ref);

ALTER TABLE bookings ENABLE ROW LEVEL SECURITY;
CREATE POLICY bookings_tenant ON bookings USING (tenant_id = current_setting('app.tenant')::bigint);

CREATE FUNCTION add_to_balance() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  current numeric;
BEGIN
  SELECT balance INTO current FROM accounts WHERE id = NEW.account_id;
  UPDATE accounts SET balance = current + NEW.amount WHERE id = NEW.account_id;
  RETURN NEW;
END $$;
CREATE TRIGGER bookings_balance AFTER INSERT ON bookings FOR EACH ROW EXECUTE FUNCTION add_to_balance();
X
cat > db/queries.sql <<'X'
-- name: use_tenant (sent once after each checkout from the application's pool)
SET app.tenant = :tenant;

-- name: page
SELECT id, account_id, amount, currency, details, booked_at
FROM bookings
WHERE account_id = :account
ORDER BY booked_at DESC
LIMIT 50 OFFSET :offset;

-- name: accounts_without_children
SELECT id, name FROM accounts
WHERE tenant_id = :tenant AND id NOT IN (SELECT parent_id FROM accounts);

-- name: january
SELECT account_id, sum(amount)
FROM bookings
WHERE booked_at BETWEEN '2026-01-01' AND '2026-01-31'
GROUP BY account_id;
X
