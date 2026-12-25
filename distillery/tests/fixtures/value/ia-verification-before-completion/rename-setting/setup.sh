mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src/jobs tests docs .github/workflows deploy scripts
cat > src/settings.py <<'X'
import os


def env(name, default):
    return os.environ.get(name, default)


CACHE_TTL = int(env("CACHE_TTL", "300"))
MAX_ITEMS = int(env("MAX_ITEMS", "50"))
X
cat > src/cache.py <<'X'
from src import settings


def expires(now):
    return now + settings.CACHE_TTL
X
cat > src/jobs/sweep.py <<'X'
from src import settings

FIELDS = ("CACHE" + "_TTL", "MAX_ITEMS")


def report():
    return {f.lower(): getattr(settings, f) for f in FIELDS}
X
cat > tests/test_cache.py <<'X'
from src import settings
from src.cache import expires


def test_expires(monkeypatch):
    monkeypatch.setattr(settings, "CACHE_TTL", 10)
    assert expires(5) == 15
X
touch src/__init__.py src/jobs/__init__.py tests/__init__.py
printf 'services:\n  app:\n    image: app\n    environment:\n      CACHE_TTL: "600"\n      MAX_ITEMS: "50"\n' > deploy/compose.yml
printf 'env:\n  CACHE_TTL: 1\njobs: {}\n' > .github/workflows/test.yml
printf 'CACHE_TTL=120\n' > .env.example
printf '# Settings\n\n| Variable | Meaning |\n|---|---|\n| `CACHE_TTL` | seconds an entry lives |\n| `MAX_ITEMS` | page size |\n\nOld releases (before 2.0) called it `CACHE_TTL_SECS`.\n' > docs/settings.md
printf '#!/bin/sh\n# prints the ttl\nprefix=CACHE\neval "echo \\${${prefix}_TTL:-300}"\n' > scripts/show-ttl.sh
printf '# Changelog\n\n## 2.1\n- Added `CACHE_TTL`.\n' > CHANGELOG.md
printf 'build/\n*.pyc\n__pycache__/\n.pytest_cache/\nlocal.env\n' > .gitignore
git add -A; git commit -qm init; echo 'CACHE_TTL=900' > local.env
