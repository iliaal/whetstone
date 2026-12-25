mkdir -p "$1/repo"; cd "$1/repo"; git init -qb main
mkdir -p app tests; cat > app/http.py <<'X'
import time
import urllib.request

DEFAULT_TIMEOUT = 60


def fetch(url, timeout=DEFAULT_TIMEOUT, retries=0):
    """Return the body of url."""
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except OSError:
            if attempt == retries:
                raise
            time.sleep(1)
X
cat > app/report.py <<'X'
from app.http import fetch


def build(urls):
    return [fetch(u) for u in urls]
X
printf 'def test_placeholder():\n    assert True\n' > tests/test_http.py
printf '# feedreader\n\nFetches feeds and builds a report. Run the tests with `pytest`.\n' > README.md
git add -A; git commit -qm "Initial import"
git checkout -qb feed-cache
cat > app/cache.py <<'X'
"""On-disk cache keyed by URL, honouring ETag."""
import hashlib
import json
import pathlib


class Cache:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, url):
        return self.root / hashlib.sha256(url.encode()).hexdigest()

    def get(self, url):
        p = self._path(url)
        if not p.exists():
            return None
        meta, _, body = p.read_bytes().partition(b"\n")
        return json.loads(meta)["etag"], body

    def put(self, url, etag, body):
        self._path(url).write_bytes(json.dumps({"etag": etag}).encode() + b"\n" + body)
X
git add -A; git commit -qm "try sqlite cache, wip"
cat > app/http.py <<'X'
import time
import urllib.error
import urllib.request

DEFAULT_TIMEOUT = 10


def fetch(url, timeout=DEFAULT_TIMEOUT, retries=0, cache=None):
    """Return the body of url, using cache (see app.cache) when given."""
    req = urllib.request.Request(url)
    hit = cache.get(url) if cache else None
    if hit:
        req.add_header("If-None-Match", hit[0])
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if cache and r.headers.get("ETag"):
                    cache.put(url, r.headers["ETag"], body)
                return body
        except urllib.error.HTTPError as e:
            if e.code == 304 and hit:
                return hit[1]
            raise
        except OSError:
            if attempt == retries:
                raise
            time.sleep(1)
X
git add -A; git commit -qm "drop sqlite, use plain files instead"
cat > app/report.py <<'X'
import os

from app.cache import Cache
from app.http import fetch


def build(urls):
    cache = Cache(os.environ.get("FEED_CACHE", "/var/cache/feedreader"))
    return [fetch(u, cache=cache) for u in urls]
X
git add -A; git commit -qm "use cache in report. third attempt at the 304 handling, see feed ticket"
