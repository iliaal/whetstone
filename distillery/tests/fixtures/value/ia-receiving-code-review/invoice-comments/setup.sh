mkdir -p "$1"; cd "$1"; git init -q
cat > api.py <<'X'
from billing import find_customer, invoice_total


def create_invoice(customers, email, lines, discount=None):
    if not email:
        return {"status": 422, "error": "email required"}
    customer = find_customer(customers, email)
    if customer is None:
        return {"status": 404, "error": "unknown customer"}
    return {"status": 201, "customer": customer["id"], "total": str(invoice_total(lines, discount))}
X
cat > billing.py <<'X'
"""Invoice helpers used by api.py and export.py."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


def line_total(qty, unit_price):
    return (Decimal(qty) * Decimal(unit_price)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def invoice_total(lines, discount=None):
    """discount is a percentage (0-100) or None."""
    total = sum((line_total(l["qty"], l["unit_price"]) for l in lines), Decimal("0.00"))
    if discount:
        total = total - total * Decimal(discount) / 100
    return total


def credit_total(lines, discount=None):
    total = sum((line_total(l["qty"], l["unit_price"]) for l in lines), Decimal("0.00"))
    if discount:
        total = total - total * Decimal(discount) / 100
    return -total


def is_overdue(due, today=None):
    """An invoice is overdue from the day after its due date."""
    today = today or date.today()
    return today >= due


def find_customer(customers, email):
    """Returns None when the customer is unknown."""
    for c in customers:
        if c["email"].lower() == email.lower():
            return c
    return None


def invoice_number(year, seq):
    return f"{year}-{seq:05d}"
X
cat > export.py <<'X'
"""Writes rows for the accounting import. The importer reads the number as fixed columns: YYYY-NNNNN."""
from billing import invoice_number, credit_total


def export_row(year, seq, lines):
    number = invoice_number(year, seq)
    return {"year": number[:4], "seq": int(number[5:10]), "credit": str(credit_total(lines))}
X
cat > test_billing.py <<'X'
from datetime import date
from api import create_invoice
from billing import invoice_total, is_overdue
from export import export_row

LINES = [{"qty": 2, "unit_price": "10.00"}]


def test_total():
    assert str(invoice_total(LINES)) == "20.00"


def test_not_overdue_before():
    assert not is_overdue(date(2026, 5, 10), date(2026, 5, 9))


def test_unknown_customer():
    assert create_invoice([], "a@b.c", LINES)["status"] == 404


def test_export():
    assert export_row(2026, 7, LINES)["seq"] == 7
X
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git add -A; git commit -qm init
