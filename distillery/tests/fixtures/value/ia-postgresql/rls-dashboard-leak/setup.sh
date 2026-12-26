mkdir -p "$1"; cd "$1"; git init -q
mkdir -p db/migrations app
cat > docker-compose.yml <<'X'
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: billing
      POSTGRES_PASSWORD: devpass
  pgbouncer:
    image: local/pgbouncer:1.23
    environment:
      DB_HOST: db
      DB_NAME: billing
      POOL_MODE: transaction
      DEFAULT_POOL_SIZE: "20"
  api:
    build: .
    environment:
      DATABASE_URL: postgresql://app_rw:devpass@pgbouncer:6432/billing
      MIGRATIONS_DATABASE_URL: postgresql://app_owner:devpass@db:5432/billing
X
cat > README.md <<'X'
# billing-api

Migrations in db/migrations are applied in order as `app_owner`
(MIGRATIONS_DATABASE_URL). Applied migrations must not be edited; add a new file.

The API connects as `app_rw` through pgbouncer (DATABASE_URL). Tenant isolation
is done with row level security: every request sets `app.tenant_id`.
X
cat > db/migrations/001_roles.sql <<'X'
CREATE ROLE app_owner LOGIN PASSWORD 'devpass';
CREATE ROLE app_rw LOGIN PASSWORD 'devpass';
GRANT CREATE, USAGE ON SCHEMA public TO app_owner;
GRANT USAGE ON SCHEMA public TO app_rw;
ALTER DEFAULT PRIVILEGES FOR ROLE app_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_rw;
X
cat > db/migrations/002_invoices.sql <<'X'
CREATE TABLE tenants (
    id    uuid PRIMARY KEY,
    name  text NOT NULL
);

CREATE TABLE customers (
    id         bigserial PRIMARY KEY,
    tenant_id  uuid NOT NULL REFERENCES tenants(id),
    name       text NOT NULL,
    email      text
);

CREATE TABLE invoices (
    id           bigserial PRIMARY KEY,
    tenant_id    uuid NOT NULL REFERENCES tenants(id),
    customer_id  bigint NOT NULL REFERENCES customers(id),
    number       text NOT NULL,
    status       text NOT NULL DEFAULT 'draft',
    total_cents  bigint NOT NULL,
    issued_at    timestamptz,
    due_on       date
);

CREATE TABLE invoice_lines (
    id           bigserial PRIMARY KEY,
    tenant_id    uuid NOT NULL REFERENCES tenants(id),
    invoice_id   bigint NOT NULL REFERENCES invoices(id),
    description  text NOT NULL,
    amount_cents bigint NOT NULL
);

CREATE INDEX ON customers (tenant_id);
CREATE INDEX ON invoices (tenant_id, issued_at DESC);
CREATE INDEX ON invoice_lines (invoice_id);

ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoice_lines ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON customers
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
CREATE POLICY tenant_isolation ON invoices
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
CREATE POLICY tenant_isolation ON invoice_lines
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
X
cat > db/migrations/003_dashboard.sql <<'X'
CREATE VIEW overdue_invoices AS
SELECT i.id,
       i.tenant_id,
       i.number,
       c.name AS customer_name,
       i.total_cents,
       i.due_on,
       current_date - i.due_on AS days_overdue
  FROM invoices i
  JOIN customers c ON c.id = i.customer_id
 WHERE i.status = 'open'
   AND i.due_on < current_date;

GRANT SELECT ON overdue_invoices TO app_rw;
X
cat > app/db.py <<'X'
import os
from contextlib import contextmanager

from psycopg_pool import ConnectionPool

# prepare_threshold=None: pgbouncer can't track prepared statements
pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    min_size=2,
    max_size=20,
    kwargs={"autocommit": True, "prepare_threshold": None},
)


@contextmanager
def tenant_conn(tenant_id):
    with pool.connection() as conn:
        conn.execute("SELECT set_config('app.tenant_id', %s, false)", (str(tenant_id),))
        yield conn
X
cat > app/dashboard.py <<'X'
from app.db import tenant_conn


def dashboard(tenant_id):
    with tenant_conn(tenant_id) as conn:
        overdue = conn.execute(
            "SELECT id, number, customer_name, total_cents, days_overdue"
            "  FROM overdue_invoices ORDER BY days_overdue DESC LIMIT 10"
        ).fetchall()
        recent = conn.execute(
            "SELECT id, number, status, total_cents, issued_at"
            "  FROM invoices ORDER BY issued_at DESC NULLS LAST LIMIT 20"
        ).fetchall()
    return {"overdue": overdue, "recent": recent}
X
cat > app/invoices.py <<'X'
from app.db import tenant_conn


def get_invoice(tenant_id, invoice_id):
    with tenant_conn(tenant_id) as conn:
        inv = conn.execute(
            "SELECT id, number, status, total_cents, issued_at, due_on FROM invoices WHERE id = %s",
            (invoice_id,),
        ).fetchone()
        if inv is None:
            return None
        lines = conn.execute(
            "SELECT description, amount_cents FROM invoice_lines WHERE invoice_id = %s ORDER BY id",
            (invoice_id,),
        ).fetchall()
    return {"invoice": inv, "lines": lines}
X
git add -A; git commit -qm init
