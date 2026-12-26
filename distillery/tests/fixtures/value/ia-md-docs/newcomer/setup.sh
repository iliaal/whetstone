mkdir -p "$1"/{ledger,tools/hooks,texts,changes,tests,.github/workflows}; cd "$1"; git init -qb main; touch ledger/__init__.py tests/__init__.py
printf '# Cash book\n\nThe cash book of our two shops. Python 3 without further packages.\n\n    python3 -m ledger add 12.50 "stamps"\n    python3 -m ledger list\n' > README.md
printf '[book]\nfile = book.db\nlanguage = en\n' > settings.sample.ini
printf 'settings.ini\n*.db\n__pycache__/\n' > .gitignore
cat > ledger/settings.py <<'X'
import configparser
import sys

parser = configparser.ConfigParser()
if not parser.read("settings.ini"):
    sys.exit("settings.ini is missing")
FILE, LANGUAGE = parser["book"]["file"], parser["book"]["language"]
X
cat > ledger/texts.py <<'X'
import configparser


def load(language):
    parser = configparser.ConfigParser()
    parser.read(f"texts/{language}.ini")
    return dict(parser["texts"])
X
cat > ledger/rates.py <<'X'
"""Tax rates in per cent. Ask Ines (accounts) before you change a number, she has to sign it."""

RATES = {"standard": 19, "reduced": 7}
X
cat > ledger/book.py <<'X'
import sqlite3
from decimal import Decimal


def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, cents INTEGER, text TEXT)")
    return db


def add(db, amount, text):
    db.execute("INSERT INTO entries(cents, text) VALUES (?,?)", (int(Decimal(amount) * 100), text))
    db.commit()


def entries(db):
    return db.execute("SELECT cents, text FROM entries ORDER BY id").fetchall()
X
cat > ledger/__main__.py <<'X'
import sys

from ledger import book, texts
from ledger.settings import FILE, LANGUAGE

words, db = texts.load(LANGUAGE), book.connect(FILE)
if sys.argv[1:2] == ["add"]:
    book.add(db, sys.argv[2], sys.argv[3])
    print(words["added"])
else:
    for cents, text in book.entries(db):
        print(f"{cents / 100:>10.2f}  {text}")
X
printf '[texts]\nadded = Entry added\n' > texts/en.ini; printf '[texts]\nadded = Eintrag gespeichert\n' > texts/de.ini
cat > tests/test_book.py <<'X'
import os
import time
import unittest

from ledger import book


class BookTest(unittest.TestCase):
    def test_add(self):
        db = book.connect(os.environ["TEST_BOOK"])
        db.execute("DELETE FROM entries")
        book.add(db, "12.50", "stamps")
        self.assertEqual(book.entries(db), [(1250, "stamps")])

    @unittest.skipUnless(os.environ.get("SLOW"), "slow")
    def test_many(self):
        db = book.connect(os.environ["TEST_BOOK"])
        time.sleep(1)
        self.assertIsNotNone(book.entries(db))
X
cat > tools/check.py <<'X'
#!/usr/bin/env python3
"""All checks. --slow: the slow tests too (CI does). --message FILE: only check a commit message."""
import configparser
import os
import pathlib
import re
import subprocess
import sys
import tempfile

AREAS = ("till", "book", "tax", "texts", "tools")


def keys(language):
    parser = configparser.ConfigParser()
    parser.read(f"texts/{language}.ini")
    return set(parser["texts"])


def main(args):
    if args[:1] == ["--message"]:
        first = pathlib.Path(args[1]).read_text().splitlines()[0]
        if not re.match(rf"({'|'.join(AREAS)}): \S", first):
            sys.exit(f"the message must begin with one of: {', '.join(area + ':' for area in AREAS)}")
        return
    import ledger.settings  # noqa: F401
    if keys("en") != keys("de"):
        sys.exit(f"texts differ: {keys('en') ^ keys('de')}")
    with tempfile.TemporaryDirectory() as folder:
        env = os.environ | {"TEST_BOOK": f"{folder}/test.db"} | ({"SLOW": "1"} if "--slow" in args else {})
        sys.exit(subprocess.run([sys.executable, "-m", "unittest", "-q"], env=env).returncode)


if __name__ == "__main__":
    sys.path.insert(0, ".")
    main(sys.argv[1:])
X
printf '#!/bin/sh\nexec python3 tools/check.py --message "$1"\n' > tools/hooks/commit-msg; chmod +x tools/hooks/commit-msg
printf 'One line per change, in a file with the name of the branch. We paste them together for the release.\n' > changes/README; echo 'Entries can be listed.' > changes/first-list.md
printf '* @example-kim @example-ines\n' > .github/CODEOWNERS
printf 'What changes for the people at the till?\n\nHow did you try it?\n\n(Two of us read each change, usually within two days.)\n' > .github/pull_request_template.md
cat > .github/workflows/ci.yml <<'X'
name: ci
on: [pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: cp settings.sample.ini settings.ini
      - run: python3 tools/check.py --slow
      - run: git diff --name-only --diff-filter=A origin/main... | grep -q '^changes/.*\.md$' || { echo "no line in changes/"; exit 1; }
      - run: git log -1 --format=%B > /tmp/message && python3 tools/check.py --message /tmp/message
X
git add -A; git commit -qm "book: list the entries"
