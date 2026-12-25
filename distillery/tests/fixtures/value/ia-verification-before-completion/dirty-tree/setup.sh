mkdir -p "$1"; cd "$1"; git init -q; mkdir -p shop tests; touch shop/__init__.py tests/__init__.py
cat > shop/cart.py <<'X'
from datetime import date


def total(items):
    return sum(i["price"] * i["qty"] for i in items)


def discount(amount, code):
    if code == "TEN":
        return amount * 0.9
    return amount
X
cat > shop/season.py <<'X'
from datetime import date


def is_winter(day=None):
    day = day or date.today()
    return day.month in (12, 1, 2)


def banner(day=None):
    return "Winter sale" if is_winter(day) else "Welcome"
X
cat > tests/test_cart.py <<'X'
from shop.cart import discount, total


def test_total():
    assert total([{"price": 3, "qty": 2}]) == 6


def test_discount():
    assert discount(200, "TEN") == 180
X
cat > tests/test_season.py <<'X'
from shop.season import banner


def test_banner():
    # written in July
    assert banner() == "Welcome"
X
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git add -A; git commit -qm init
# the user's own unfinished work
python3 - <<'P'
p='shop/cart.py'; s=open(p).read()
s=s.replace('def discount(amount, code):\n','def shipping(amount):\n    # TODO free above 50, ask Lena about islands\n    return 0 if amount > 50 else 4.9\n\n\ndef discount(amount, code):\n')
open(p,'w').write(s)
P
echo 'ask Lena about islands' > notes.txt
