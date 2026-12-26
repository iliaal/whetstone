mkdir -p "$1"/{meters,tests,samples}; cd "$1"; git init -q; touch meters/__init__.py tests/__init__.py
cat > README.md <<'X'
# meters

Every night: list the new scans, let the model read them, store the readings.
A scan can have several pages. The model provider allows 5 calls at the same time.
Kubernetes stops the pod with SIGTERM when a node is replaced; the task is then cancelled.
X
printf 'Stadtwerke Musterheim\nKundennr. 40-118\nZähler 88121\nVerbrauch 01.01.-31.01.: 12.345 kWh\nBetrag 3.210,55 EUR\n' > samples/large_customer.txt
printf 'Stadtwerke Musterheim\nKundennr. 40-220\nZähler 90007\nVerbrauch Januar: 310 kWh\nZähler 90007\nVerbrauch Februar: 287 kWh\n' > samples/two_months.txt
cat > meters/model.py <<'X'
import re

from pydantic import BaseModel, field_validator

READING = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:kWh)?")


class Bill(BaseModel):
    customer: str = ""
    meter: str = ""
    period: str = ""
    kwh: float

    @field_validator("kwh", mode="before")
    @classmethod
    def number(cls, value):
        if isinstance(value, str):
            match = READING.match(value.strip())
            if match:
                return float(match.group(1).replace(",", "."))
        return value


class Page(BaseModel):
    bills: list[Bill]
X
cat > meters/llm.py <<'X'
import asyncio
import hashlib
import json
import time

import httpx
from pydantic import ValidationError

from meters.model import Page

PROMPT = """Read this electricity bill. Answer with JSON: {"bills": [{"customer", "meter", "period", "kwh"}]}.
Copy numbers exactly as they are printed. If a value cannot be read, write null."""

CACHE = {}


async def ask(client, text):
    for attempt in range(3):
        try:
            reply = await client.post("/v1/messages", json={"prompt": PROMPT, "text": text}, timeout=60)
            reply.raise_for_status()
            return json.loads(reply.json()["text"])
        except (TimeoutError, ConnectionError):
            time.sleep(2 ** attempt)
    raise RuntimeError("the model does not answer")


async def read_page(client, text):
    key = hashlib.sha256(text.encode()).hexdigest()
    if key in CACHE:
        return CACHE[key]
    for _ in range(3):
        try:
            page = Page.model_validate(await ask(client, text))
        except (ValidationError, json.JSONDecodeError):
            continue
        CACHE[key] = page
        return page
    return Page(bills=[])
X
cat > meters/store.py <<'X'
class Store:
    def __init__(self, db):
        self.db = db

    def mark_done(self, scan):
        self.db.execute("INSERT OR IGNORE INTO done(scan) VALUES (?)", (scan,))
        self.db.commit()

    def is_done(self, scan):
        return self.db.execute("SELECT 1 FROM done WHERE scan=?", (scan,)).fetchone() is not None

    def add(self, bill, scan):
        self.db.execute("INSERT INTO readings(customer, meter, period, kwh, scan) VALUES (?,?,?,?,?)",
                        (bill.customer, bill.meter, bill.period, bill.kwh, scan))
        self.db.commit()
X
cat > meters/job.py <<'X'
import asyncio
import logging
import pathlib

from meters.llm import read_page

log = logging.getLogger(__name__)


async def list_scans(client):
    """The storage answers {"items": [...], "next_token": "..." or null}, 200 items at a time."""
    reply = await client.get("/scans", params={"state": "new"}, timeout=20)
    reply.raise_for_status()
    return reply.json()["items"]


async def notify(client, scan, count):
    await client.post("/events", json={"scan": scan, "readings": count}, timeout=10)


async def import_scan(storage, llm, store, scan, locks):
    if store.is_done(scan):
        return 0
    lock = pathlib.Path(locks, f"{scan}.lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        return 0
    try:
        pages = (await storage.get(f"/scans/{scan}/pages", timeout=20)).json()
        bills = []
        for page in pages:
            bills += (await read_page(llm, page["text"])).bills
        by_meter = {bill.meter: bill for bill in bills}
        store.mark_done(scan)
        for bill in by_meter.values():
            store.add(bill, scan)
        asyncio.create_task(notify(storage, scan, len(by_meter)))
        lock.unlink()
        return len(by_meter)
    except Exception:
        lock.unlink()
        raise


async def nightly(storage, llm, store, locks):
    scans = await list_scans(storage)
    counts = await asyncio.gather(*(import_scan(storage, llm, store, scan, locks) for scan in scans))
    log.info("%d scans, %d readings", len(scans), sum(counts))
X
cat > tests/test_model.py <<'X'
import unittest

from meters.model import Bill


class BillTest(unittest.TestCase):
    def test_number_with_unit(self):
        self.assertEqual(Bill(kwh="310 kWh").kwh, 310)

    def test_comma(self):
        self.assertEqual(Bill(kwh="310,5 kWh").kwh, 310.5)
X
git add -A; git commit -qm "Meter import"
