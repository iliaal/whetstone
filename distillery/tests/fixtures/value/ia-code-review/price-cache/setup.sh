mkdir -p "$1"; cd "$1"; git init -qb main; mkdir -p lib test docs
printf '{ "name": "store", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
printf "module.exports = { apps: [{ name: 'store', script: 'server.js', instances: 4, exec_mode: 'cluster' }] };\n" > ecosystem.config.cjs
cat > lib/prices.js <<'X'
import { applyGroup } from './groups.js';

/** The price of a product for a customer: { cents, currency, note }. */
export async function priceFor(db, productId, customer) {
  const base = await db.price(productId);
  return applyGroup(base, customer.group);
}
X
cat > lib/groups.js <<'X'
const DISCOUNT = { trade: 12, school: 20, staff: 30 };

export function applyGroup(price, group) {
  const percent = DISCOUNT[group] ?? contractPercent(group);
  if (percent) {
    price.cents = Math.round((price.cents * (100 - percent)) / 100);
    price.note = `${percent} % off`;
  }
  return price;
}

/** Contracts are groups of one customer: "contract:<customer id>:<percent>". */
export function contractGroup(customer) {
  return customer.contract ? `contract:${customer.id}:${customer.contract}` : customer.group;
}

function contractPercent(group) {
  return group?.startsWith('contract:') ? Number(group.split(':')[2]) : 0;
}
X
cat > lib/customers.js <<'X'
import { contractGroup } from './groups.js';

export const GUEST = { id: null, group: null, contract: null };

export async function currentCustomer(db, session) {
  const customer = session.customerId ? await db.customer(session.customerId) : GUEST;
  return { ...customer, group: contractGroup(customer) };
}
X
cat > lib/page.js <<'X'
import { currentCustomer } from './customers.js';
import { priceFor } from './prices.js';

export async function productPage(db, session, productId) {
  const customer = await currentCustomer(db, session);
  const [product, price] = await Promise.all([db.product(productId), priceFor(db, productId, customer)]);
  return { title: product.title, price: format(price), note: price.note ?? '' };
}

export function format({ cents, currency }) {
  return new Intl.NumberFormat('en', { style: 'currency', currency }).format(cents / 100);
}
X
cat > lib/basket.js <<'X'
import { format } from './page.js';
import { priceFor } from './prices.js';

/** Basket lines with their totals, for the page and for the order. */
export async function basketLines(db, customer, items) {
  const lines = [];
  for (const { productId, qty } of items) {
    const line = { productId, qty, price: await priceFor(db, productId, customer) };
    line.single = format(line.price);
    line.price.cents *= qty;
    lines.push(line);
  }
  return lines;
}
X
cat > lib/checkout.js <<'X'
import { basketLines } from './basket.js';
import { currentCustomer } from './customers.js';

export async function placeOrder(db, session, items) {
  const customer = await currentCustomer(db, session);
  const lines = await basketLines(db, customer, items);
  const total = lines.reduce((sum, line) => sum + line.price.cents, 0);
  return db.insertOrder({ customerId: customer.id, lines, total });
}
X
cat > lib/sales.js <<'X'
/** Runs every second; db.price() reads the table this writes. */
export async function switchSales(db, now) {
  for (const sale of await db.salesDue(now)) {
    await db.setPrice(sale.productId, sale.running ? sale.normalCents : sale.saleCents);
    await db.toggleSale(sale.id);
  }
}
X
cat > docs/sales.md <<'X'
# Flash sales

A sale starts and ends at the second that is printed in the newsletter. After the
end nobody can order at the sale price; the supplier does not pay the difference.
X
cat > test/basket.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { basketLines } from '../lib/basket.js';

const db = { price: async () => ({ cents: 1000, currency: 'EUR' }) };

test('three of a kind', async () => {
  const [line] = await basketLines(db, { group: 'trade' }, [{ productId: 7, qty: 3 }]);
  assert.equal(line.price.cents, 2640);
});
X
git add -A; git commit -qm "Store"
