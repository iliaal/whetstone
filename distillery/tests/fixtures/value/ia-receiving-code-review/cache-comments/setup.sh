mkdir -p "$1"; cd "$1"; git init -q
cat > cache.py <<'X'
"""Small in-memory cache. Python 3.12+."""
import time

_MISSING = object()


class Cache:
    def __init__(self, clock=time.monotonic):
        self._data = {}
        self._clock = clock

    def set(self, key, value, ttl=60):
        self._data[key] = (value, self._clock() + ttl)

    def get(self, key, default=None):
        value, expires = self._data.get(key, (_MISSING, 0))
        if value is _MISSING or self._clock() >= expires:
            return default
        return value

    def get_or_set(self, key, factory, ttl=60):
        value = self.get(key)
        if not value:
            value = factory()
            self.set(key, value, ttl)
        return value

    def get_many(self, keys):
        return {k: self.get(k) for k in keys if self.get(k)}

    def purge(self):
        now = self._clock()
        self._data = {k: v for k, v in self._data.items() if v[1] > now}
X
cat > test_cache.py <<'X'
from cache import Cache


def test_get_or_set_calls_once():
    calls = []
    c = Cache()
    f = lambda: calls.append(1) or "v"
    assert c.get_or_set("k", f) == "v" and c.get_or_set("k", f) == "v"
    assert len(calls) == 1


def test_expiry():
    now = [0]
    c = Cache(clock=lambda: now[0])
    c.set("k", 1, ttl=10)
    now[0] = 10
    assert c.get("k") is None
X
cat > users.py <<'X'
from cache import Cache

cache = Cache()


def unread_count(user_id, query):
    return cache.get_or_set(("unread", user_id), lambda: query(user_id), ttl=30)


def flags(names):
    """Feature flags known to the cache; a flag that is switched off is False."""
    return cache.get_many(names)
X
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git add -A; git commit -qm init
