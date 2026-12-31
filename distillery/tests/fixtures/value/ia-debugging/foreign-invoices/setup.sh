mkdir -p "$1"/{src,test}; cd "$1"; git init -q
printf '{ "name": "portal", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > src/cache.js <<'X'
/** Keeps answers for some seconds. `now` can be replaced in tests. */
export class Cache {
  constructor(now = Date.now) {
    this.now = now;
    this.entries = new Map();
  }

  async remember(key, seconds, load) {
    const hit = this.entries.get(key);
    if (hit && hit.until > this.now()) return hit.value;
    const value = await load();
    this.entries.set(key, { value, until: this.now() + seconds * 1000 });
    return value;
  }
}
X
cat > src/invoices.js <<'X'
const PER_PAGE = 20;

/** One page of the invoices of a customer, newest first. */
export function invoicePage(db, cache, customerId, page) {
  return cache.remember(`inv${customerId}${page}`, 60, () =>
    db.query(
      'SELECT id, number, total FROM invoices WHERE customer_id = $1 ORDER BY id DESC LIMIT $2 OFFSET $3',
      [customerId, PER_PAGE, (page - 1) * PER_PAGE],
    ),
  );
}
X
cat > src/access.js <<'X'
/** May this user open the project? Asked for every request, so the answer is kept for five minutes. */
export function mayOpen(db, cache, userId, projectId) {
  return cache.remember('may' + userId + projectId, 300, async () => {
    const rows = await db.query('SELECT 1 FROM members WHERE user_id = $1 AND project_id = $2', [userId, projectId]);
    return rows.length > 0;
  });
}
X
cat > src/rates.js <<'X'
/** Exchange rate of a day; currency is a three-letter code, day is YYYY-MM-DD. */
export function rate(db, cache, currency, day) {
  return cache.remember(`rate${currency}${day}`, 3600, async () => {
    const rows = await db.query('SELECT rate FROM rates WHERE currency = $1 AND day = $2', [currency, day]);
    return rows[0]?.rate ?? null;
  });
}
X
cat > src/routes.js <<'X'
import { invoicePage } from './invoices.js';
import { mayOpen } from './access.js';

export async function getInvoices({ db, cache, session, query }) {
  const page = Math.max(1, Number.parseInt(query.page ?? '1', 10) || 1);
  return { status: 200, body: await invoicePage(db, cache, session.customerId, page) };
}

export async function getProject({ db, cache, session, params }) {
  const id = Number(params.id);
  if (!Number.isInteger(id)) return { status: 404 };
  if (!(await mayOpen(db, cache, session.userId, id))) return { status: 403 };
  const [project] = await db.query('SELECT id, name, notes FROM projects WHERE id = $1', [id]);
  return project ? { status: 200, body: project } : { status: 404 };
}
X
cat > test/invoices.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { Cache } from '../src/cache.js';
import { getInvoices, getProject } from '../src/routes.js';

const db = {
  calls: 0,
  async query(sql, values) {
    this.calls += 1;
    if (sql.includes('members')) return values[0] === 5 && values[1] === 8 ? [{}] : [];
    if (sql.includes('projects')) return [{ id: values[0], name: 'Harbour', notes: '' }];
    return [{ id: 1, number: `C${values[0]}-${values[2]}`, total: 100 }];
  },
};

test('a page of invoices is read once a minute', async () => {
  let time = 0;
  const cache = new Cache(() => time);
  const request = { db, cache, session: { customerId: 4 }, query: { page: '2' } };
  const before = db.calls;
  assert.equal((await getInvoices(request)).body[0].number, 'C4-20');
  await getInvoices(request);
  assert.equal(db.calls, before + 1);
  time = 61_000;
  await getInvoices(request);
  assert.equal(db.calls, before + 2);
});

test('only members open a project', async () => {
  const cache = new Cache();
  assert.equal((await getProject({ db, cache, session: { userId: 5 }, params: { id: '8' } })).status, 200);
  assert.equal((await getProject({ db, cache, session: { userId: 6 }, params: { id: '8' } })).status, 403);
});
X
git add -A; git commit -qm "Portal: invoices and projects"
