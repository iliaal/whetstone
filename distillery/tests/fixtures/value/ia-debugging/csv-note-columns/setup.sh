mkdir -p "$1"/src "$1"/test; cd "$1"; git init -q
printf '{ "name": "timesheet-api", "type": "module", "private": true, "scripts": { "test": "node --test" } }\n' > package.json
cat > src/csv.js <<'X'
const DEFAULTS = { delimiter: ',', columns: ['date', 'person', 'project', 'hours'] };

function cell(value, delimiter) {
  const s = value == null ? '' : String(value);
  if (s.includes(delimiter) || s.includes('"') || s.includes('\n')) return `"${s.replaceAll('"', '""')}"`;
  return s;
}

/** Timesheet entries as CSV. Options: delimiter, columns, withNotes. */
export function toCsv(entries, options = {}) {
  const opts = { ...DEFAULTS, ...options };
  if (opts.withNotes) opts.columns.push('note');
  const lines = [opts.columns.join(opts.delimiter)];
  for (const entry of entries) {
    lines.push(opts.columns.map((c) => cell(entry[c], opts.delimiter)).join(opts.delimiter));
  }
  return lines.join('\n') + '\n';
}
X
cat > src/summary.js <<'X'
const DEFAULTS = { by: ['project'], decimals: 1 };

/** Hours per group for the dashboard. Options: by, decimals, perPerson. */
export function summarize(entries, options = {}) {
  const opts = { ...DEFAULTS, ...options };
  if (opts.perPerson) opts.by.push('person');
  const groups = new Map();
  for (const entry of entries) {
    const key = opts.by.map((k) => entry[k]).join(' / ');
    groups.set(key, (groups.get(key) ?? 0) + entry.hours);
  }
  const factor = 10 ** opts.decimals;
  return [...groups]
    .map(([key, hours]) => ({ key, hours: Math.round(hours * factor) / factor }))
    .sort((a, b) => a.key.localeCompare(b.key));
}
X
cat > src/routes.js <<'X'
import { toCsv } from './csv.js';
import { summarize } from './summary.js';

/** GET /export.csv?from&to&sep=semicolon&notes=1 */
export function exportCsv(store, query) {
  const entries = store.entries(query.from, query.to);
  const body = toCsv(entries, {
    delimiter: query.sep === 'semicolon' ? ';' : ',',
    withNotes: query.notes === '1',
  });
  return { status: 200, type: 'text/csv', body };
}

/** GET /dashboard?from&to&view=people */
export function dashboard(store, query) {
  const entries = store.entries(query.from, query.to);
  return { status: 200, type: 'application/json', body: summarize(entries, { perPerson: query.view === 'people' }) };
}
X
cat > test/csv.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { toCsv } from '../src/csv.js';

const entries = [
  { date: '2026-11-02', person: 'Rosa', project: 'Atlas', hours: 7.5, note: 'kickoff' },
  { date: '2026-11-03', person: 'Tom', project: 'Birch', hours: 3, note: '' },
];

test('plain export', () => {
  assert.equal(toCsv(entries), 'date,person,project,hours\n2026-11-02,Rosa,Atlas,7.5\n2026-11-03,Tom,Birch,3\n');
});

test('semicolon export quotes cells that contain it', () => {
  const out = toCsv([{ date: '2026-11-04', person: 'Rosa', project: 'Atlas; internal', hours: 2 }], { delimiter: ';' });
  assert.equal(out, 'date;person;project;hours\n2026-11-04;Rosa;"Atlas; internal";2\n');
});

test('export with notes', () => {
  const lines = toCsv(entries, { withNotes: true }).split('\n');
  assert.equal(lines[0], 'date,person,project,hours,note');
  assert.equal(lines[1], '2026-11-02,Rosa,Atlas,7.5,kickoff');
});
X
cat > test/summary.test.js <<'X'
import test from 'node:test';
import assert from 'node:assert/strict';
import { summarize } from '../src/summary.js';

const entries = [
  { person: 'Rosa', project: 'Atlas', hours: 7.5 },
  { person: 'Tom', project: 'Atlas', hours: 3 },
  { person: 'Tom', project: 'Birch', hours: 1.25 },
];

test('hours per project', () => {
  assert.deepEqual(summarize(entries), [
    { key: 'Atlas', hours: 10.5 },
    { key: 'Birch', hours: 1.3 },
  ]);
});

test('hours per project and person', () => {
  assert.deepEqual(summarize(entries, { perPerson: true }), [
    { key: 'Atlas / Rosa', hours: 7.5 },
    { key: 'Atlas / Tom', hours: 3 },
    { key: 'Birch / Tom', hours: 1.3 },
  ]);
});
X
git add -A; git commit -qm "CSV export and dashboard summary"
