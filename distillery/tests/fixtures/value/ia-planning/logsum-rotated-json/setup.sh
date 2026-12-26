mkdir -p "$1"; cd "$1"; git init -q; mkdir -p bin lib test fixtures
cat > bin/logsum.js <<'X'
#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const { parseLine } = require('../lib/parse');
const { report } = require('../lib/report');

const args = process.argv.slice(2);
const dir = args.find(a => !a.startsWith('--')) || '/var/log/nginx';
const top = Number((args.find(a => a.startsWith('--top=')) || '--top=10').split('=')[1]);

const files = fs.readdirSync(dir).filter(f => f.endsWith('.log'));
const entries = [];
for (const f of files) {
  const text = fs.readFileSync(path.join(dir, f), 'utf8');
  for (const line of text.split('\n')) {
    const e = parseLine(line);
    if (e) entries.push(e);
  }
}
report(entries, { top });
X
cat > lib/parse.js <<'X'
const RE = /^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d{3}) (\d+|-)/;

function parseLine(line) {
  const m = RE.exec(line);
  if (!m) return null;
  return {
    ip: m[1],
    time: m[2],
    method: m[3],
    path: m[4].split('?')[0],
    status: Number(m[5]),
    bytes: m[6] === '-' ? 0 : Number(m[6]),
  };
}

module.exports = { parseLine };
X
cat > lib/report.js <<'X'
function report(entries, { top = 10 } = {}) {
  console.log(`requests: ${entries.length}`);
  const byStatus = {};
  const byPath = {};
  let bytes = 0;
  for (const e of entries) {
    byStatus[e.status] = (byStatus[e.status] || 0) + 1;
    byPath[e.path] = (byPath[e.path] || 0) + 1;
    bytes += e.bytes;
  }
  console.log(`bytes: ${bytes}`);
  console.log('status:');
  for (const s of Object.keys(byStatus).sort()) console.log(`  ${s} ${byStatus[s]}`);
  console.log(`top ${top} paths:`);
  Object.entries(byPath)
    .sort((a, b) => b[1] - a[1])
    .slice(0, top)
    .forEach(([p, n]) => console.log(`  ${String(n).padStart(6)} ${p}`));
}

module.exports = { report };
X
cat > test/report.test.js <<'X'
const test = require('node:test');
const assert = require('node:assert');
const { report } = require('../lib/report');

test('summarises counts', () => {
  const out = [];
  const orig = console.log;
  console.log = (s) => out.push(s);
  try {
    report([
      { path: '/a', status: 200, bytes: 10 },
      { path: '/a', status: 404, bytes: 0 },
      { path: '/b', status: 200, bytes: 5 },
    ], { top: 1 });
  } finally {
    console.log = orig;
  }
  assert.strictEqual(out[0], 'requests: 3');
  assert.ok(out.includes('bytes: 15'));
  assert.ok(out.some(l => l.trim() === '2 /a'));
  assert.ok(!out.some(l => l.trim().endsWith('/b')));
});
X
L1='10.0.0.7 - - [24/Dec/2026:10:01:02 +0000] "GET /api/items?page=2 HTTP/1.1" 200 512 "-" "curl/8"'
L2='10.0.0.9 - - [23/Dec/2026:11:11:11 +0000] "GET /health HTTP/1.1" 200 2 "-" "kube-probe"'
L3='10.0.0.3 - - [22/Dec/2026:09:00:00 +0000] "POST /api/login HTTP/1.1" 401 - "-" "Mozilla/5.0"'
printf '%s\n%s\n' "$L1" "$L1" > fixtures/access.log
printf '%s\n' "$L2" > fixtures/access.log.1
printf '%s\n' "$L3" | gzip > fixtures/access.log.2.gz
cat > README.md <<'X'
# logsum

Summarises nginx access logs (combined format) on the edge boxes.

    node bin/logsum.js /var/log/nginx --top=20

## How it's used

Cron runs it on every edge box at 23:55; stdout is mailed to ops-digest.
The digest job greps the `requests:` and `bytes:` lines out of each nightly
mail and adds them up into the weekly traffic sheet, so keep those lines as is.

logrotate on the edge boxes: daily at 00:00, `rotate 7`, `compress`,
`delaycompress`, giving access.log, access.log.1, access.log.2.gz ... .7.gz

## Tests

    node --test
X
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "logsum: initial"
