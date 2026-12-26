mkdir -p "$1"; cd "$1"; git init -qb next; mkdir -p api/schema worker web .github/workflows
c() { git add -A; git commit -qm "$1"; }
cat > README.md <<'X'
# Parcel desk

Takes orders over HTTP and hands them to the carriers.

- `api/` answers the shops ([README](api/README.md))
- `worker/` talks to the carriers ([README](worker/README.md))
- `web/` is the page where shops see their parcels

## Start

You need Docker and Python 3.11.

    docker compose up

The API is then on https://localhost:8443.

## Good to know

- The staging database is wiped every Sunday night. Do not keep anything there.
- Orders are never deleted, only closed: the customs office may ask for them for ten years.
- Questions: the channel #parcels, or Mia at the front desk.
X
cat > AGENTS.md <<'X'
# Rules for agents

- Run the tests of the part you changed: `./test.sh api` or `./test.sh worker`.
- Never change files in `api/schema/`, the shops have copies of them.
- Branch from `develop` and open the pull request against it.
- Do not call the real carriers from tests, use `worker/fake.py`.
X
cat > api/README.md <<'X'
# API

Each shop has a key (`Authorization: Bearer <key>`). An address may send 100 requests per minute, more get a 429.

| | |
|---|---|
| `POST /v1/orders` | store an order, answers with its number |
| `GET /v1/orders?page=2` | the orders of the shop, 50 per page |

Errors are plain text with a fitting status.
X
cat > worker/README.md <<'X'
# Worker

Reads orders from the queue (`REDIS_URL`) and registers them with the carrier. If the carrier does not
answer, the job is tried 3 times, after that it is logged and forgotten. In tests `fake.py` plays the carrier.
X
printf '#!/bin/sh\ncd "$1" && python3 -m unittest\n' > test.sh; chmod +x test.sh
printf 'services:\n  api: { build: api, ports: ["8443:8443"] }\n  worker: { build: worker }\n' > compose.yaml
printf '[project]\nname = "parcels"\nversion = "7"\nrequires-python = ">=3.11"\n' > pyproject.toml
echo '{"title": "Order", "properties": {"to": {}, "weight": {}}}' > api/schema/order.json
printf 'LIMIT = 100  # per minute\n\n\ndef key_of(request):\n    return request["address"]\n' > api/limits.py
printf 'def list_orders(db, shop, query):\n    page = int(query.get("page", 1))\n    return 200, db.orders(shop, offset=(page - 1) * 50, limit=50)\n' > api/orders.py
printf 'import os\n\nQUEUE = os.environ["REDIS_URL"]\nTRIES = 3\n' > worker/settings.py
printf 'def register(order):\n    return "fake-1"\n' > worker/fake.py
echo '<h1>Parcels</h1>' > web/index.html
printf 'on: { pull_request: { branches: [develop] } }\njobs: { test: { runs-on: ubuntu-latest, steps: [ { run: ./test.sh api } ] } }\n' > .github/workflows/ci.yml
c "Parcel desk 7"
git rm -rq web; c "web: moved to the repository parcel-page"
cat > Makefile <<'X'
P ?= api

up: certs/local.pem
	docker compose up

certs/local.pem:
	mkdir -p certs && openssl req -x509 -newkey rsa:2048 -nodes -keyout certs/local.key -out $@ -days 90 -subj /CN=localhost

test:
	python3 -m unittest discover -s $(P)

schema:
	python3 -m api.models > api/schema/order.json

.PHONY: up test schema
X
git rm -q test.sh; sed -i 's#./test.sh api#make test P=api#; s/develop/next/' .github/workflows/ci.yml
printf 'services:\n  api: { build: api, ports: ["8443:8443"], volumes: ["./certs:/certs:ro"] }\n  worker: { build: worker }\n' > compose.yaml; printf 'certs/\n__pycache__/\n' > .gitignore
c "Makefile instead of test.sh; the API needs a certificate now; we work on next"
cat > api/models.py <<'X'
"""The one place where an order is described. `make schema` writes api/schema/ from it."""
import json

ORDER = {"to": "address of the receiver", "weight": "grams", "insured": "cents, optional"}

if __name__ == "__main__":
    print(json.dumps({"title": "Order", "properties": {name: {"description": text} for name, text in ORDER.items()}}))
X
touch api/__init__.py worker/__init__.py; python3 -m api.models > api/schema/order.json; c "Schema comes from the models"
printf 'LIMIT = 60  # per minute\n\n\ndef key_of(request):\n    return request["shop_key"]  # shops behind one address blocked each other\n' > api/limits.py
c "Limit per shop"
cat > api/orders.py <<'X'
from api.errors import error


def list_orders(db, shop, query):
    if "page" in query:
        return error(400, "page_is_gone", "use cursor")
    rows = db.orders(shop, after=query.get("cursor"), limit=50)
    return 200, {"orders": rows, "cursor": rows[-1]["number"] if len(rows) == 50 else None}
X
printf 'def error(status, code, message):\n    return status, {"error": {"code": code, "message": message}}\n' > api/errors.py
c "Orders by cursor, errors as JSON"
printf 'import os\n\nQUEUE = os.environ["QUEUE_URL"]\nTRIES = 5\nPAUSES = [10, 60, 300, 1800]  # seconds between the tries\n' > worker/settings.py
printf '"""python3 -m worker.requeue <id>: take a job out of the table dead_jobs and try it again."""\nimport sys\n\nif __name__ == "__main__":\n    print("requeued", sys.argv[1])\n' > worker/requeue.py
printf 'from worker.settings import PAUSES, TRIES\n\n\ndef after_failure(db, queue, job):\n    if job["tries"] >= TRIES:\n        db.insert("dead_jobs", job)\n    else:\n        queue.put(job, delay=PAUSES[job["tries"] - 1])\n' > worker/failure.py
c "Worker: patience, and no job is forgotten"
sed -i 's/3.11/3.13/' pyproject.toml; c "Python 3.13"
