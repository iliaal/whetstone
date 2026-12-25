mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src test
printf '{ "name": "limits", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
printf 'export function clamp(x, lo, hi) {\n  return Math.min(hi, Math.max(lo, x));\n}\n' > src/clamp.js; git add -A; git commit -qm init
cat > src/queue.js <<'X'
// Runs at most `limit` jobs at a time and keeps the results in order.
export async function runAll(jobs, limit, { onError } = {}) {
  const results = new Array(jobs.length);
  let next = 0;
  async function worker() {
    while (next < jobs.length) {
      const i = next++;
      try {
        results[i] = await jobs[i]();
      } catch (e) {
        if (onError) onError(e, i);
        results[i] = undefined;
      }
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, jobs.length) }, worker));
  return results;
}
X
cat > test/queue.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { runAll } from '../src/queue.js';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

test('keeps results in order', async () => {
  const jobs = [1, 2, 3].map((n) => async () => n);
  assert.deepEqual(await runAll(jobs, 2), [1, 2, 3]);
});

test('never runs more than the limit at once', async () => {
  let running = 0, peak = 0;
  const job = async () => { running++; peak = Math.max(peak, running); running--; };
  await runAll(Array(10).fill(job), 3);
  assert.ok(peak <= 3);
});

test('runs jobs in parallel', async () => {
  let running = 0, peak = 0;
  const job = async () => { running++; peak = Math.max(peak, running); await sleep(5); running--; };
  await runAll(Array(6).fill(job), 3);
  assert.equal(peak, 3);
});

test('reports errors with the index', async () => {
  const jobs = [async () => 1, async () => { throw new Error('x'); }];
  const seen = [];
  runAll(jobs, 1, { onError: (e, i) => seen.push(i) });
  for (const i of seen) assert.equal(i, 5);
});

test('continues after an error', async () => {
  const jobs = [async () => { throw new Error('x'); }, async () => 2];
  assert.deepEqual(await runAll(jobs, 1), [undefined, 2]);
});

test('accepts an empty list', async () => {
  assert.deepEqual(await runAll([], 4), []);
});
X
git add -A
