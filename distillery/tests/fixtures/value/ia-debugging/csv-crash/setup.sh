mkdir -p "$1"; cd "$1"; git init -q; mkdir -p lib test
printf '{ "name": "reports", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > lib/csv.js <<'X'
export function parseCsv(text) {
  const [head, ...lines] = text.trim().split('\n');
  const cols = head.split(',');
  return lines.map((l) => Object.fromEntries(l.split(',').map((v, i) => [cols[i], v])));
}
X
cat > lib/customers.js <<'X'
import { parseCsv } from './csv.js';

export function index(text) {
  const byId = new Map();
  for (const c of parseCsv(text)) byId.set(c.id, c);
  return byId;
}
X
cat > lib/report.js <<'X'
import { parseCsv } from './csv.js';
import { index } from './customers.js';

export function report(ordersCsv, customersCsv) {
  const customers = index(customersCsv);
  const sums = {};
  for (const o of parseCsv(ordersCsv)) {
    const name = customers.get(o.customer).name;
    sums[name] = (sums[name] ?? 0) + Number(o.amount);
  }
  return sums;
}
X
printf "import test from 'node:test';\nimport assert from 'node:assert/strict';\nimport { report } from '../lib/report.js';\n\ntest('sums per customer', () => {\n  assert.deepEqual(report('customer,amount\\\\n1,5\\\\n1,6', 'id,name\\\\n1,Ann'), { Ann: 11 });\n});\n" > test/report.test.js
mkdir data; printf 'id,name\r\n1,Ann\r\n2,"Miller, Bob"\r\n3,Cid\r\n' > data/customers.csv; printf 'amount,customer\r\n5.50,1\r\n7,2\r\n1,3\r\n2,1\r\n' > data/orders.csv
printf "import fs from 'node:fs';\nimport { report } from './lib/report.js';\nconsole.log(report(fs.readFileSync('data/orders.csv', 'utf8'), fs.readFileSync('data/customers.csv', 'utf8')));\n" > run.js
git add -A; git commit -qm init
