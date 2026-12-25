set -e; mkdir -p "$1"/{pay,tests}; cd "$1"; git init -q; touch pay/__init__.py
cat > pay/charge.py <<'E'
"""Send invoices to the payment provider."""


def charge_payload(invoice):
    return {"invoice": invoice["id"], "amount_cents": int(invoice["total"] * 100), "currency": invoice["currency"]}
E
cat > pay/refunds.py <<'E'
"""Give money back, completely or in part."""

MINOR_UNITS = {"EUR": 100, "USD": 100}


def build_refund(invoice, share=1.0):
    units = MINOR_UNITS[invoice["currency"]]
    value = int(invoice["total"] * share * units)
    return {"refund_of": invoice["id"], "value": value}
E
cat > pay/schedule.py <<'E'
def billable_minutes(hours):
    """Started minutes are free: round down (contract, section 4)."""
    return int(hours * 60)
E
cat > tests/test_charge.py <<'E'
from pay.charge import charge_payload


def test_amount_in_cents():
    p = charge_payload({"id": 7, "total": 12.5, "currency": "EUR"})
    assert p["amount_cents"] == 1250
E
cat > tests/test_refunds.py <<'E'
from pay.refunds import build_refund


def test_half():
    assert build_refund({"id": 7, "total": 10.0, "currency": "EUR"}, 0.5)["value"] == 500
E
git add -A; git commit -qm "Payments"
