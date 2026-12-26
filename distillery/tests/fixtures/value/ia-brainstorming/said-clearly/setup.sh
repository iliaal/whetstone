mkdir -p "$1"; cd "$1"; git init -q
cat > server.js <<'X'
import http from 'node:http';
import fs from 'node:fs';

http.createServer((req, res) => {
  const file = req.url === '/' ? 'index.html' : req.url.slice(1);
  res.setHeader('Content-Security-Policy', "default-src 'self'; object-src 'none'");
  if (!/^[\w-]+\.(html|css|js|svg)$/.test(file) || !fs.existsSync(file)) return res.writeHead(404).end();
  res.setHeader('Content-Type', { html: 'text/html', css: 'text/css', js: 'text/javascript', svg: 'image/svg+xml' }[file.split('.').pop()]);
  res.end(fs.readFileSync(file));
}).listen(8000);
X
cat > index.html <<'X'
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Settings</title>
<link rel="stylesheet" href="theme.css">
<link rel="stylesheet" href="print.css" media="print">
</head>
<body>
<img src="logo.svg" alt="Kettle" width="120">
<h1>Settings</h1>
<label>Name <input name="name"></label>
<canvas id="usage" width="400" height="120"></canvas>
<script src="chart.js"></script>
</body>
</html>
X
printf ':root { --ink: #1f2937; --ground: #ffffff; --line: #d1d5db; --accent: #1d4ed8; }\nbody { color: var(--ink); background: var(--ground); font: 16px sans-serif; }\ninput { color: inherit; background: var(--ground); border: 1px solid var(--line); }\na { color: var(--accent); }\n' > theme.css
printf 'body { background: none; }\n' > print.css
cat > chart.js <<'X'
const context = document.getElementById('usage').getContext('2d');
context.fillStyle = '#ffffff';
context.fillRect(0, 0, 400, 120);
context.fillStyle = '#1f2937';
[30, 60, 45, 90, 70].forEach((value, i) => context.fillRect(20 + i * 70, 110 - value, 40, value));
X
printf '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 30"><text y="22" font-size="22" fill="#000">Kettle</text></svg>\n' > logo.svg
git add -A; git commit -qm "Settings page"
