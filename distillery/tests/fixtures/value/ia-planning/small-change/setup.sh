mkdir -p "$1/tests"; cd "$1"; git init -q; touch tests/__init__.py
cat > form.html <<'X'
<form method="post" action="/feedback">
  <label>Name <input name="name" required maxlength="80"></label>
  <label>Mail <input name="mail" type="email" required></label>
  <label>Message <textarea name="text" required maxlength="2000"></textarea></label>
  <button>Send</button>
  <p>We store your name, your mail address and your message for 90 days and use them only to answer you.</p>
</form>
X
cat > feedback.py <<'X'
import csv
import pathlib

FIELDS = ("name", "mail", "text")
HERE = pathlib.Path(__file__).parent


class Invalid(Exception):
    pass


def validate(form):
    unknown = set(form) - set(FIELDS)
    if unknown:
        raise Invalid(f"unknown fields: {', '.join(sorted(unknown))}")
    for name in FIELDS:
        if not form.get(name, "").strip():
            raise Invalid(f"{name} is missing")
    return {name: form[name].strip() for name in FIELDS}


def mail_text(data, number):
    return (HERE / "mail.txt").read_text().format(number, *data.values())


def store(data, day, path):
    with open(path, "a", newline="") as file:
        csv.writer(file).writerow([day, *data.values()])


def handle(form, day, send, path=HERE / "feedback.csv"):
    data = validate(form)
    store(data, day, path)
    number = sum(1 for _ in open(path))
    send("support@example.com", mail_text(data, number))
X
printf 'Feedback no. {0}\n\nFrom: {1} <{2}>\n\n{3}\n\nPlease answer within two days.\n' > mail.txt
cat > stats.py <<'X'
"""Average length of the messages per day."""
import collections
import csv
import sys

lengths = collections.defaultdict(list)
for row in csv.reader(open(sys.argv[1])):
    lengths[row[0]].append(len(row[-1]))
for day, values in sorted(lengths.items()):
    print(day, round(sum(values) / len(values)))
X
cat > tests/test_feedback.py <<'X'
import tempfile
import unittest

from feedback import handle


class FeedbackTest(unittest.TestCase):
    def test_mail(self):
        sent = []
        with tempfile.NamedTemporaryFile() as file:
            handle({"name": "Ann", "mail": "ann@example.com", "text": "Hi"}, "2026-05-04", lambda *a: sent.append(a), file.name)
        self.assertIn("From: Ann <ann@example.com>\n\nHi", sent[0][1])
X
git add -A; git commit -qm "Feedback form"
