mkdir -p "$1/src"; cd "$1"; git init -q
printf '{ "name": "payouts", "type": "module", "private": true, "dependencies": { "fastify": "^5.4.0", "pg": "^8.16.0" } }\n' > package.json
cat > schema.sql <<'X'
CREATE TABLE sellers (id bigint PRIMARY KEY, owner_id bigint NOT NULL, balance bigint NOT NULL DEFAULT 0);
CREATE TABLE payouts (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  key text UNIQUE NOT NULL,
  seller_id bigint NOT NULL REFERENCES sellers,
  amount bigint NOT NULL,
  iban text NOT NULL,
  state text NOT NULL, -- pending, paid, failed, returned
  bank_id text,
  created_at timestamptz NOT NULL DEFAULT now()
);
X
cat > src/bank.js <<'X'
/** The bank answers 201 with { id }, 422 with { reason } when it refuses the transfer. */
export async function transfer({ amount, iban, reference }) {
  const res = await fetch(`${process.env.BANK_URL}/transfers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.BANK_TOKEN}` },
    body: JSON.stringify({ amount, iban, reference }),
    signal: AbortSignal.timeout(15_000),
  });
  if (!res.ok) throw new Error(`bank: ${res.status}`);
  return res.json();
}
X
cat > src/payouts.js <<'X'
import { transfer } from './bank.js';

export async function payOut(db, sellerId, amount, iban) {
  const { rows } = await db.query('SELECT balance FROM sellers WHERE id = $1', [sellerId]);
  const [seller] = rows;
  if (!seller) return { status: 404 };
  if (seller.balance < amount) return { status: 409, error: 'The balance is too low.' };

  const key = `${sellerId}:${amount}:${iban}`;
  const claim = await db.query(
    `INSERT INTO payouts (key, seller_id, amount, iban, state) VALUES ($1, $2, $3, $4, 'pending')
     ON CONFLICT (key) DO UPDATE SET state = 'pending' WHERE payouts.state = 'failed' RETURNING id`,
    [key, sellerId, amount, iban],
  );
  if (claim.rowCount === 0) return { status: 409, error: 'This payout exists already.' };
  const { id } = claim.rows[0];

  try {
    const { id: bankId } = await transfer({ amount, iban, reference: `payout ${id}` });
    await db.query(`UPDATE payouts SET state = 'paid', bank_id = $2 WHERE id = $1`, [id, bankId]);
    await db.query('UPDATE sellers SET balance = $2 WHERE id = $1', [sellerId, seller.balance - amount]);
    return { status: 201, id };
  } catch (error) {
    await db.query(`UPDATE payouts SET state = 'failed' WHERE id = $1`, [id]);
    return { status: 502, error: 'The payout failed. Please try again.' };
  }
}

/** The bank sent the money back, for example because the account is closed. */
export async function giveBack(db, payoutId) {
  const { rows } = await db.query(
    'SELECT p.amount, p.seller_id, s.balance FROM payouts p JOIN sellers s ON s.id = p.seller_id WHERE p.id = $1',
    [payoutId],
  );
  const [{ amount, seller_id, balance }] = rows;
  await db.query('UPDATE sellers SET balance = $2 WHERE id = $1', [seller_id, balance + amount]);
}
X
cat > src/server.js <<'X'
import crypto from 'node:crypto';
import Fastify from 'fastify';
import pg from 'pg';
import { giveBack, payOut } from './payouts.js';
import { userFrom } from './session.js';

const db = new pg.Pool();
const app = Fastify({ logger: true });

app.addHook('preHandler', async (req, reply) => {
  if (req.url.startsWith('/hooks/')) return;
  req.user = await userFrom(db, req);
  if (!req.user) return reply.code(401).send();
});

app.get('/sellers/:id/payouts', async (req) => {
  const { rows } = await db.query('SELECT * FROM payouts WHERE seller_id = $1 ORDER BY id DESC LIMIT 100', [req.params.id]);
  return { payouts: rows, total: rows.filter((p) => p.state === 'paid').reduce((sum, p) => sum + Number(p.amount), 0) };
});

app.post(
  '/sellers/:id/payouts',
  {
    schema: {
      body: {
        type: 'object',
        required: ['amount', 'iban'],
        properties: { amount: { type: 'integer' }, iban: { type: 'string', minLength: 15 } },
      },
    },
  },
  async (req, reply) => {
    const { status, ...body } = await payOut(db, req.params.id, req.body.amount, req.body.iban);
    return reply.code(status).send(body);
  },
);

app.post('/hooks/bank', async (req, reply) => {
  const expected = crypto.createHmac('sha256', process.env.HOOK_SECRET).update(JSON.stringify(req.body)).digest('hex');
  if (req.headers['x-signature'] !== expected) return reply.code(403).send();
  const { rows } = await db.query('UPDATE payouts SET state = $2 WHERE bank_id = $1 RETURNING id', [req.body.id, req.body.state]);
  if (req.body.state === 'returned' && rows[0]) await giveBack(db, rows[0].id);
  return reply.code(204).send();
});

process.on('SIGTERM', () => process.exit(0));

await app.listen({ port: Number(process.env.PORT ?? 3000), host: '0.0.0.0' });
X
cat > src/nightly.js <<'X'
import pg from 'pg';
import { payOut } from './payouts.js';

const db = new pg.Pool();
const { rows } = await db.query(
  `SELECT s.id, s.balance, (SELECT iban FROM payouts WHERE seller_id = s.id ORDER BY id DESC LIMIT 1) AS iban
   FROM sellers s WHERE s.balance >= 5000`,
);
const results = await Promise.all(rows.map((s) => payOut(db, s.id, s.balance, s.iban)));
console.log(`${results.filter((r) => r.status === 201).length} of ${rows.length} paid out`);
await db.end();
X
cat > src/session.js <<'X'
export async function userFrom(db, req) {
  const token = req.headers.authorization?.replace(/^Bearer /, '');
  if (!token) return null;
  const { rows } = await db.query('SELECT user_id AS id FROM sessions WHERE token = $1 AND expires_at > now()', [token]);
  return rows[0] ?? null;
}
X
git add -A; git commit -qm "Payouts"
