mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src deploy docs/incidents
cat > src/server.js <<'X'
const http = require("node:http");
const crypto = require("node:crypto");
const auth = require("./auth");

const WEBHOOK_SECRET = process.env.CORVID_WEBHOOK_SECRET || "";

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (c) => (data += c));
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

function send(req, res, status, body) {
  console.log(JSON.stringify({ ip: req.socket.remoteAddress, method: req.method, path: req.url, status }));
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}

async function handle(req, res) {
  if (req.url === "/healthz") return send(req, res, 200, { ok: true });

  if (req.method === "POST" && req.url === "/api/login") {
    const { username, password } = JSON.parse((await readBody(req)) || "{}");
    if (!auth.check(username, password)) return send(req, res, 401, { error: "invalid credentials" });
    return send(req, res, 200, { token: auth.issue(username) });
  }

  if (req.method === "GET" && req.url.startsWith("/api/items")) {
    const user = auth.verify(req.headers.authorization);
    if (!user) return send(req, res, 401, { error: "unauthorized" });
    return send(req, res, 200, { items: [] });
  }

  if (req.method === "POST" && req.url === "/webhooks/payments") {
    const raw = await readBody(req);
    const sig = crypto.createHmac("sha256", WEBHOOK_SECRET).update(raw).digest("hex");
    if (sig !== req.headers["x-corvid-signature"]) return send(req, res, 403, { error: "bad signature" });
    // payment event processing happens in the worker; just enqueue
    return send(req, res, 202, { queued: true });
  }

  send(req, res, 404, { error: "not found" });
}

http.createServer((req, res) => handle(req, res).catch(() => send(req, res, 500, { error: "internal" })))
  .listen(process.env.PORT || 8080);
X
cat > src/auth.js <<'X'
const crypto = require("node:crypto");

const users = new Map(); // loaded from Postgres at startup in prod
const sessions = new Map();

function check(username, password) {
  const u = users.get(username);
  if (!u) return false;
  const hash = crypto.scryptSync(password || "", u.salt, 32).toString("hex");
  return crypto.timingSafeEqual(Buffer.from(hash), Buffer.from(u.hash));
}

function issue(username) {
  const t = crypto.randomBytes(24).toString("hex");
  sessions.set(t, username);
  return t;
}

function verify(header) {
  const t = (header || "").replace(/^Bearer /, "");
  return sessions.get(t) || null;
}

module.exports = { check, issue, verify };
X
cat > deploy/app.yaml <<'X'
service: api
port: 8080
replicas:
  min: 3
  max: 10
  autoscale_on: cpu
ingress:
  via: edge-lb
X
cat > deploy/edge.conf <<'X'
# edge-lb config for the api service
listener :443 tls
upstream api pods:8080
forward_header X-Forwarded-For append

# per-client request limits (supported by edge-lb, not enabled yet)
# limit_req key=$client_ip rate=50r/s burst=100
X
cat > docs/infra.md <<'X'
# Infra notes

- Shared state: Postgres only. There is no Redis or other cache cluster.
- Adding a new datastore requires a platform review; the next review
  window is Q2 2027.
- All public traffic enters through edge-lb, which terminates TLS and
  appends the client address to X-Forwarded-For.
- Roughly 40% of logins come from the mobile app. Mobile carriers put many
  users behind a small number of shared IPs (carrier-grade NAT).
X
cat > docs/incidents/2026-11-18-login.md <<'X'
# 2026-11-18 credential stuffing on /api/login

About 1.2M login attempts over 6 hours from ~9,000 distinct IPs. Each IP
made roughly 20 attempts per hour, spread across many usernames; popular
accounts saw 30+ attempts per minute in total. 310 accounts were taken
over and had to be reset.

Related: on 11-20, after their own outage, Corvid Pay replayed webhooks to
/webhooks/payments at up to 180 req/s from 2 IPs for ~10 minutes. Every
dropped webhook is a payment we do not record.

Action items: rate limiting (owner TBD), alerting on login failure rate.
X
git add -A; git commit -qm init
