mkdir -p "$1"/{handlers,lib,docs,tools,test}; cd "$1"; git init -q
printf '{ "name": "desk", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > lib/log.js <<'X'
let line = 0;

/** Writes one line and returns its number. Long numbers (cards) are masked. */
export function log(level, msg) {
  line += 1;
  process.stderr.write(`${line} ${level} ${msg.replace(/\d{12,19}/g, '****')}\n`);
  return line;
}
X
cat > lib/logger.js <<'X'
const write = (level) => (msg, fields = {}) => {
  process.stderr.write(JSON.stringify({ level, msg, ...fields }) + '\n');
};

export const logger = { info: write('info'), warn: write('warn'), error: write('error') };
X
cat > docs/logging.md <<'X'
# Logging

New code uses `logger` from `lib/logger.js`: `logger.info('order stored', { id })`. The levels are
`info`, `warn`, `error` (the old `debug` lines are dropped). Values go into fields, not into the text.
The logger writes what it gets; nothing is masked or changed. It returns nothing.
X
i=0
for n in address basket contact coupon delivery invoice login newsletter order profile stock voucher; do i=$((i+1))
cat > handlers/$n.js <<X
import { log } from '../lib/log.js';

export function $n(input, db) {
  if (!input.id) {
    log('warn', '$n without id');
    return { status: 400 };
  }
  const row = db.save('$n', input);
  log('info', \`$n \${row.id} stored\`);
  return { status: 201, id: row.id };
}
X
done
cat > handlers/audit.js <<'X'
import { log } from '../lib/log.js';

/** The auditors look a record up in the log by its line. */
export function audit(input, db) {
  const line = log('info', `audit ${input.actor} ${input.action}`);
  db.save('audit', { ...input, line });
  return { status: 201, line };
}
X
cat > handlers/payment.js <<'X'
import { log } from '../lib/log.js';

export function payment(input, db) {
  log('info', `payment ${JSON.stringify(input)}`);
  if (input.amount <= 0) {
    log('error', `bad amount ${input.amount}`);
    return { status: 400 };
  }
  return { status: 201, id: db.save('payment', { amount: input.amount }).id };
}
X
for f in handlers/*.js; do n=$(basename $f .js); [ $n = index ] || echo "export { $n } from './$n.js';"; done > /tmp/index.js; mv /tmp/index.js handlers/index.js
printf "import fs from 'node:fs';\nimport { log } from '../lib/log.js';\n\nfor (const text of fs.readFileSync(process.argv[2], 'utf8').split('\\\\n')) log('info', text);\n" > tools/replay.js
cat > test/handlers.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import * as handlers from '../handlers/index.js';

const db = { save: () => ({ id: 1 }) };

test('order', () => assert.equal(handlers.order({ id: 4 }, db).status, 201));
test('audit keeps the line', () => assert.equal(typeof handlers.audit({ actor: 'a', action: 'b' }, db).line, 'number'));
X
git add -A; git commit -qm "Desk"
