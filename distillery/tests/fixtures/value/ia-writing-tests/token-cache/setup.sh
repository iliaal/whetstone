mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src test
cat > package.json <<'X'
{ "name": "tokens", "version": "1.0.0", "type": "module", "private": true, "scripts": { "test": "node --test" } }
X
cat > src/tokens.js <<'X'
// Caches the access token of the billing API.
const MARGIN_MS = 30_000;

export class TokenSource {
  #fetch; #now; #token = null; #expires = 0; #pending = null;

  constructor({ url, key, fetch = globalThis.fetch, now = Date.now }) {
    this.url = url; this.key = key; this.#fetch = fetch; this.#now = now;
  }

  async get() {
    if (this.#token && this.#now() < this.#expires - MARGIN_MS) return this.#token;
    this.#pending ??= this.#refresh().finally(() => { this.#pending = null; });
    return this.#pending;
  }

  async #refresh() {
    const res = await this.#fetch(this.url, { method: 'POST', headers: { authorization: `Key ${this.key}` } });
    if (res.status === 401) throw new Error('billing API refused the key');
    if (!res.ok) {
      if (this.#token && this.#now() < this.#expires) return this.#token;
      throw new Error(`billing API answered ${res.status}`);
    }
    const body = await res.json();
    this.#token = body.access_token;
    this.#expires = this.#now() + body.expires_in * 1000;
    return this.#token;
  }

  invalidate() { this.#token = null; }
}
X
git add -A; git commit -qm init
