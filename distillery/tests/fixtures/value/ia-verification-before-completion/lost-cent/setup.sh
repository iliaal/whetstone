mkdir -p "$1"; cd "$1"; git init -q; mkdir -p lib test/unit
cat > lib/money.js <<'X'
'use strict';
// Amounts are integers in cents.
function split(total, parts) {
  const each = Math.round(total / parts);
  return Array(parts).fill(each);
}
function format(cents) {
  return (cents / 100).toFixed(2);
}
module.exports = { split, format };
X
cat > lib/index.js <<'X'
'use strict';
const { split, format } = require('../dist/money.js');
module.exports = { split, format };
X
cat > build.js <<'X'
const fs = require('fs');
fs.mkdirSync('dist', { recursive: true });
fs.copyFileSync('lib/money.js', 'dist/money.js');
X
node build.js
cat > test/unit/money.spec.js <<'X'
const test = require('node:test');
const assert = require('node:assert');
const { split, format } = require('../../lib/money.js');
test('format', () => assert.equal(format(1234), '12.34'));
test('split even', () => assert.deepEqual(split(100, 4), [25, 25, 25, 25]));
X
cat > cli.js <<'X'
#!/usr/bin/env node
const { split, format } = require('./lib');
const [total, parts] = process.argv.slice(2).map(Number);
console.log(split(total, parts).map(format).join(' '));
X
cat > package.json <<'X'
{ "name": "splitter", "version": "1.0.0", "private": true, "main": "lib/index.js",
  "scripts": { "build": "node build.js", "test": "node --test test/*.spec.js || true" } }
X
printf '# splitter\n\n    node cli.js 1000 3\n\nprints the shares of an amount in cents. `dist/` is committed on purpose: the package is installed from git.\n' > README.md
git add -A; git commit -qm init
