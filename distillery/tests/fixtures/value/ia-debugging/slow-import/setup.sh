mkdir -p "$1"/{app,tests}; cd "$1"; git init -q; touch app/__init__.py tests/__init__.py
at() { export GIT_AUTHOR_DATE="2026-12-$1" GIT_COMMITTER_DATE="2026-12-$1"; }
cat > app/importer.py <<'X'
"""python -m app.importer contacts.csv"""
import csv
import sys


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)


def load(rows):
    """Return (contacts, duplicates). An address counts once, whatever its case."""
    known = set()
    contacts, duplicates = [], set()
    for row in rows:
        address = row["email"].strip().lower()
        if address in known:
            duplicates.add(address)
            continue
        known.add(address)
        contacts.append({"email": address, "name": row["name"].strip()})
    return contacts, sorted(duplicates)


def main(path):
    contacts, duplicates = load(read(path))
    print(f"{len(contacts)} contacts, {len(duplicates)} duplicates")


if __name__ == "__main__":
    main(sys.argv[1])
X
cat > app/newsletter.py <<'X'
"""Who gets the newsletter."""


def recipients(contacts, unsubscribed):
    """Addresses without those who left; each one once."""
    gone = {address.lower() for address in unsubscribed}
    result, seen = [], set()
    for contact in contacts:
        address = contact["email"].lower()
        if address not in gone and address not in seen:
            seen.add(address)
            result.append(address)
    return result
X
cat > tests/test_import.py <<'X'
import unittest

from app.importer import load
from app.newsletter import recipients


class Import(unittest.TestCase):
    def test_duplicates_are_left_out(self):
        rows = [{"email": "b@x.org", "name": "B"}, {"email": "a@x.org", "name": "A"}, {"email": "B@x.org ", "name": "B2"}]
        contacts, duplicates = load(rows)
        self.assertEqual([c["name"] for c in contacts], ["B", "A"])
        self.assertEqual(list(duplicates), ["b@x.org"])

    def test_newsletter(self):
        contacts = [{"email": "b@x.org"}, {"email": "a@x.org"}, {"email": "B@x.org"}]
        self.assertEqual(recipients(contacts, ["A@x.org"]), ["b@x.org"])


if __name__ == "__main__":
    unittest.main()
X
python3 - <<'P'
import random
random.seed(4)
first = ["Rosa", "Tom", "Ines", "Paul", "Mina", "Jan"]
with open("contacts.csv", "w", encoding="utf-8") as out:
    out.write("email,name\n")
    for n in range(90000):
        k = random.randrange(n) if n and n % 97 == 0 else n
        name = random.choice(first)
        out.write(f'customer.{k:06d}@mail.example.org,"{name}, {k}"\n')
P
at "07T10:00:00"; git add -A; git commit -qm "Import of contacts and newsletter"
cat > app/table.py <<'X'
"""Our own CSV reader: tells the line of a broken row, which the csv module does not."""


class BrokenRow(ValueError):
    pass


def fields(line, number):
    out, cell, quoted, at = [], [], False, 0
    while at < len(line):
        char = line[at]
        if quoted:
            if char == '"' and line[at + 1:at + 2] == '"':
                cell.append('"')
                at += 1
            elif char == '"':
                quoted = False
            else:
                cell.append(char)
        elif char == '"':
            quoted = True
        elif char == ",":
            out.append("".join(cell))
            cell = []
        else:
            cell.append(char)
        at += 1
    if quoted:
        raise BrokenRow(f"line {number}: quote is not closed")
    return out + ["".join(cell)]


def rows(handle):
    header = None
    for number, line in enumerate(handle, 1):
        values = fields(line.rstrip("\r\n"), number)
        if header is None:
            header = values
            continue
        if len(values) != len(header):
            raise BrokenRow(f"line {number}: {len(values)} fields, expected {len(header)}")
        yield dict(zip(header, values))
X
python3 - <<'P'
import pathlib
p = pathlib.Path("app/importer.py"); t = p.read_text()
t = t.replace("import csv\nimport sys\n", "import sys\n\nfrom .table import rows\n").replace("yield from csv.DictReader(handle)", "yield from rows(handle)")
p.write_text(t)
P
at "14T09:12:00"; git add -A; GIT_AUTHOR_NAME=Jan git commit -qm "Own CSV parser, names the line of a broken row"
python3 - <<'P'
import pathlib
p = pathlib.Path("app/importer.py"); t = p.read_text()
t = t.replace("known = set()", "known = []").replace("contacts, duplicates = [], set()", "contacts, duplicates = [], []")
t = t.replace("            duplicates.add(address)\n", "            if address not in duplicates:\n                duplicates.append(address)\n")
t = t.replace("known.add(address)", "known.append(address)").replace("sorted(duplicates)", "duplicates")
p.write_text(t)
p = pathlib.Path("app/newsletter.py"); t = p.read_text()
t = t.replace("    result, seen = [], set()\n", "    result = []\n").replace("address not in seen", "address not in result").replace("            seen.add(address)\n", "")
p.write_text(t)
P
at "14T11:40:00"; git add -A; GIT_AUTHOR_NAME=Mina git commit -qm "Report duplicates in the order of the file"
sed -i 's/duplicates")$/duplicates, file {path}")/' app/importer.py
at "14T15:05:00"; git add -A; git commit -qm "Name the file in the summary"
