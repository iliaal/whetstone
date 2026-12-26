mkdir -p "$1"/{studio,tests}; cd "$1"; git init -q; touch studio/__init__.py tests/__init__.py
cat > README.md <<'X'
# Studio

A small web application (Python, SQLite). `python3 -m unittest` runs the tests.
`python3 -m studio.nightly` runs at 03:00. We deploy each merge to main at once.
X
cat > studio/schema.sql <<'X'
PRAGMA foreign_keys = ON;
CREATE TABLE accounts(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, plan TEXT NOT NULL DEFAULT 'free');
CREATE TABLE projects(
  id INTEGER PRIMARY KEY,
  owner INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE,
  slug TEXT NOT NULL,
  title TEXT NOT NULL,
  share_token TEXT UNIQUE
);
CREATE UNIQUE INDEX project_address ON projects(owner, slug);
CREATE TABLE comments(id INTEGER PRIMARY KEY, project INTEGER NOT NULL REFERENCES projects ON DELETE CASCADE, author TEXT, text TEXT);
X
cat > studio/projects.py <<'X'
import re

from studio import quota


class NameTaken(Exception):
    pass


def create(db, owner, title):
    quota.check(db, owner)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if db.execute("SELECT 1 FROM projects WHERE owner=? AND slug=?", (owner, slug)).fetchone():
        raise NameTaken(slug)
    return db.execute("INSERT INTO projects(owner, slug, title) VALUES (?,?,?)", (owner, slug, title)).lastrowid


def listing(db, owner):
    return db.execute("SELECT id, slug, title FROM projects WHERE owner=? ORDER BY title", (owner,)).fetchall()


def delete(db, owner, project):
    """Files are removed by the nightly sweep."""
    db.execute("DELETE FROM projects WHERE id=? AND owner=?", (project, owner))
X
cat > studio/quota.py <<'X'
LIMIT = {"free": 3, "pro": 500}


class QuotaReached(Exception):
    pass


def check(db, owner):
    plan = db.execute("SELECT plan FROM accounts WHERE id=?", (owner,)).fetchone()[0]
    count = db.execute("SELECT COUNT(*) FROM projects WHERE owner=?", (owner,)).fetchone()[0]
    if count >= LIMIT[plan]:
        raise QuotaReached(plan)
X
cat > studio/share.py <<'X'
"""Public pages, without a login."""


def page(db, token):
    row = db.execute("SELECT id, title FROM projects WHERE share_token=?", (token,)).fetchone()
    if row is None:
        return 404, ""
    comments = db.execute("SELECT author, text FROM comments WHERE project=?", (row[0],)).fetchall()
    return 200, row[1] + "\n" + "\n".join(f"{author}: {text}" for author, text in comments)
X
cat > studio/files.py <<'X'
import pathlib
import shutil


def folder(root, project):
    return pathlib.Path(root, str(project))


def sweep(db, root):
    """Delete the folders of projects that are gone."""
    from studio.projects import listing

    alive = {str(row[0]) for (owner,) in db.execute("SELECT id FROM accounts").fetchall() for row in listing(db, owner)}
    for path in pathlib.Path(root).iterdir():
        if path.name not in alive:
            shutil.rmtree(path)
X
cat > studio/account.py <<'X'
def delete_account(db, owner):
    """Privacy law: everything of this person is gone when this returns (files by the next morning)."""
    db.execute("DELETE FROM accounts WHERE id=?", (owner,))
X
cat > studio/export.py <<'X'
import json


def export(db, owner):
    """All data of an account, for the download."""
    ids = [row[0] for row in db.execute("SELECT id FROM projects WHERE owner=?", (owner,))]
    marks = ",".join("?" * len(ids))
    comments = db.execute(f"SELECT project, author, text FROM comments WHERE project IN ({marks})", ids).fetchall()
    return json.dumps({"projects": ids, "comments": comments})
X
cat > studio/nightly.py <<'X'
import sqlite3
import sys

from studio.files import sweep

if __name__ == "__main__":
    sweep(sqlite3.connect(sys.argv[1]), sys.argv[2])
X
cat > tests/test_projects.py <<'X'
import pathlib
import sqlite3
import unittest

from studio import projects


class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(pathlib.Path("studio/schema.sql").read_text())
        self.db.execute("INSERT INTO accounts(email) VALUES ('ann@example.com')")

    def test_delete(self):
        number = projects.create(self.db, 1, "My Film")
        projects.delete(self.db, 1, number)
        self.assertEqual(projects.listing(self.db, 1), [])
X
git add -A; git commit -qm "Studio"
