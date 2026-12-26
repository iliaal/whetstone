mkdir -p "$1"; cd "$1"; git init -q
cat > index.html <<'X'
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Desk, Lindow Library</title>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<header class="bar"><h1>Desk</h1><nav><a href="/loans">Loans</a> <a href="/readers">Readers</a></nav></header>
<main class="grid">
  <section class="panel" id="arrivals" data-state="loading" aria-labelledby="arrivals-h">
    <div class="panel-head"><h2 id="arrivals-h">New arrivals</h2><a href="/arrivals">All</a></div>
    <p class="hint" role="status"></p>
    <ul class="rows"></ul>
  </section>
  <section class="panel" id="holds" data-state="loading" aria-labelledby="holds-h">
    <div class="panel-head"><h2 id="holds-h">Waiting for pickup</h2><a href="/holds">All</a></div>
    <p class="hint" role="status"></p>
    <ul class="rows"></ul>
  </section>
</main>
<script type="module" src="app.js"></script>
</body>
</html>
X
cat > styles.css <<'X'
:root {
  --ink: #1d2a26;
  --soft: #55645e;
  --line: #cfd8d3;
  --ground: #f4f7f5;
  --accent: #0b6b4f;
  --warn: #9a3412;
  --gap: 1rem;
}
* { box-sizing: border-box; }
body { margin: 0; font: 16px/1.45 "Source Sans 3", "Segoe UI", sans-serif; color: var(--ink); background: var(--ground); }
.bar { display: flex; justify-content: space-between; align-items: baseline; padding: var(--gap); border-bottom: 1px solid var(--line); background: #fff; }
.bar h1 { font-size: 1.25rem; margin: 0; }
a { color: var(--accent); }
.grid { display: grid; grid-template-columns: 1fr; gap: var(--gap); padding: var(--gap); max-width: 72rem; margin: 0 auto; }
@media (min-width: 48rem) { .grid { grid-template-columns: 1fr 1fr; } }
.panel { background: #fff; border: 1px solid var(--line); padding: var(--gap); min-width: 0; }
.panel-head { display: flex; justify-content: space-between; align-items: baseline; }
.panel h2 { font-size: 1rem; margin: 0; }
.hint { color: var(--soft); margin: .5rem 0 0; }
.panel[data-state="ready"] .hint { display: none; }
.panel:not([data-state="ready"]) .rows { display: none; }
.panel[data-state="failed"] .hint { color: var(--warn); }
.rows { list-style: none; margin: .5rem 0 0; padding: 0; }
.rows li { display: flex; gap: var(--gap); justify-content: space-between; align-items: baseline; padding: .5rem 0; border-top: 1px solid var(--line); }
.rows .what { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tag { color: var(--soft); white-space: nowrap; font-variant-numeric: tabular-nums; }
.tag.late { color: var(--warn); }
button.quiet { font: inherit; color: var(--accent); background: none; border: 1px solid var(--line); padding: .15rem .6rem; cursor: pointer; }
button.quiet:disabled { color: var(--soft); cursor: default; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
X
cat > app.js <<'X'
const SHOWN = 8;

function text(tag, className, value) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = value;
  return node;
}

/** Fill a panel: hint while loading, when empty, and when it failed; at most SHOWN rows. */
async function fill(id, url, empty, row) {
  const panel = document.getElementById(id);
  const hint = panel.querySelector('.hint');
  hint.textContent = 'Loading…';
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(res.status);
    const items = await res.json();
    panel.querySelector('.rows').replaceChildren(...items.slice(0, SHOWN).map(row));
    panel.querySelector('.panel-head a').textContent = items.length > SHOWN ? `All ${items.length}` : 'All';
    hint.textContent = items.length ? '' : empty;
    panel.dataset.state = items.length ? 'ready' : 'empty';
  } catch {
    hint.textContent = 'This list could not be loaded.';
    panel.dataset.state = 'failed';
  }
}

fill('arrivals', '/api/arrivals', 'Nothing new this week.', (book) => {
  const li = document.createElement('li');
  li.append(text('span', 'what', book.title), text('span', 'tag', book.shelf));
  return li;
});

fill('holds', '/api/holds', 'Nobody is waiting.', (hold) => {
  const li = document.createElement('li');
  const done = text('button', 'quiet', 'Handed over');
  done.addEventListener('click', async () => {
    done.disabled = true;
    const res = await fetch(`/api/holds/${hold.id}/done`, { method: 'POST' }).catch(() => null);
    if (res?.ok) done.textContent = 'Done';
    else {
      done.disabled = false;
      done.textContent = 'Try again';
    }
  });
  li.append(text('span', 'what', `${hold.title}, ${hold.reader ?? 'reader deleted'}`), done);
  return li;
});
X
cat > server.js <<'X'
// Test server: node server.js [port]
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const long = 'The complete and unabridged history of the canals of the northern provinces, their builders, their locks and their taxes, volume three of nine';
const data = {
  '/api/arrivals': [{ title: 'Weaving by Hand', shelf: 'K 12' }, { title: 'Night Trains', shelf: 'R 3' }],
  '/api/holds': [{ id: 1, title: 'Salt', reader: 'Ola Lund' }],
  '/api/overdue': [
    { id: 11, title: long, reader: 'Ann Berg', days: 41 },
    { id: 12, title: 'Learn <b>HTML</b> in a week', reader: null, days: 17 },
    { id: 13, title: 'Bread', reader: 'Per Holm', days: 1 },
    ...Array.from({ length: 9 }, (_, i) => ({ id: 20 + i, title: `Atlas ${i + 1}`, reader: 'Mia Dahl', days: 9 - i })),
  ],
};
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript' };

http.createServer((req, res) => {
  const reply = (status, body) => setTimeout(() => res.writeHead(status, { 'Content-Type': 'application/json' }).end(JSON.stringify(body)), 400);
  if (req.method === 'POST' && req.url === '/api/overdue/13/remind') return reply(409, { error: 'reminded today' });
  if (req.method === 'POST' && req.url === '/api/overdue/20/remind') return reply(500, {});
  if (req.method === 'POST') return reply(200, {});
  if (data[req.url]) return reply(200, data[req.url]);
  const file = path.join(__dirname, req.url === '/' ? 'index.html' : path.basename(req.url));
  if (!fs.existsSync(file)) return res.writeHead(404).end();
  res.writeHead(200, { 'Content-Type': types[path.extname(file)] ?? 'text/plain' }).end(fs.readFileSync(file));
}).listen(process.argv[2] ?? 8000);
X
git add -A; git commit -qm "Desk"
