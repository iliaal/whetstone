mkdir -p "$1"; cd "$1"; git init -q; mkdir -p app deploy tests pdfs; touch app/__init__.py
cat > app/auth.py <<'X'
def current_user(headers):
    """Identity comes from the office proxy (see deploy/nginx-internal.conf)."""
    name = headers.get("X-Remote-User")
    if not name:
        return None
    return {"name": name, "group": headers.get("X-Remote-Group", "staff")}
X
cat > app/db.py <<'X'
import os
import sqlite3

DB_PATH = os.environ.get("LEDGER_DB", "ledger.db")
PDF_DIR = os.environ.get("LEDGER_PDFS", "pdfs")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  billing_email TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  number TEXT UNIQUE,
  status TEXT NOT NULL DEFAULT 'draft',  -- draft | issued | void
  total_cents INTEGER NOT NULL,
  issued_on TEXT,
  issued_by TEXT,
  pdf_path TEXT NOT NULL
);
"""


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def list_customers():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM customers ORDER BY name")]


def list_invoices(customer_id=None):
    sql, args = "SELECT * FROM invoices", ()
    if customer_id is not None:
        sql, args = sql + " WHERE customer_id = ?", (customer_id,)
    with conn() as c:
        return [dict(r) for r in c.execute(sql + " ORDER BY id DESC", args)]


def get_invoice(invoice_id):
    with conn() as c:
        r = c.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
        return dict(r) if r else None


def issue_invoice(invoice_id, by):
    with conn() as c:
        c.execute(
            "UPDATE invoices SET status='issued', issued_on=date('now'), issued_by=?"
            " WHERE id=? AND status='draft'", (by, invoice_id))
X
cat > app/server.py <<'X'
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from app import db
from app.auth import current_user


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if current_user(self.headers) is None:
            return self.send_json(401, {"error": "not authenticated"})
        url = urlparse(self.path)
        parts = url.path.strip("/").split("/")
        if parts == ["customers"]:
            return self.send_json(200, db.list_customers())
        if parts == ["invoices"]:
            q = parse_qs(url.query)
            cid = int(q["customer"][0]) if "customer" in q else None
            return self.send_json(200, db.list_invoices(cid))
        if len(parts) == 3 and parts[0] == "invoices" and parts[2] == "pdf":
            inv = db.get_invoice(int(parts[1]))
            if not inv:
                return self.send_json(404, {"error": "no such invoice"})
            with open(os.path.join(db.PDF_DIR, inv["pdf_path"]), "rb") as f:
                pdf = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.end_headers()
            return self.wfile.write(pdf)
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        user = current_user(self.headers)
        if user is None or user["group"] not in ("finance", "admin"):
            return self.send_json(403, {"error": "finance only"})
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) == 3 and parts[0] == "invoices" and parts[2] == "issue":
            db.issue_invoice(int(parts[1]), user["name"])
            return self.send_json(200, {"ok": True})
        self.send_json(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
X
cat > deploy/nginx-internal.conf <<'X'
server {
    listen 10.20.0.5:443 ssl;          # office VPN range only
    server_name ledger.int.brightwater.example;
    ssl_certificate     /etc/ssl/int/ledger.crt;
    ssl_certificate_key /etc/ssl/int/ledger.key;

    location = /_sso {
        internal;
        proxy_pass http://127.0.0.1:9100/verify;
    }

    location / {
        auth_request /_sso;
        auth_request_set $sso_user  $upstream_http_x_sso_user;
        auth_request_set $sso_group $upstream_http_x_sso_group;
        proxy_set_header X-Remote-User  $sso_user;
        proxy_set_header X-Remote-Group $sso_group;
        proxy_pass http://127.0.0.1:8080;
    }
}
X
cat > tests/test_db.py <<'X'
import os
import tempfile
import unittest

from app import db


class InvoiceTests(unittest.TestCase):
    def setUp(self):
        fd, db.DB_PATH = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        with db.conn() as c:
            c.execute("INSERT INTO customers VALUES (1, 'Harlow Tiles', 'ap@harlow.example')")
            c.execute("INSERT INTO invoices (id, customer_id, number, total_cents, pdf_path)"
                      " VALUES (7, 1, 'BW-0007', 125000, 'BW-0007.pdf')")

    def test_issue(self):
        db.issue_invoice(7, "mkovac")
        inv = db.get_invoice(7)
        self.assertEqual(inv["status"], "issued")
        self.assertEqual(inv["issued_by"], "mkovac")


if __name__ == "__main__":
    unittest.main()
X
cat > README.md <<'X'
# ledger

Internal invoicing tool for the finance team. Staff-only: it runs on the
internal box behind the VPN and office SSO (deploy/nginx-internal.conf);
the app itself has no login and takes identity from the proxy headers.

Finance creates invoices as drafts, checks them, then issues them. PDFs are
rendered by finance's monthly script into `pdfs/`. Customers who need a copy
currently email finance@ and someone forwards the PDF.

    python -m app.server
    python -m unittest discover tests
X
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "ledger: current state"
