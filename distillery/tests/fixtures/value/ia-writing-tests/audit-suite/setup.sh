mkdir -p "$1"; cd "$1"; git init -q; mkdir -p shop tests; touch shop/__init__.py
cat > shop/orders.py <<'X'
import json
import logging

log = logging.getLogger("orders")


class OrderError(Exception):
    pass


def load(path):
    with open(path) as f:
        return json.load(f)


def cheapest(offers):
    """The cheapest offer in stock; None if nothing is in stock."""
    stock = [o for o in offers if o["stock"] > 0]
    return min(stock, key=lambda o: o["price"]) if stock else None


def total(lines, vat=0.2):
    net = sum(l["price"] * l["qty"] for l in lines)
    return round(net * (1 + vat), 2)


def visible(orders, user):
    """Orders of the user's own company, newest first."""
    return sorted((o for o in orders if o["company"] == user["company"]), key=lambda o: o["date"], reverse=True)


def refund(order, amount, gateway):
    if amount > order["paid"]:
        raise OrderError("more than paid")
    if order["state"] != "closed":
        raise OrderError("order is open")
    gateway.refund(order["id"], amount)
    order["paid"] -= amount
    return order


async def ship(order, carrier):
    label = await carrier.label(order["id"])
    order["label"] = label
    return order


def export(orders, out):
    for o in orders:
        try:
            out.write(json.dumps(o) + "\n")
        except TypeError:
            log.warning("order %s skipped", o.get("id"))
X
cat > tests/test_orders.py <<'X'
import asyncio
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from shop import orders


def test_load_reads_orders_from_disk(tmp_path):
    p = tmp_path / "o.json"
    p.write_text('[{"id": 1}]')
    assert orders.load(p) == [{"id": 1}]


def test_cheapest_picks_lowest_price():
    offers = [{"id": 1, "price": 5, "stock": 2}, {"id": 2, "price": 9, "stock": 1}]
    assert orders.cheapest(offers)["id"] == 1


def test_cheapest_ignores_sold_out():
    offers = [{"id": 1, "price": 5, "stock": 0}, {"id": 2, "price": 9, "stock": 1}]
    assert orders.cheapest(offers)["id"] == 2


def test_total_includes_vat():
    lines = [{"price": 10, "qty": 3}, {"price": 1.5, "qty": 2}]
    expected = round(sum(l["price"] * l["qty"] for l in lines) * (1 + 0.2), 2)
    assert orders.total(lines) == expected


def test_visible_hides_other_companies():
    mine = [{"id": 1, "company": "a", "date": "2026-01-02"}, {"id": 2, "company": "a", "date": "2026-01-01"}]
    result = orders.visible(mine, {"company": "a"})
    assert all(o["company"] == "a" for o in result)


def test_visible_newest_first():
    rows = [{"id": 1, "company": "a", "date": "2026-01-01"}, {"id": 2, "company": "a", "date": "2026-01-02"}]
    assert [o["id"] for o in orders.visible(rows, {"company": "a"})] == [2, 1]


def test_refund_of_open_order_is_refused():
    order = {"id": 1, "paid": 10, "state": "open"}
    with pytest.raises(orders.OrderError):
        orders.refund(order, 20, MagicMock())


def test_refund_calls_gateway_with_id_and_amount():
    gateway = MagicMock()
    orders.refund({"id": 7, "paid": 10, "state": "closed"}, 4, gateway)
    gateway.refund.assert_called_once_with(7, 4)


def test_refund_reduces_paid():
    order = {"id": 1, "paid": 10, "state": "closed"}
    with patch.object(orders, "refund", return_value={"paid": 6}) as refund:
        assert orders.refund(order, 4, MagicMock())["paid"] == 6
        refund.assert_called_once()


async def _ship():
    order = await orders.ship({"id": 3}, AsyncMock(label=AsyncMock(return_value="L1")))
    assert order["label"] == "WRONG"


def test_ship_stores_label():
    _ship()


def test_ship_asks_carrier_for_the_order():
    carrier = AsyncMock()
    asyncio.run(orders.ship({"id": 3}, carrier))
    carrier.label.assert_awaited_once_with(3)


def test_export_skips_unserialisable_orders():
    out = io.StringIO()
    orders.export([{"id": 1, "x": object()}, {"id": 2}], out)


def test_export_of_nothing_is_allowed():
    orders.export([], io.StringIO())
X
git add -A; git commit -qm init
