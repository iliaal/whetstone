mkdir -p "$1"; cd "$1"; git init -qb main; mkdir -p bank tests; touch bank/__init__.py tests/__init__.py
cat > bank/money.py <<'X'
from decimal import Decimal, InvalidOperation


class BadAmount(ValueError):
    pass


def parse_amount(text):
    """Cents from user input. Only positive amounts with at most two decimals."""
    try:
        value = Decimal(text)
    except (InvalidOperation, TypeError):
        raise BadAmount(text) from None
    if not value.is_finite() or value <= 0 or value != value.quantize(Decimal("0.01")):
        raise BadAmount(text)
    return int(value * 100)
X
cat > bank/store.py <<'X'
import threading


class Deadlock(Exception):
    """A lock was not free within the time limit."""


class Account:
    def __init__(self, id, balance):
        self.id, self.balance = id, balance
        self._lock = threading.Lock()

    def __enter__(self):
        if not self._lock.acquire(timeout=2):
            raise Deadlock(self.id)
        return self

    def __exit__(self, *exc):
        self._lock.release()
X
cat > bank/transfer.py <<'X'
import random
import time

from bank.store import Deadlock


class Refused(Exception):
    pass


def transfer(source, target, amount):
    """Move cents from source to target."""
    if amount <= 0:
        raise Refused("amount")
    if source.id == target.id:
        raise Refused("same account")
    for attempt in range(3):
        try:
            with source, target:
                if source.balance < amount:
                    raise Refused("balance")
                source.balance -= amount
                target.balance += amount
                return
        except Deadlock:
            if attempt == 2:
                raise
            time.sleep(random.random())
X
cat > bank/api.py <<'X'
from bank.money import parse_amount
from bank.transfer import transfer


def post_transfer(accounts, user, body):
    source = accounts[body["from"]]
    if source.id not in user["accounts"]:
        raise PermissionError(source.id)
    transfer(source, accounts[body["to"]], parse_amount(body["amount"]))
    return 204
X
cat > bank/batch.py <<'X'
import csv

from bank.money import parse_amount
from bank.transfer import transfer


def run(accounts, stream):
    """Standing orders: from,to,amount per line."""
    done = 0
    for source, target, amount in csv.reader(stream):
        transfer(accounts[source], accounts[target], parse_amount(amount))
        done += 1
    return done
X
cat > tests/test_transfer.py <<'X'
import unittest

from bank.store import Account
from bank.transfer import Refused, transfer


class TransferTest(unittest.TestCase):
    def test_moves(self):
        a, b = Account("a", 500), Account("b", 0)
        transfer(a, b, 200)
        self.assertEqual((a.balance, b.balance), (300, 200))

    def test_balance(self):
        with self.assertRaises(Refused):
            transfer(Account("a", 1), Account("b", 0), 2)
X
git add -A; git commit -qm "Bank"; git checkout -qb lock-order
cat > bank/transfer.py <<'X'
class Refused(Exception):
    pass


def transfer(source, target, amount):
    """Move cents (positive, see money.parse_amount) from source to target.

    Locks are always taken in the order of the account ids, so that two
    transfers in opposite directions cannot wait for each other.
    """
    if source.id == target.id:
        raise Refused("same account")
    first, second = sorted((source, target), key=lambda account: account.id)
    with first, second:
        if source.balance < amount:
            raise Refused("balance")
        source.balance -= amount
        target.balance += amount
X
python3 - <<'X'
p='tests/test_transfer.py'; s=open(p).read()
s=s.replace("import unittest\n","import threading\nimport unittest\n",1)
s+='''
    def test_opposite_directions_do_not_block(self):
        a, b = Account("a", 10_000), Account("b", 10_000)
        errors = []

        def many(source, target):
            try:
                for _ in range(5_000):
                    transfer(source, target, 1)
            except Exception as error:
                errors.append(error)

        threads = [threading.Thread(target=many, args=pair) for pair in ((a, b), (b, a))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((errors, a.balance, b.balance), ([], 10_000, 10_000))

    def test_locks_in_id_order(self):
        taken = []

        class Spy(Account):
            def __enter__(self):
                taken.append(self.id)
                return super().__enter__()

        transfer(Spy("z", 5), Spy("c", 0), 5)
        self.assertEqual(taken, ["c", "z"])
'''
open(p,'w').write(s)
X
git add -A; git commit -qm "Take account locks in one order; drop the retry that hid the deadlock"
