mkdir -p "$1"; cd "$1"; git init -q; mkdir -p feed tests; touch feed/__init__.py
cat > feed/store.py <<'X'
import sqlite3


def open_store(path=":memory:"):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS item (url TEXT PRIMARY KEY, title TEXT, seen INTEGER)")
    return c


def upsert(c, items, now):
    """Insert new items; known ones get their title updated. Returns the number of new items."""
    new = 0
    for it in items:
        cur = c.execute("UPDATE item SET title = ?, seen = ? WHERE url = ?", (it["title"], now, it["url"]))
        if cur.rowcount == 0:
            c.execute("INSERT INTO item VALUES (?, ?, ?)", (it["url"], it["title"], now))
            new += 1
    return new


def prune(c, before):
    """Delete items not seen since `before`; returns how many."""
    return c.execute("DELETE FROM item WHERE seen < ?", (before,)).rowcount
X
cat > feed/sync.py <<'X'
from feed import store


def sync(conn, client, now, keep=30):
    """Fetch every page, store the items, drop those that vanished more than `keep` days ago."""
    page, new = 1, 0
    while page:
        data = client.page(page)
        new += store.upsert(conn, data["items"], now)
        page = data.get("next")
    store.prune(conn, now - keep)
    return new
X
cat > tests/test_sync.py <<'X'
from unittest.mock import MagicMock, patch

from feed.sync import sync


def test_sync_returns_count():
    client = MagicMock()
    client.page.side_effect = [{"items": [1, 2], "next": 2}, {"items": [3]}]
    with patch("feed.sync.store") as store:
        store.upsert.side_effect = [2, 1]
        assert sync(MagicMock(), client, now=100) == 3
        store.prune.assert_called_once()
X
git add -A; git commit -qm init
