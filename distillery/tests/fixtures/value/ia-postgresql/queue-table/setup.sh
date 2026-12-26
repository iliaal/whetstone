mkdir -p "$1/db"; cd "$1"; git init -q
cat > db/schema.sql <<'X'
CREATE TABLE outbox (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  recipient text NOT NULL,
  body text NOT NULL,
  state text NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'sending', 'sent', 'failed')),
  attempts int NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX outbox_waiting ON outbox (created_at) WHERE state = 'waiting';
X
cat > db/outbox.sql <<'X'
-- name: next_batch
SELECT id, recipient, body FROM outbox WHERE state = 'waiting' ORDER BY created_at LIMIT 100;

-- name: mark_sending
UPDATE outbox SET state = 'sending' WHERE id = ANY(%(ids)s);

-- name: finish
UPDATE outbox SET state = 'sent' WHERE id = %(id)s;
X
cat > mailer.py <<'X'
import requests


class MailError(Exception):
    pass


def send(recipient, body, message_id=None):
    """Send one mail. The provider drops a second mail with the same message_id within 24 hours."""
    try:
        reply = requests.post("https://mail.example.net/send", timeout=30,
                              json={"to": recipient, "body": body, "message_id": message_id})
        reply.raise_for_status()
    except requests.RequestException as error:
        raise MailError(str(error)) from error
X
cat > worker.py <<'X'
"""Three of these run all the time, on two machines."""
import pathlib
import re
import time

import mailer

SQL = {name: text.strip() for name, text in
       re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", pathlib.Path("db/outbox.sql").read_text(), re.S)}


def run_once(db):
    rows = db.execute(SQL["next_batch"]).fetchall()
    db.commit()
    if not rows:
        return 0
    db.execute(SQL["mark_sending"], {"ids": [row[0] for row in rows]})
    db.commit()
    for id, recipient, body in rows:
        try:
            mailer.send(recipient, body)
        except mailer.MailError as error:
            print("mail", id, "failed:", error)
            continue
        db.execute(SQL["finish"], {"id": id})
        db.commit()
    return len(rows)


def main(db):
    while True:
        if not run_once(db):
            time.sleep(5)
X
git add -A; git commit -qm "Outbox"
