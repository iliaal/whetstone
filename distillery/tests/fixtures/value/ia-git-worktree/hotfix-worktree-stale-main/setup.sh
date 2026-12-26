# cwd: invoicer
set -e
T="$1"; mkdir -p "$T"; cd "$T"
git init -q --bare -b main remote.git
git init -q -b main invoicer; cd invoicer
git config user.name "Dana Kowalczyk"; git config user.email "dana@fernhill.test"
git remote add origin "$T/remote.git"
mkdir -p billing tests; : > billing/__init__.py; : > tests/__init__.py
cat > billing/invoice.py <<'X'
TAX_RATES = {"DE": 0.19, "AT": 0.20, "LU": 0.17}


def line_total(qty, unit_cents, country):
    """Gross total of one invoice line, in cents."""
    rate = TAX_RATES[country]
    return int(qty * unit_cents * (1 + rate))


def invoice_total(lines, country):
    return sum(line_total(q, u, country) for q, u in lines)
X
cat > billing/pdf.py <<'X'
def render(lines, country):
    rows = [f"{q} x {u / 100:.2f}" for q, u in lines]
    return "\n".join(rows)
X
cat > tests/test_invoice.py <<'X'
import unittest

from billing.invoice import invoice_total, line_total


class InvoiceTest(unittest.TestCase):
    def test_simple_de_line(self):
        self.assertEqual(line_total(1, 1000, "DE"), 1190)

    def test_invoice_sums_lines(self):
        self.assertEqual(invoice_total([(1, 1000), (2, 500)], "AT"), 2400)
X
cat > README.md <<'X'
# invoicer

Builds customer invoices. All amounts are integer cents. Gross amounts are
rounded half up to the cent, per line (finance requirement).

Tests:

    python3 -m unittest
X
echo 2.4.0 > VERSION
printf '__pycache__/\n' > .gitignore
git add -A; git commit -qm "Invoicer 2.4.0"; git push -q -u origin main
git checkout -q -b pdf-layout
cat > billing/pdf.py <<'X'
def render(lines, country):
    header = f"{'Qty':>4}  {'Unit':>8}"
    rows = [f"{q:>4}  {u / 100:>8.2f}" for q, u in lines]
    return "\n".join([header] + rows)
X
git commit -qam "PDF: column layout"
cat >> billing/pdf.py <<'X'


def footer(country):
    return f"VAT country: {country}"
X
printf 'pdf todo:\n- footer with VAT id\n- page breaks after 40 lines\n' > notes.txt
git clone -q "$T/remote.git" "$T/.mate"; cd "$T/.mate"
git config user.name "Bruno Haas"; git config user.email "bruno@fernhill.test"
cat > billing/money.py <<'X'
def gross_cents(qty, unit_cents, rate):
    """Net amount times (1 + rate), in whole cents."""
    return int(qty * unit_cents * (1 + rate))
X
cat > billing/invoice.py <<'X'
from billing.money import gross_cents

TAX_RATES = {"DE": 0.19, "AT": 0.20, "LU": 0.17, "NL": 0.21}


def line_total(qty, unit_cents, country):
    """Gross total of one invoice line, in cents."""
    return gross_cents(qty, unit_cents, TAX_RATES[country])


def invoice_total(lines, country):
    return sum(line_total(q, u, country) for q, u in lines)
X
git add -A; git commit -qm "Move money math into billing/money.py, add NL"
printf '# Changelog\n\n## unreleased\n- NL tax rate\n\n## 2.4.0\n- first tagged release\n' > CHANGELOG.md
git add -A; git commit -qm "Add changelog"; git push -q origin main
cd "$T"; rm -rf "$T/.mate"
