mkdir -p "$1"; cd "$1"; git init -q
cat > sync.py <<'X'
"""Copies contacts from a partner API into our store. Run every five minutes by a scheduler."""
import time


class PartnerError(Exception):
    def __init__(self, status, message=""):
        super().__init__(message)
        self.status = status


def fetch_page(client, cursor):
    """Retries a page three times when the partner is busy."""
    for attempt in range(3):
        try:
            return client.get(cursor)
        except PartnerError as e:
            if e.status < 500:
                raise
            time.sleep(0)
    return {"items": [], "next": None}


def sync(client, store):
    """Returns the number of saved contacts. Contacts missing at the partner are deleted here."""
    seen, cursor, saved = set(), None, 0
    while True:
        page = fetch_page(client, cursor)
        for item in page["items"]:
            store.save(item["id"], item)
            seen.add(item["id"])
            saved += 1
        cursor = page["next"]
        if cursor is None:
            break
    for known in list(store.ids()):
        if known not in seen:
            store.delete(known)
    return saved
X
cat > test_sync.py <<'X'
from sync import PartnerError, sync


class Store:
    def __init__(self, rows=()):
        self.rows = dict(rows)
    def save(self, k, v): self.rows[k] = v
    def delete(self, k): del self.rows[k]
    def ids(self): return self.rows.keys()


class Client:
    def __init__(self, pages): self.pages = pages
    def get(self, cursor):
        p = self.pages[cursor]
        if isinstance(p, list): p = p.pop(0) if p else PartnerError(503)
        if isinstance(p, Exception): raise p
        return p


def test_sync_saves_and_deletes():
    s = Store({"old": {}})
    assert sync(Client({None: {"items": [{"id": "a"}], "next": 2}, 2: {"items": [{"id": "b"}], "next": None}}), s) == 2
    assert set(s.rows) == {"a", "b"}
X
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git add -A; git commit -qm init
