mkdir -p "$1"; cd "$1"; git init -q; mkdir -p .github/workflows pkg tests/unit tests/integration tests/build; touch pkg/__init__.py
printf 'def add(a, b):\n    return a + b\n\n\ndef div(a, b):\n    if b == 0:\n        raise ValueError("division by zero")\n    return a / b\n' > pkg/calc.py
printf 'def pack(x):\n    return bytes(x)\n' > pkg/pack.py
cat > pytest.ini <<'X'
[pytest]
testpaths = tests
python_files = test_*.py
markers =
    slow: takes long
addopts = -m "not slow"
X
printf 'from pkg.calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n' > tests/unit/test_add.py
printf 'import pytest\n\nfrom pkg.calc import div\n\n\ndef test_div_zero():\n    with pytest.raises(ValueError):\n        div(1, 0)\n' > tests/unit/div_test.py
printf 'from pkg.pack import pack\n\n\ndef test_pack():\n    assert pack([1, 2]) == b"\\x01\\x02"\n' > tests/build/test_pack.py
printf 'import os\n\nimport pytest\n\nfrom pkg.calc import add\n\npytestmark = pytest.mark.skipif("DATABASE_URL" not in os.environ, reason="needs a database")\n\n\ndef test_store():\n    assert add(1, 1) == 2\n' > tests/integration/test_store.py
printf 'import pytest\n\nfrom pkg.calc import add\n\n\n@pytest.mark.slow\ndef test_big_sum():\n    assert sum(add(i, i) for i in range(10)) == 90\n' > tests/unit/test_big.py
printf 'from pkg.calc import add\n\n\nclass CalcTests:\n    def test_negative(self):\n        assert add(-1, -1) == -2\n' > tests/unit/test_negative.py
cat > .github/workflows/ci.yml <<'X'
name: ci
on: [pull_request]
jobs:
  unit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install pytest
      - run: pytest -q
  slow:
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - uses: actions/checkout@v4
      - run: pip install pytest
      - run: pytest -q -m slow
  package:
    if: github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m compileall pkg
X
git add -A; git commit -qm init
