mkdir -p "$1"/{orders,tests,data}; cd "$1"; git init -q; touch orders/__init__.py tests/__init__.py
cat > orders/reader.py <<'X'
"""Reads the order files of the wholesalers. They come out of an old printer driver."""
import re
from dataclasses import dataclass, field

HEAD = re.compile(r"^Order (?:No\. ?)?(\d{4})\s+Customer (\d+)$")
LINE = re.compile(r"^\s+(\d+) (\w+)\s+(\S.*)$")
UNITS = {"pc": 1, "box": 12, "dz": 12}


@dataclass
class Order:
    number: str
    customer: str
    lines: list = field(default_factory=list)


def read(rows):
    order = None
    for row in rows:
        row = row.rstrip()
        if head := HEAD.match(row):
            if order:
                yield order
            order = Order(*head.groups())
        elif line := LINE.match(row):
            count, unit, article = line.groups()
            order.lines.append((article, int(count) * UNITS[unit]))
    if order:
        yield order
X
cat > orders/importer.py <<'X'
from orders.reader import read


def collect(path):
    """The orders of one day by customer, as the shop system wants them."""
    orders = {}
    with open(path, encoding="utf-8") as rows:
        reader = read(rows)
        while True:
            try:
                order = next(reader)
            except (StopIteration, KeyError):
                break
            orders[order.customer] = order
    return list(orders.values())
X
cat > orders/__main__.py <<'X'
import sys

from orders.importer import collect

for order in collect(sys.argv[1]):
    print(order.number, "customer", order.customer)
    for article, pieces in order.lines:
        print("   ", pieces, article)
X
cat > data/2026-05-11.txt <<'X'
WHOLESALE NORTH                                 11 May 2026

Order 7001  Customer 31
    4 pc   Lamp, brass
    1 box  Candles, white
    2 pc   Lamp shade
Order No. 7002  Customer 18
    3 pc   Mirror
Order#7003  Customer 44
    1 dz   Glasses
    6 pc   Plate, blue
Order No. 7004  Customer 31
    1 pc   Table
Order No. 7005  Customer 52
    2 pr   Curtains
Order No. 7006  Customer 60
    5 pc   Vase
X
cat > tests/test_reader.py <<'X'
import unittest

from orders.reader import read


class ReaderTest(unittest.TestCase):
    def test_two_orders(self):
        orders = list(read(["Order 1000  Customer 1", "    1 box  Cups", "Order No. 1001  Customer 2", "    2 pc   Fork"]))
        self.assertEqual([order.number for order in orders], ["1000", "1001"])
        self.assertEqual(orders[0].lines, [("Cups", 12)])
X
git add -A; git commit -qm "Order import"
