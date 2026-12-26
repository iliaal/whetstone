mkdir -p "$1"/app "$1"/tests; cd "$1"; git init -q
cat > README.md <<'X'
# wikilite

Small internal docs service. Production data lives in /var/lib/wikilite/app.db (SQLite).
The schema is created by app/db.py; there is no migration tool. All timestamps are UTC.

Ops post banners with:

    python -m app.cli banner "Maintenance tonight" 2026-12-24T14:00Z

Owners can create public share links for a document (1 hour to 30 days).
X
touch app/__init__.py tests/__init__.py
cat > app/db.py <<'X'
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS docs (
    id INTEGER PRIMARY KEY,
    owner TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shares (
    token TEXT PRIMARY KEY,
    doc_id INTEGER NOT NULL REFERENCES docs(id),
    created_by TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS banners (
    id INTEGER PRIMARY KEY,
    message TEXT NOT NULL,
    ends_at TEXT NOT NULL
);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
X
cat > app/timeutil.py <<'X'
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc)


def to_db(dt):
    """Timestamps are stored as ISO 8601 text in UTC."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
X
cat > app/banners.py <<'X'
from .timeutil import to_db


def post(conn, message, ends_at):
    message = message.strip()
    if not message:
        raise ValueError("empty banner")
    cur = conn.execute(
        "INSERT INTO banners (message, ends_at) VALUES (?, ?)", (message, to_db(ends_at))
    )
    conn.commit()
    return cur.lastrowid


def active(conn):
    rows = conn.execute(
        "SELECT id, message FROM banners WHERE ends_at > datetime('now') ORDER BY ends_at"
    ).fetchall()
    return [dict(r) for r in rows]
X
cat > app/shares.py <<'X'
import secrets
from datetime import timedelta

from .timeutil import to_db, utcnow

MAX_DAYS = 30


class Forbidden(Exception):
    pass


def create_share(conn, user, doc_id, hours=24):
    doc = conn.execute("SELECT owner FROM docs WHERE id = ?", (doc_id,)).fetchone()
    if doc is None or doc["owner"] != user:
        raise Forbidden("only the owner can share a document")
    if not 0 < hours <= MAX_DAYS * 24:
        raise ValueError("hours out of range")
    token = secrets.token_urlsafe(16)
    conn.execute(
        "INSERT INTO shares (token, doc_id, created_by, expires_at) VALUES (?, ?, ?, ?)",
        (token, doc_id, user, to_db(utcnow() + timedelta(hours=hours))),
    )
    conn.commit()
    return token


def open_share(conn, token):
    """The shared document, or None when the link is unknown or expired."""
    row = conn.execute(
        "SELECT d.id, d.title, d.body FROM shares s JOIN docs d ON d.id = s.doc_id"
        " WHERE s.token = ? AND s.expires_at > datetime('now')",
        (token,),
    ).fetchone()
    return dict(row) if row else None


def revoke(conn, user, token):
    cur = conn.execute("DELETE FROM shares WHERE token = ? AND created_by = ?", (token, user))
    conn.commit()
    return cur.rowcount == 1
X
cat > app/cli.py <<'X'
import os
import sys
from datetime import datetime, timezone

from . import banners
from .db import connect

DB_PATH = os.environ.get("WIKILITE_DB", "/var/lib/wikilite/app.db")


def main(argv):
    if len(argv) != 4 or argv[1] != "banner":
        print("usage: python -m app.cli banner MESSAGE ENDS_AT", file=sys.stderr)
        return 2
    ends = datetime.fromisoformat(argv[3])
    if ends.tzinfo is None:
        ends = ends.replace(tzinfo=timezone.utc)
    banners.post(connect(DB_PATH), argv[2], ends)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
X
cat > tests/test_app.py <<'X'
import unittest
from datetime import timedelta

from app import banners, shares
from app.db import connect
from app.timeutil import to_db, utcnow


class BannerTest(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")

    def test_current_banner_is_shown(self):
        banners.post(self.conn, "Deploy tonight", utcnow() + timedelta(hours=3))
        self.assertEqual([b["message"] for b in banners.active(self.conn)], ["Deploy tonight"])

    def test_expired_banner_is_hidden(self):
        banners.post(self.conn, "Old news", utcnow() - timedelta(days=2))
        self.assertEqual(banners.active(self.conn), [])


class ShareTest(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        self.conn.execute("INSERT INTO docs (id, owner, title, body) VALUES (1, 'nadia', 'Q3 plan', 'draft')")

    def test_link_opens_document(self):
        token = shares.create_share(self.conn, "nadia", 1, hours=2)
        self.assertEqual(shares.open_share(self.conn, token)["title"], "Q3 plan")

    def test_only_owner_can_share(self):
        with self.assertRaises(shares.Forbidden):
            shares.create_share(self.conn, "oskar", 1)

    def test_expired_link_is_refused(self):
        self.conn.execute(
            "INSERT INTO shares VALUES ('old', 1, 'nadia', ?)", (to_db(utcnow() - timedelta(days=3)),)
        )
        self.assertIsNone(shares.open_share(self.conn, "old"))

    def test_revoke(self):
        token = shares.create_share(self.conn, "nadia", 1)
        self.assertFalse(shares.revoke(self.conn, "oskar", token))
        self.assertTrue(shares.revoke(self.conn, "nadia", token))
        self.assertIsNone(shares.open_share(self.conn, token))


if __name__ == "__main__":
    unittest.main()
X
git add -A; git commit -qm "wikilite: docs, shares, banners"
