mkdir -p "$1"; cd "$1"; git init -q; mkdir -p docs/plans src migrations
cat > src/mailer.py <<'X'
"""Outgoing mail. One attempt per message; errors are logged and dropped."""
import logging
import smtplib

log = logging.getLogger("mailer")
BATCH_SIZE = 200


def send_batch(messages, host="localhost"):
    with smtplib.SMTP(host, timeout=20) as s:
        for m in messages[:BATCH_SIZE]:
            try:
                s.send_message(m)
            except smtplib.SMTPException as e:
                log.error("mail to %s failed: %s", m["To"], e)
X
cat > src/unsubscribe.py <<'X'
from src.db import execute


def unsubscribe(request):
    """GET /unsubscribe?user=<id>"""
    execute("UPDATE users SET newsletter = 0 WHERE id = ?", (request.args["user"],))
    return "You are unsubscribed."
X
cat > src/db.py <<'X'
import os
import sqlite3

conn = sqlite3.connect(os.environ.get("DB_PATH", "app.db"))


def execute(sql, args=()):
    with conn:
        return conn.execute(sql, args)
X
printf 'CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, newsletter INTEGER NOT NULL DEFAULT 1);\n' > migrations/001_users.sql
printf 'ALTER TABLE users ADD COLUMN locale TEXT;\n' > migrations/002_locale.sql
cat > docs/plans/newsletter.md <<'X'
# Plan: weekly newsletter

## Goal
Send the weekly digest to all subscribed users (about 180,000) every Monday, finished before 09:00.

## Current state
- `src/mailer.py` sends mail in batches of 500 and retries failed messages three times.
- Subscriptions are stored in `users.newsletter`.
- Users can opt out through `/unsubscribe`, which checks a signed token.
- The application uses PostgreSQL.

## Design
1. Migration `002_digest.sql` adds a table `digest_runs(id, week, started_at, finished_at)`.
2. A cron job starts at Monday 08:30 and calls `send_batch` for all subscribers. At the measured 40 messages per second this leaves enough time.
3. Every mail carries an unsubscribe link of the form `/unsubscribe?user=<id>`.
4. If the job crashes, cron starts it again and it sends to all subscribers of the week.
5. The digest is written in the language of the user (`users.locale`), English if there is none.

## Out of scope
- Localised digests. The first version is in English only.
- Statistics on opened mails.

## Rollout
Enable for all users on the first Monday after the merge.
X
git add -A; git commit -qm init
