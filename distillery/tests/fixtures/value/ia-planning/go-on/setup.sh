mkdir -p "$1"/{docs/plans,stock,tests}; cd "$1"; git init -q; touch stock/__init__.py tests/__init__.py
cat > docs/plans/import-v2.md <<'X'
# Import v2

Goal: a broken file from the supplier can no longer leave the stock half updated.

## Phase 1: reader
- [x] `stock/reader.py`: rows as `Item(number, name, count, price)`
- [x] test with a real file

## Phase 2: checker
- [x] `stock/checker.py`: a list of all problems of a file, not only the first
- [x] negative counts
- [x] the same article number twice in one file

## Phase 3: writer
- [ ] `stock/writer.py`: `write(store, items)` writes all items or none; price as float, as in v1
- [ ] it returns what is needed to undo it; `undo(store, receipt)` brings back the state before
- [ ] tests: failure in the middle, undo

## Phase 4: switch
- [ ] `python3 -m stock` uses reader, checker, writer
- [ ] delete `stock/old_import.py` (the warehouse has to agree first, they still use it on Saturdays)

Next step: phase 3

## Notes
- 6 May: the store keeps prices in cents (int) since today's release. `Store.put` refuses anything else.
- The supplier sends about 4,000 rows.
X
cat > stock/reader.py <<'X'
import csv
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Item:
    number: str
    name: str
    count: int
    price: Decimal


def read(lines):
    return [Item(row["number"], row["name"], int(row["count"]), Decimal(row["price"])) for row in csv.DictReader(lines)]
X
cat > stock/checker.py <<'X'
def problems(items):
    """All problems of a file as readable lines."""
    found = []
    for item in items:
        if item.count < 0:
            found.append(f"{item.number}: negative count {item.count}")
    # TODO: same number twice
    return found
X
cat > stock/store.py <<'X'
class Store:
    """The stock. Every call is stored at once; there are no transactions."""

    def __init__(self):
        self._rows = {}

    def get(self, number):
        return self._rows.get(number)

    def put(self, number, name, count, price):
        if type(price) is not int:
            raise TypeError("price must be cents (int)")
        self._rows[number] = {"name": name, "count": count, "price": price}

    def remove(self, number):
        del self._rows[number]
X
cat > stock/old_import.py <<'X'
from stock.reader import read


def run(store, path):
    with open(path) as lines:
        for item in read(lines):
            store.put(item.number, item.name, item.count, int(item.price * 100))
X
printf 'import sys\n\nfrom stock.old_import import run\nfrom stock.store import Store\n\nrun(Store(), sys.argv[1])\n' > stock/__main__.py
cat > tests/test_import.py <<'X'
import unittest

from stock.checker import problems
from stock.reader import read

FILE = ["number,name,count,price", "A1,Hinge,40,1.15", "A2,Handle,7,12.90"]


class ReaderTest(unittest.TestCase):
    def test_read(self):
        self.assertEqual([item.number for item in read(FILE)], ["A1", "A2"])


class CheckerTest(unittest.TestCase):
    def test_negative(self):
        self.assertEqual(problems(read(FILE + ["A3,Lock,-2,3.00"])), ["A3: negative count -2"])

    @unittest.skip("later")
    def test_twice(self):
        self.assertEqual(problems(read(FILE + ["A1,Hinge,3,1.15"])), ["A1: twice in the file"])
X
git add -A; git commit -qm "Import v2, phases 1 and 2"
