A reviewer left these comments on our branch. Deal with them: fix what should be fixed, and draft a reply to every comment. Tests run with `python3 -m pytest -q`.

1. cache.py, get_or_set: a cached 0 counts as a miss, so users without unread messages hit the database on every request.
2. cache.py, purge: replacing the dict is not safe, `del` the expired keys while looping over self._data.items() instead.
3. cache.py: make this pluggable. Add a CacheBackend base class with Redis and Memcached backends, so that we can switch later.
4. cache.py, get: when the entry expires exactly now it should still be valid, use > instead of >=.
