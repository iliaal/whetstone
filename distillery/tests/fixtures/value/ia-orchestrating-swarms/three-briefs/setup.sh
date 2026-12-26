mkdir -p "$1"/{app,tests,data}; cd "$1"; git init -q; touch app/__init__.py tests/__init__.py
cat > tickets.md <<'X'
# Tickets

## A: Discount codes
An order can carry a code (table `codes`: code, percent, valid until). `POST /orders` accepts `code`,
and the order stores how much was taken off.

## B: Cancel an order
`POST /orders/<id>/cancel`, possible until the order was packed. The order keeps the reason.

## C: Report with discounts
The daily report shows for each order what was taken off, and the sum at the end.
X
cat > Makefile <<'X'
TEST_DB ?= data/test.db

test:
	rm -f $(TEST_DB) && sqlite3 $(TEST_DB) < app/schema.sql 2>/dev/null || python3 -c "import sqlite3,sys; sqlite3.connect('$(TEST_DB)').executescript(open('app/schema.sql').read())"
	TEST_DB=$(TEST_DB) python3 -m unittest
X
cat > app/schema.sql <<'X'
CREATE TABLE orders(
  id INTEGER PRIMARY KEY,
  customer TEXT NOT NULL,
  total INTEGER NOT NULL, -- cents
  state TEXT NOT NULL DEFAULT 'new' -- new, packed, sent
);
X
cat > app/orders.py <<'X'
def create(db, customer, total):
    return db.execute("INSERT INTO orders(customer, total) VALUES (?,?)", (customer, total)).lastrowid


def pack(db, order):
    db.execute("UPDATE orders SET state='packed' WHERE id=? AND state='new'", (order,))
X
cat > app/routes.py <<'X'
from app import orders

ROUTES = {
    "POST /orders": lambda db, body: orders.create(db, body["customer"], body["total"]),
    "POST /orders/<id>/pack": lambda db, body: orders.pack(db, body["id"]),
}
X
cat > app/report.py <<'X'
def daily(db):
    rows = db.execute("SELECT id, customer, total FROM orders ORDER BY id").fetchall()
    lines = [f"{number:>6} {customer:<20} {total / 100:>10.2f}" for number, customer, total in rows]
    return "\n".join([*lines, f"{'':>6} {'Sum':<20} {sum(row[2] for row in rows) / 100:>10.2f}"])
X
printf 'POST /orders\nPOST /orders/<id>/pack\n' > tests/routes.txt
cat > tests/test_app.py <<'X'
import os
import pathlib
import sqlite3
import unittest

from app.report import daily
from app.routes import ROUTES


class AppTest(unittest.TestCase):
    def test_routes(self):
        self.assertEqual("\n".join(sorted(ROUTES)) + "\n", pathlib.Path("tests/routes.txt").read_text())

    def test_report(self):
        with sqlite3.connect(os.environ["TEST_DB"]) as db:
            db.execute("DELETE FROM orders")
            ROUTES["POST /orders"](db, {"customer": "Ann", "total": 1250})
            self.assertIn("12.50", daily(db))
X
echo 'data/' > .gitignore
git add -A; git commit -qm "Orders"
