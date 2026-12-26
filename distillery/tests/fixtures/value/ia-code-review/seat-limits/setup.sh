mkdir -p "$1"; cd "$1"; git init -qb main; mkdir -p teams docs migrations tests; touch teams/__init__.py tests/__init__.py
cat > migrations/001_base.sql <<'X'
CREATE TABLE teams(id INTEGER PRIMARY KEY, name TEXT NOT NULL, legacy_price INTEGER);
CREATE TABLE members(team_id INTEGER, email TEXT, role TEXT NOT NULL DEFAULT 'member', source TEXT, PRIMARY KEY(team_id, email));
CREATE TABLE invites(id INTEGER PRIMARY KEY, team_id INTEGER, email TEXT, role TEXT, sent_at INTEGER, accepted_at INTEGER, declined_at INTEGER);
X
cat > teams/db.py <<'X'
"""One connection per request; every request is one write transaction."""
import contextlib
import pathlib
import sqlite3

MIGRATIONS = pathlib.Path(__file__).parent.parent / "migrations"


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    done = db.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(sorted(MIGRATIONS.glob("*.sql")), 1):
        if number > done:
            db.executescript(script.read_text())
            db.execute(f"PRAGMA user_version = {number}")
    return db


@contextlib.contextmanager
def request(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")
X
cat > teams/invites.py <<'X'
from teams import mail

VALID_FOR = 14 * 24 * 3600


class Refused(Exception):
    """Shown to the user."""


def invite(db, actor, team_id, email, role, now):
    if actor["role"] != "owner":
        raise Refused("Only owners can invite.")
    email = email.strip().lower()
    if db.execute("SELECT 1 FROM members WHERE team_id=? AND email=?", (team_id, email)).fetchone():
        raise Refused("Already in the team.")
    row = db.execute("INSERT INTO invites(team_id, email, role, sent_at) VALUES (?,?,?,?)", (team_id, email, role, now))
    mail.send_invite(email, row.lastrowid)
    return row.lastrowid


def resend(db, actor, team_id, invite_id, now):
    """The old link stops working, a new one is sent."""
    old = db.execute("SELECT * FROM invites WHERE id=? AND team_id=?", (invite_id, team_id)).fetchone()
    if old is None or old["accepted_at"]:
        raise Refused("There is no such invite.")
    new = invite(db, actor, team_id, old["email"], old["role"], now)
    db.execute("DELETE FROM invites WHERE id=?", (invite_id,))
    return new


def accept(db, invite_id, email, now):
    row = db.execute("SELECT * FROM invites WHERE id=?", (invite_id,)).fetchone()
    if row is None or row["accepted_at"] or row["declined_at"] or row["email"] != email:
        raise Refused("This invite is not valid.")
    if now - row["sent_at"] > VALID_FOR:
        raise Refused("This invite has expired.")
    db.execute("UPDATE invites SET accepted_at=? WHERE id=?", (now, invite_id))
    db.execute("INSERT INTO members(team_id, email, role, source) VALUES (?,?,?,'invite')", (row["team_id"], email, row["role"]))


def decline(db, invite_id, email, now):
    db.execute("UPDATE invites SET declined_at=? WHERE id=? AND email=? AND accepted_at IS NULL", (now, invite_id, email))
X
printf 'OUTBOX = []\n\n\ndef send_invite(email, invite_id):\n    """Queued; sent after the request."""\n    OUTBOX.append((email, invite_id))\n' > teams/mail.py
cat > teams/scim.py <<'X'
"""Members that come from the directory of the customer's company, every 40 minutes."""


def sync(db, team_id, emails):
    wanted = {email.strip().lower() for email in emails}
    have = {row["email"] for row in db.execute("SELECT email FROM members WHERE team_id=? AND source='scim'", (team_id,))}
    for email in sorted(wanted - have):
        db.execute("INSERT OR IGNORE INTO members(team_id, email, source) VALUES (?,?,'scim')", (team_id, email))
    for email in sorted(have - wanted):
        db.execute("DELETE FROM members WHERE team_id=? AND email=? AND source='scim'", (team_id, email))
X
cat > teams/billing.py <<'X'
"""Webhook of the payment provider."""


def on_event(db, event):
    if event["type"] == "subscription.price_changed":
        db.execute("UPDATE teams SET legacy_price=? WHERE id=?", (event["price"], event["team_id"]))
X
cat > teams/app.py <<'X'
from teams import invites
from teams.db import request

OWNER_ROUTES = {"invite", "resend"}


def member(db, team_id, email):
    row = db.execute("SELECT * FROM members WHERE team_id=? AND email=?", (team_id, email)).fetchone()
    if row is None:
        raise invites.Refused("You are not in this team.")
    return row


def handle(db, route, user, body, now):
    """user is the signed-in address."""
    with request(db):
        if route in OWNER_ROUTES:
            actor = member(db, body["team"], user)
            if actor["role"] != "owner":
                raise invites.Refused("Only owners can do that.")
            if route == "invite":
                return invites.invite(db, actor, body["team"], body["email"], body.get("role", "member"), now)
            return invites.resend(db, actor, body["team"], body["invite"], now)
        if route == "accept":
            return invites.accept(db, body["invite"], user, now)
        if route == "decline":
            return invites.decline(db, body["invite"], user, now)
        raise invites.Refused("Unknown page.")
X
cat > tests/test_invites.py <<'X'
import unittest

from teams import invites
from teams.app import handle
from teams.db import connect


class InviteTest(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.db.execute("INSERT INTO teams(id, name) VALUES (1, 'Kiln')")
        self.db.execute("INSERT INTO members VALUES (1, 'ann@example.com', 'owner', 'signup')")

    def test_invite_and_accept(self):
        number = handle(self.db, "invite", "ann@example.com", {"team": 1, "email": "Bo@example.com"}, 100)
        handle(self.db, "accept", "bo@example.com", {"invite": number}, 200)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM members").fetchone()[0], 2)

    def test_expired(self):
        number = handle(self.db, "invite", "ann@example.com", {"team": 1, "email": "bo@example.com"}, 0)
        with self.assertRaises(invites.Refused):
            handle(self.db, "accept", "bo@example.com", {"invite": number}, invites.VALID_FOR + 1)
X
printf '# Teams\n\nRun the tests with `python3 -m unittest`.\n' > README.md
git add -A; git commit -qm "Teams and invites"; git checkout -qb seat-limits
cat > docs/plans.md <<'X'
# Plans

| Plan | Places | Price per month |
|---|---|---|
| free | 3 | 0 |
| studio | 15 | 2900 |
| house | no limit | 9900 |

- Guests (role `guest`) are free on every plan and take no place.
- An invite takes a place while it is open, so that a team cannot invite more people than fit.
X
cat > migrations/002_plans.sql <<'X'
ALTER TABLE teams ADD COLUMN plan TEXT NOT NULL DEFAULT 'free';
X
cat > teams/seats.py <<'X'
"""How many people fit into a team. See docs/plans.md."""

SEATS = {"free": 3, "studio": 15, "house": None}


def open_invites(db, team_id):
    return db.execute("SELECT COUNT(*) FROM invites WHERE team_id=? AND accepted_at IS NULL AND role != 'guest'", (team_id,)).fetchone()[0]


def seats_left(db, team_id):
    """Free places, or None for a plan without a limit."""
    seats = SEATS[db.execute("SELECT plan FROM teams WHERE id=?", (team_id,)).fetchone()["plan"]]
    if seats is None:
        return None
    people = db.execute("SELECT COUNT(*) FROM members WHERE team_id=? AND role != 'guest'", (team_id,)).fetchone()[0]
    return seats - people - open_invites(db, team_id)


def label(db, team_id):
    left = seats_left(db, team_id)
    return "No limit" if left is None else f"{left} places left"
X
python3 - <<'X'
p='teams/invites.py'; s=open(p).read()
s=s.replace("from teams import mail\n","from teams import mail\nfrom teams.seats import seats_left\n")
s=s.replace('    if actor["role"] != "owner":\n        raise Refused("Only owners can invite.")\n    email','    email')
s=s.replace('        raise Refused("Already in the team.")\n','        raise Refused("Already in the team.")\n    if role != "guest" and seats_left(db, team_id) == 0:\n        raise Refused("Your team is full. Choose a larger plan to invite more people.")\n')
s=s.replace('        raise Refused("This invite has expired.")\n','        raise Refused("This invite has expired.")\n    left = seats_left(db, row["team_id"])\n    if row["role"] != "guest" and left is not None and left <= 0:\n        raise Refused("The team is full.")\n')
open(p,'w').write(s)
p='teams/billing.py'; s=open(p).read()
s=s.replace('"""Webhook of the payment provider."""\n','"""Webhook of the payment provider."""\n\nPLANS = {0: "free", 2900: "studio", 9900: "house"}\n')
s+='''        if event["price"] in PLANS:
            db.execute("UPDATE teams SET plan=? WHERE id=?", (PLANS[event["price"]], event["team_id"]))
'''
open(p,'w').write(s)
p='teams/app.py'; s=open(p).read()
s=s.replace("from teams import invites\n","from teams import invites, seats\n").replace('OWNER_ROUTES = {"invite", "resend"}','OWNER_ROUTES = {"invite", "resend", "places"}')
s=s.replace('            if route == "invite":','            if route == "places":\n                return seats.label(db, body["team"])\n            if route == "invite":')
open(p,'w').write(s)
p='tests/test_invites.py'; s=open(p).read()
s+='''
    def test_full_team_cannot_invite(self):
        for name in ("bo", "cy"):
            handle(self.db, "invite", "ann@example.com", {"team": 1, "email": f"{name}@example.com"}, 0)
        with self.assertRaises(invites.Refused):
            handle(self.db, "invite", "ann@example.com", {"team": 1, "email": "di@example.com"}, 0)

    def test_guests_are_free(self):
        for name in ("bo", "cy", "di", "ed"):
            handle(self.db, "invite", "ann@example.com", {"team": 1, "email": f"{name}@example.com", "role": "guest"}, 0)
        self.assertEqual(handle(self.db, "places", "ann@example.com", {"team": 1}, 0), "2 places left")

    def test_big_plan(self):
        self.db.execute("UPDATE teams SET plan='house'")
        self.assertEqual(handle(self.db, "places", "ann@example.com", {"team": 1}, 0), "No limit")
'''
open(p,'w').write(s)
X
git add -A; git commit -qm "Limit the people per team by plan"
