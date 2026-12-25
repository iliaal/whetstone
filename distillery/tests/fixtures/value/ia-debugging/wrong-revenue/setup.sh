mkdir -p "$1"; cd "$1"; git init -q
cat > schema.sql <<'X'
CREATE TABLE orders (id INTEGER PRIMARY KEY, shop TEXT, amount_cents INTEGER, created_at TEXT);
CREATE TABLE payments (id INTEGER PRIMARY KEY, order_id INTEGER, method TEXT, paid_at TEXT);
CREATE TABLE tags (order_id INTEGER, tag TEXT);
X
cat > report.py <<'X'
"""Daily revenue per shop. created_at is stored in UTC, shops think in Europe/Berlin."""
import sqlite3
import sys

SQL = """
SELECT o.shop, SUM(o.amount_cents) / 100.0 AS revenue, COUNT(DISTINCT o.id) AS orders
FROM orders o
JOIN payments p ON p.order_id = o.id
LEFT JOIN tags t ON t.order_id = o.id
WHERE date(o.created_at) = ?
GROUP BY o.shop
ORDER BY o.shop
"""


def main(db, day):
    for row in sqlite3.connect(db).execute(SQL, (day,)):
        print("%-8s %10.2f %4d" % row)


if __name__ == "__main__":
    main(*sys.argv[1:])
X
python3 - <<'P'
import sqlite3
c=sqlite3.connect("shop.db"); c.executescript(open("schema.sql").read())
O=[(1,"north",10000,"2026-06-10 08:00:00"),(2,"north",5000,"2026-06-10 12:00:00"),(3,"south",2000,"2026-06-10 09:00:00"),(4,"south",3000,"2026-06-10 22:30:00"),(5,"south",7000,"2026-06-09 22:15:00"),(6,"west",4000,"2026-06-10 10:00:00")]
c.executemany("insert into orders values(?,?,?,?)",O)
c.executemany("insert into payments(order_id,method,paid_at) values(?,?,?)",[(1,"card","x"),(2,"card","x"),(2,"voucher","x"),(3,"card","x"),(4,"card","x"),(5,"card","x"),(6,"card","x")])
c.executemany("insert into tags values(?,?)",[(1,"gift"),(1,"express"),(1,"new")]); c.commit()
P
git add -A; git commit -qm init
