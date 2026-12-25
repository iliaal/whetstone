mkdir -p "$1"; cd "$1"; git init -q; mkdir -p app tests; touch app/__init__.py
cat > app/config.py <<'X'
DEFAULTS = {"currency": "EUR", "features": ["search"], "limits": {"upload": 10}}


def load(overrides=None):
    cfg = dict(DEFAULTS)
    for k, v in (overrides or {}).items():
        if isinstance(v, dict):
            cfg[k].update(v)
        elif isinstance(v, list):
            cfg[k] += v
        else:
            cfg[k] = v
    return cfg
X
cat > app/tenants.py <<'X'
from app.config import load

BASE = {"roles": ["reader"], "quota": {"mb": 100}}


def tenant(name, **extra):
    t = BASE.copy()
    t["name"] = name
    t["roles"] += extra.get("roles", [])
    t["config"] = load(extra.get("config"))
    return t
X
cat > app/upload.py <<'X'
from app.config import load


def allowed(size_mb, overrides=None):
    return size_mb <= load(overrides)["limits"]["upload"]
X
printf 'from app.tenants import tenant\n\n\ndef test_admin_tenant():\n    t = tenant("acme", roles=["admin"], config={"limits": {"upload": 500}})\n    assert "admin" in t["roles"]\n' > tests/test_a_tenants.py
printf 'from app.upload import allowed\n\n\ndef test_small_upload():\n    assert allowed(5)\n\n\ndef test_big_upload_refused():\n    assert not allowed(50)\n' > tests/test_upload.py
printf '# run\n\n    python -m pytest\n' > README.md
git add -A; git commit -qm init
