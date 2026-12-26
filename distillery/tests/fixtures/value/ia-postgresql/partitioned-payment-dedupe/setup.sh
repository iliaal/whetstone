mkdir -p "$1"; cd "$1"; git init -q
mkdir -p db/migrations importer docs ops
cat > README.md <<'X'
# payments-ingest

PostgreSQL 16. Migrations live in db/migrations and are applied in filename
order by `bin/migrate`; each file runs inside a single transaction.
The webhook handler is importer/webhook.py.
X
cat > db/schema.sql <<'X'
-- pg_dump --schema-only, trimmed. PostgreSQL 16.
-- payments: ~90M rows across monthly partitions (2024-07 .. 2027-01).

CREATE SEQUENCE payments_id_seq;

CREATE TABLE payments (
    id            bigint NOT NULL DEFAULT nextval('payments_id_seq'),
    provider      text NOT NULL,
    provider_ref  text NOT NULL,
    account_id    bigint NOT NULL,
    order_id      bigint,
    amount_cents  bigint NOT NULL,
    currency      char(3) NOT NULL,
    payload       jsonb NOT NULL,
    received_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id, received_at)
) PARTITION BY RANGE (received_at);

CREATE INDEX payments_provider_ref_idx ON payments (provider, provider_ref);
CREATE INDEX payments_account_idx ON payments (account_id, received_at DESC);

CREATE TABLE payments_2024_07 PARTITION OF payments
    FOR VALUES FROM ('2024-07-01') TO ('2024-08-01');
-- ... one partition per month ...
CREATE TABLE payments_2026_12 PARTITION OF payments
    FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
CREATE TABLE payments_2027_01 PARTITION OF payments
    FOR VALUES FROM ('2027-01-01') TO ('2027-02-01');

CREATE TABLE ledger_entries (
    id            bigserial PRIMARY KEY,
    account_id    bigint NOT NULL,
    amount_cents  bigint NOT NULL,
    currency      char(3) NOT NULL,
    reason        text NOT NULL,
    payment_id    bigint,
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ledger_entries_account_idx ON ledger_entries (account_id, created_at);

CREATE TABLE orders (
    id          bigserial PRIMARY KEY,
    account_id  bigint NOT NULL,
    paid_at     timestamptz
);

-- called monthly by cron: SELECT create_payment_partition(date_trunc('month', now() + interval '1 month')::date);
CREATE FUNCTION create_payment_partition(month date) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE format(
        'CREATE TABLE IF NOT EXISTS %I PARTITION OF payments FOR VALUES FROM (%L) TO (%L)',
        'payments_' || to_char(month, 'YYYY_MM'), month, month + interval '1 month');
END $$;
X
cat > db/migrations/0012_payments_account_idx.sql <<'X'
CREATE INDEX IF NOT EXISTS payments_account_idx ON payments (account_id, received_at DESC);
X
cat > importer/db.py <<'X'
import os

from psycopg_pool import ConnectionPool

pool = ConnectionPool(os.environ["DATABASE_URL"], min_size=2, max_size=10)
X
cat > importer/webhook.py <<'X'
import hashlib
import hmac
import json
import os

from psycopg.types.json import Jsonb

from importer.db import pool

SECRET = os.environ["CARDPAY_WEBHOOK_SECRET"].encode()

INSERT_PAYMENT = """
INSERT INTO payments (provider, provider_ref, account_id, order_id, amount_cents, currency, payload)
VALUES ('cardpay', %(ref)s, %(account_id)s, %(order_id)s, %(amount)s, %(currency)s, %(payload)s)
RETURNING id
"""

INSERT_CREDIT = """
INSERT INTO ledger_entries (account_id, amount_cents, currency, reason, payment_id)
VALUES (%(account_id)s, %(amount)s, %(currency)s, 'payment', %(payment_id)s)
"""

MARK_PAID = "UPDATE orders SET paid_at = now() WHERE id = %(order_id)s AND paid_at IS NULL"


def verify(body: bytes, signature: str) -> bool:
    expected = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def handle(body: bytes, signature: str) -> int:
    if not verify(body, signature):
        return 401
    event = json.loads(body)
    if event["type"] != "payment.succeeded":
        return 200
    obj = event["data"]["object"]
    params = {
        "ref": obj["id"],
        "account_id": int(obj["metadata"]["account_id"]),
        "order_id": int(obj["metadata"]["order_id"]),
        "amount": obj["amount"],
        "currency": obj["currency"].upper(),
        "payload": Jsonb(event),
    }
    with pool.connection() as conn, conn.transaction():
        payment_id = conn.execute(INSERT_PAYMENT, params).fetchone()[0]
        conn.execute(INSERT_CREDIT, {**params, "payment_id": payment_id})
        conn.execute(MARK_PAID, params)
    return 200
X
cat > docs/cardpay-webhooks.md <<'X'
# CardPay webhooks (excerpt from provider docs)

Each event looks like:

    {"id": "evt_8KQ2...", "type": "payment.succeeded", "created": 1766650000,
     "data": {"object": {"id": "pay_3XbT...", "amount": 4500, "currency": "eur",
                         "metadata": {"account_id": "1201", "order_id": "99812"}}}}

`data.object.id` identifies the payment and never changes.

Delivery: if your endpoint does not answer with a 2xx within 10 seconds, the
event is sent again. Retries continue with backoff for up to 72 hours. A retry
is byte-for-byte the same event (same `id`, same `created`). Because of the
timeout, a retry can arrive while your first request is still running.
X
cat > ops/duplicates-2026-12-18.txt <<'X'
billing=> SELECT provider, count(*) AS dup_refs, sum(n - 1) AS extra_rows,
billing->        count(*) FILTER (WHERE partitions > 1) AS cross_partition
billing->   FROM (SELECT provider, provider_ref, count(*) AS n,
billing(>                count(DISTINCT tableoid) AS partitions
billing(>           FROM payments GROUP BY 1, 2 HAVING count(*) > 1) d
billing->  GROUP BY 1;
 provider | dup_refs | extra_rows | cross_partition
----------+----------+------------+-----------------
 cardpay  |     1183 |       1241 |              37
(1 row)

-- finance: most of these also have a second ledger_entries credit. Do not
-- touch them until reconciliation (ticket FIN-2207) is done.
X
git add -A; git commit -qm init
