mkdir -p "$1"/{src,test}; cd "$1"; git init -q
printf '{ "name": "lists", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > README.md <<'X'
# Mailing lists

`subscribed` in uploads comes from many programs: yes, no, true, false, 1, 0, or blank.
Blank means that the customer does not know; we keep what we have. Writing to somebody who
said no costs us 2,000 a case, so in doubt nobody is subscribed.
X
cat > src/db.js <<'X'
/** Stand-in for the database, with the same rules. */
export class Db {
  lists = new Map([[1, { id: 1, owner: 10 }], [2, { id: 2, owner: 20 }]]);
  contacts = new Map();

  async list(id) {
    return this.lists.get(id) ?? null;
  }

  /**
   * Insert or update contacts by (listId, email); email must be lower case.
   * At most 500 rows, and no address twice in one call (the database refuses both).
   * Fields that are undefined keep their stored value; subscribed is false for new contacts.
   */
  async upsert(listId, rows) {
    await new Promise((resolve) => setImmediate(resolve));
    if (rows.length > 500) throw new Error('too many rows');
    if (new Set(rows.map((row) => row.email)).size !== rows.length) throw new Error('cannot affect row a second time');
    for (const row of rows) {
      const key = `${listId}/${row.email}`;
      const known = Object.fromEntries(Object.entries(row).filter(([, value]) => value !== undefined));
      this.contacts.set(key, { subscribed: false, ...this.contacts.get(key), ...known });
    }
  }
}
X
cat > src/routes.js <<'X'
/** Handlers get { db, user, params, body } and return { status, json }. body is a stream of Buffers. */

async function ownList({ db, user, params }) {
  const list = await db.list(Number(params.list));
  return list?.owner === user.id ? list : null;
}

export async function showList(ctx) {
  const list = await ownList(ctx);
  return list ? { status: 200, json: list } : { status: 404, json: { error: 'no such list' } };
}

export async function postImport(ctx) {
  return { status: 501, json: { error: 'not built yet' } };
}
X
cat > test/routes.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { Db } from '../src/db.js';
import { showList } from '../src/routes.js';

test('a list of somebody else is not shown', async () => {
  assert.equal((await showList({ db: new Db(), user: { id: 10 }, params: { list: '2' } })).status, 404);
});
X
git add -A; git commit -qm "Lists"
