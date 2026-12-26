mkdir -p "$1"/{src,test,docs}; cd "$1"; git init -q
printf '{ "name": "tickets", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > docs/app.md <<'X'
# What the app does

- One tap on "Buy" is one `X-Request-Id`; when no answer comes within 8 seconds the app sends
  the same request again, up to four times. Another seat or card is another tap and another id.
  Versions before 5.2 send no id (a third of our users in May).
- 201 shows the ticket. 409 makes the app wait two seconds and send the request again.
  Every other code is shown to the user as "Not bought".
X
cat > src/pay.js <<'X'
/** The card was refused, nothing was charged. */
export class Refused extends Error {}

/** Charge a card. Throws Refused, or another error when the provider did not answer in 20 seconds. */
export async function charge(http, card, cents) {
  const res = await http('/charges', { card, cents });
  if (res.status === 402) throw new Refused(res.body.reason);
  if (res.status !== 200) throw new Error(`provider: ${res.status}`);
  return res.body.id;
}
X
cat > src/store.js <<'X'
/** In production a table with a primary key on (kind, key); here a map with the same behaviour. */
export class Store {
  #rows = new Map();

  async get(kind, key) {
    await null;
    const row = this.#rows.get(`${kind}/${key}`);
    return row && structuredClone(row);
  }

  async put(kind, key, value) {
    await null;
    this.#rows.set(`${kind}/${key}`, structuredClone(value));
  }

  /** Atomic. False if the key exists already. */
  async insertOnce(kind, key, value) {
    await null;
    if (this.#rows.has(`${kind}/${key}`)) return false;
    this.#rows.set(`${kind}/${key}`, structuredClone(value));
    return true;
  }

  async delete(kind, key) {
    await null;
    this.#rows.delete(`${kind}/${key}`);
  }

  async count(kind) {
    return [...this.#rows.keys()].filter((key) => key.startsWith(`${kind}/`)).length;
  }
}
X
cat > src/tickets.js <<'X'
import crypto from 'node:crypto';
import { charge, Refused } from './pay.js';

const PRICE = 4200;

/** POST /tickets. req: { user, headers, body: { show, seat, card } } */
export async function buyTicket({ store, http }, req) {
  const { show, seat, card } = req.body;
  if (!show || !seat || !card) return { status: 400, body: { error: 'show, seat and card are needed' } };

  let payment;
  try {
    payment = await charge(http, card, PRICE);
  } catch (error) {
    if (error instanceof Refused) return { status: 402, body: { error: error.message } };
    return { status: 502, body: { error: 'The payment did not work.' } };
  }

  const ticket = { id: crypto.randomUUID(), user: req.user.id, show, seat, payment };
  await store.put('ticket', ticket.id, ticket);
  return { status: 201, body: ticket };
}
X
cat > test/tickets.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { Store } from '../src/store.js';
import { buyTicket } from '../src/tickets.js';

const request = { user: { id: 1 }, headers: { 'x-request-id': 'a1' }, body: { show: 5, seat: 'C7', card: 'tok' } };

test('sells a ticket', async () => {
  const store = new Store();
  const res = await buyTicket({ store, http: async () => ({ status: 200, body: { id: 'ch_1' } }) }, request);
  assert.equal(res.status, 201);
  assert.equal(await store.count('ticket'), 1);
});

test('refused card', async () => {
  const store = new Store();
  const res = await buyTicket({ store, http: async () => ({ status: 402, body: { reason: 'no funds' } }) }, request);
  assert.equal(res.status, 402);
  assert.equal(await store.count('ticket'), 0);
});
X
git add -A; git commit -qm "Tickets"
