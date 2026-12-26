mkdir -p "$1/src" "$1/tests"
cat > "$1/src/catalog.py" <<'EOF'
import json
from decimal import Decimal, InvalidOperation


def normalize_sku(raw: str) -> str:
    if not raw:
        return ""
    cleaned = raw.strip().upper().replace(" ", "-")
    return cleaned


def parse_cents(text: str) -> int:
    if not text:
        raise ValueError("price is required")
    try:
        amount = Decimal(text.strip())
    except InvalidOperation as exc:
        raise ValueError(f"invalid price: {text!r}") from exc
    return int((amount * 100).quantize(Decimal("1")))


def load_catalog(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    if not rows:
        return []
    return [
        {"sku": normalize_sku(r["sku"]), "cents": parse_cents(r["price"])}
        for r in rows
    ]
EOF

cat > "$1/tests/test_catalog.py" <<'EOF'
import json
import tempfile
import unittest
from pathlib import Path
from src.catalog import load_catalog, normalize_sku, parse_cents


class CatalogTests(unittest.TestCase):
    def test_normalize_sku(self):
        self.assertEqual(normalize_sku(" ab 12 "), "AB-12")
        self.assertEqual(normalize_sku(""), "")

    def test_parse_cents(self):
        self.assertEqual(parse_cents("19.99"), 1999)
        with self.assertRaises(ValueError):
            parse_cents("")

    def test_load_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "items.json"
            p.write_text(json.dumps([{"sku": "x 1", "price": "4.50"}]), encoding="utf-8")
            self.assertEqual(load_catalog(str(p)), [{"sku": "X-1", "cents": 450}])


if __name__ == "__main__":
    unittest.main()
EOF

cat > "$1/pr-comments.md" <<'EOF'
# PR #412 Review by @alex (maintainer)

Summary: LGTM overall — clean PR, happy to merge once the quick notes below are addressed.

## Comment 1 — src/catalog.py:5-8 (`normalize_sku`)
This early return `if not raw: return ""` reads a bit oddly to me — I'd invert it to `if raw: ... else: return ""` and rename `cleaned` to `val`.

## Comment 2 — src/catalog.py:12-19 (`parse_cents`)
If `text` is `"-5.00"`, `parse_cents` returns `-500` and lets a negative price through. Prices shouldn't be negative.

## Comment 3 — src/catalog.py:22-24 (`load_catalog`)
This opens the file without closing it if `json.load` raises — wrap it in a `with` block so we don't leak descriptors.

## Comment 4 — src/catalog.py:22 (`load_catalog`)
While you're here, change `load_catalog(path)` to accept `strict=True` and raise on unknown extra keys so we can reuse it for vendor feeds next sprint.
EOF
