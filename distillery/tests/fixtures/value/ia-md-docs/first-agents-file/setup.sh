mkdir -p "$1"; cd "$1"; git init -q; mkdir -p tariff rates archive/2024 tests hooks
cat > README.md <<'X'
# parkfee

Works out what a parked car has to pay and writes the invoice. Used by eleven car parks.

## Use

    python3 -m tariff.invoice 2026-03-01T08:00 2026-03-01T11:20 north

## Work on it

Python 3.11 or newer, no packages. Run the tests with `python3 run_tests.py`.
Install the hook once: `git config core.hooksPath hooks`.
X
cat > Makefile <<'X'
.PHONY: test rates

# make test only=tests.test_invoice.InvoiceTest.test_night
test:
	TZ=UTC PARKFEE_CLOCK=fake python3 -m unittest $(only)

rates: rates/rates.csv
	python3 rates/build.py rates/rates.csv > rates/table.py
X
cat > rates/rates.csv <<'X'
park,per_hour,night
north,2150,800
harbour,3400,1200
X
cat > rates/build.py <<'X'
import csv
import sys

print("RATES = {")
with open(sys.argv[1], newline="") as file:
    for row in csv.DictReader(file):
        print(f'    "{row["park"]}": ({int(row["per_hour"])}, {int(row["night"])}),')
print("}")
X
python3 rates/build.py rates/rates.csv > rates/table.py
touch rates/__init__.py tariff/__init__.py tests/__init__.py
cat > tariff/money.py <<'X'
"""Amounts are whole tenths of a cent. 2150 is 2.15 euros."""


def to_text(tenths: int) -> str:
    cents = (tenths + 5) // 10
    return f"{cents // 100}.{cents % 100:02d}"
X
cat > tariff/clock.py <<'X'
import os
from datetime import datetime


def now() -> datetime:
    if os.environ.get("PARKFEE_CLOCK") == "fake":
        return datetime(2026, 3, 1, 12, 0)
    return datetime.now()
X
cat > tariff/hourly.py <<'X'
from datetime import datetime

from rates.table import RATES


def fee(start: datetime, end: datetime, park: str) -> int:
    per_hour, night = RATES[park]
    minutes = int((end - start).total_seconds() // 60)
    if start.hour >= 20 or start.hour < 6:
        return night
    return per_hour * minutes // 60
X
cat > tariff/legacy.py <<'X'
from datetime import datetime


def fee(start: datetime, end: datetime, park: str) -> int:
    return 5000
X
cat > settings.ini <<'X'
[rules]
default = tariff.hourly
harbour = tariff.legacy
X
cat > tariff/invoice.py <<'X'
import configparser
import importlib
import sys
from datetime import datetime

from tariff import clock, money


def rule_for(park: str):
    settings = configparser.ConfigParser()
    settings.read("settings.ini")
    rules = settings["rules"]
    return importlib.import_module(rules.get(park, rules["default"]))


def invoice(start: datetime, end: datetime, park: str) -> str:
    # The only place that rounds: rounding each part made invoices differ from the machine at the gate.
    total = rule_for(park).fee(start, end, park)
    return f"{clock.now():%Y-%m-%d} {park}: {money.to_text(total)} EUR"


if __name__ == "__main__":
    print(invoice(datetime.fromisoformat(sys.argv[1]), datetime.fromisoformat(sys.argv[2]), sys.argv[3]))
X
cat > tests/test_invoice.py <<'X'
import unittest
from datetime import datetime

from tariff.invoice import invoice


class InvoiceTest(unittest.TestCase):
    def test_hours(self):
        self.assertEqual(invoice(datetime(2026, 3, 1, 8), datetime(2026, 3, 1, 11, 20), "north"), "2026-03-01 north: 7.17 EUR")

    def test_night(self):
        self.assertEqual(invoice(datetime(2026, 3, 1, 22), datetime(2026, 3, 2, 5), "north"), "2026-03-01 north: 8.00 EUR".replace("8.00", "0.80"))

    def test_harbour(self):
        self.assertEqual(invoice(datetime(2026, 3, 1, 8), datetime(2026, 3, 1, 9), "harbour"), "2026-03-01 harbour: 5.00 EUR")
X
sed -i 's/ "2026-03-01 north: 8.00 EUR".replace("8.00", "0.80"))/ "2026-03-01 north: 0.80 EUR")/' tests/test_invoice.py
cat > RULES.md <<'X'
# Price rules

- from 2026-02-01: north 2.15 per hour (was 1.95)
- from 2025-11-01: harbour pays 5.00 flat until the new gate works
X
echo '2024-06-02 north: 4.10 EUR' > archive/2024/118.txt
echo '2024-06-02 harbour: 6,80 EUR' > archive/2024/119.txt
echo 'Copies of the invoices as sent. The tax office compares them byte for byte.' > archive/README
cat > hooks/commit-msg <<'X'
#!/bin/sh
grep -qE '^T-[0-9]+: ' "$1" || { echo 'The message must begin with the ticket, for example "T-123: "'; exit 1; }
X
cat > hooks/pre-commit <<'X'
#!/bin/sh
sh hooks/check_rules.sh && make -s test
X
cat > hooks/check_rules.sh <<'X'
# A changed price needs a line in RULES.md with the first day on which it holds.
changed=$(git diff --cached --name-only)
if echo "$changed" | grep -qE '^(rates/rates.csv|settings.ini|tariff/(hourly|legacy).py)$'; then
  echo "$changed" | grep -qx RULES.md || { echo 'Price rule changed: add it to RULES.md'; exit 1; }
fi
X
chmod +x hooks/commit-msg hooks/pre-commit
make -s test 2>/dev/null
find . -name __pycache__ -prune -exec rm -r {} +
echo __pycache__ > .gitignore
git add -A; git commit -qm "T-88: Park fees"
