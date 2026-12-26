mkdir -p "$1/test"; cd "$1"; git init -q
printf '{ "name": "orders", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > orders.js <<'X'
const running = new Set();

export async function handle(order, { stock, coupons, pay, save, mail, audit, log, now }) {
  let result;
  if (order && order.id) {
    if (!running.has(order.id)) {
      running.add(order.id);
      try {
        if (order.lines && order.lines.length > 0) {
          let sum = 0;
          let failed = null;
          const reserved = [];
          for (let i = 0; i < order.lines.length; i++) {
            const line = order.lines[i];
            if (line.quantity == 0) {
              continue;
            } else {
              const quantity = line.quantity === null || line.quantity === undefined ? 1 : Number(line.quantity);
              if (!(quantity > 0)) {
                failed = { status: 'error', reason: 'quantity', line: i };
                break;
              } else {
                const ok = await stock.reserve(line.article, quantity);
                if (ok) {
                  reserved.push({ article: line.article, quantity });
                  sum += Math.round(line.price * quantity * (line.discount ? 1 - line.discount / 100 : 1));
                } else {
                  failed = { status: 'error', reason: 'stock', line: i };
                  break;
                }
              }
            }
          }
          if (!failed) {
            if (reserved.length > 0) {
              const delivery = order.express ? 1200 : sum >= 5000 ? 0 : 490;
              let coupon = null;
              if (order.coupon) {
                coupon = coupons[order.coupon];
                if (coupon) {
                  if (coupon.until >= now()) {
                    sum -= Math.min(sum, coupon.cents);
                  } else {
                    coupon = null;
                  }
                } else {
                  failed = { status: 'error', reason: 'coupon' };
                }
              }
              if (!failed) {
                const total = sum + delivery;
                let payment = null;
                try {
                  payment = total > 0 ? await pay(order.customer, total) : null;
                } catch (e) {
                  failed = { status: 'error', reason: 'payment', detail: e.message };
                }
                if (!failed) {
                  await save({ id: order.id, total, payment, coupon: coupon ? order.coupon : null });
                  try {
                    await mail(order.customer, total);
                  } catch (e) {
                    log('mail for ' + order.id + ' failed: ' + e.message);
                  }
                  await audit(order.id, total);
                  result = { status: 'ok', total, payment };
                }
              }
            } else {
              failed = { status: 'error', reason: 'empty' };
            }
          }
          if (failed) {
            for (let i = reserved.length - 1; i >= 0; i--) {
              await stock.release(reserved[i].article, reserved[i].quantity);
            }
            result = failed;
          }
        } else {
          result = { status: 'error', reason: 'empty' };
        }
      } finally {
        running.delete(order.id);
      }
    } else {
      result = { status: 'busy' };
    }
  } else {
    result = { status: 'error', reason: 'id' };
  }
  return result;
}
X
cat > test/orders.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { handle } from '../orders.js';

const world = (more = {}) => ({
  stock: { reserve: async () => true, release: async () => {} },
  coupons: { SPRING: { cents: 500, until: 100 } },
  pay: async () => 'p1', save: async () => {}, mail: async () => {}, audit: async () => {}, log: () => {}, now: () => 50,
  ...more,
});

test('normal order', async () => {
  const order = { id: 1, customer: 'ann', lines: [{ article: 'cup', price: 900, quantity: 2 }] };
  assert.deepEqual(await handle(order, world()), { status: 'ok', total: 2290, payment: 'p1' });
});
X
git add -A; git commit -qm "Orders"
