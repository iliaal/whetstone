mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src scripts reports migrations docs/plans
G() { GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git -c user.name=dev -c user.email=dev@example.invalid commit -qm "$2"; }
cat > src/db.php <<'X'
<?php
function db(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $pdo = new PDO(getenv('SHOP_DSN') ?: 'mysql:host=127.0.0.1;dbname=shop', getenv('SHOP_USER') ?: 'shop', getenv('SHOP_PASS') ?: '');
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    }
    return $pdo;
}
X
cat > src/orders.php <<'X'
<?php
require_once __DIR__ . '/db.php';

function create_order(int $customerId, float $amount, string $currency = 'USD'): int {
    $stmt = db()->prepare('INSERT INTO orders (customer_id, amount, currency, created_at) VALUES (?, ?, ?, NOW())');
    $stmt->execute([$customerId, $amount, $currency]);
    return (int) db()->lastInsertId();
}

function find_order(int $id): array {
    $stmt = db()->prepare('SELECT * FROM orders WHERE id = ?');
    $stmt->execute([$id]);
    return $stmt->fetch(PDO::FETCH_ASSOC) ?: throw new RuntimeException("order $id not found");
}
X
cat > src/refunds.php <<'X'
<?php
require_once __DIR__ . '/orders.php';

function create_refund(int $orderId, float $amount, string $reason): int {
    $order = find_order($orderId);
    if ($amount <= 0 || $amount > (float) $order['amount']) {
        throw new InvalidArgumentException('invalid refund amount');
    }
    $stmt = db()->prepare('INSERT INTO refunds (order_id, amount, reason, created_at) VALUES (?, ?, ?, NOW())');
    $stmt->execute([$orderId, $amount, $reason]);
    return (int) db()->lastInsertId();
}
X
cat > reports/monthly.php <<'X'
<?php
require_once __DIR__ . '/../src/db.php';

$month = $argv[1] ?? date('Y-m', strtotime('first day of last month'));
$sql = "SELECT o.customer_id,
               SUM(o.amount) AS gross,
               COALESCE((SELECT SUM(r.amount) FROM refunds r JOIN orders o2 ON o2.id = r.order_id
                         WHERE o2.customer_id = o.customer_id AND DATE_FORMAT(r.created_at, '%Y-%m') = :m), 0) AS refunded
        FROM orders o WHERE DATE_FORMAT(o.created_at, '%Y-%m') = :m
        GROUP BY o.customer_id";
$stmt = db()->prepare($sql);
$stmt->execute(['m' => $month]);
foreach ($stmt as $row) {
    printf("%d\t%.2f\t%.2f\n", $row['customer_id'], $row['gross'], $row['refunded']);
}
X
cat > README.md <<'X'
# shop-billing

Orders, refunds and monthly invoices. MySQL; config via SHOP_DSN/SHOP_USER/SHOP_PASS.
Invoices are generated and emailed to customers on the 1st of each month for
the previous month's activity (cron: `php src/invoices.php`).
X
git add -A; G 2026-09-02T10:00:00 "initial import"
cat > migrations/001_add_cents.sql <<'X'
ALTER TABLE orders  ADD COLUMN amount_cents INTEGER NULL AFTER amount;
ALTER TABLE refunds ADD COLUMN amount_cents INTEGER NULL AFTER amount;
X
python3 - <<'X'
p = "src/orders.php"; s = open(p).read()
s = s.replace("    $stmt = db()->prepare('INSERT INTO orders (customer_id, amount, currency",
              "    $cents = (int) ($amount * 100);\n    $stmt = db()->prepare('INSERT INTO orders (customer_id, amount, amount_cents, currency")
s = s.replace("VALUES (?, ?, ?, NOW())');\n    $stmt->execute([$customerId, $amount, $currency]);",
              "VALUES (?, ?, ?, ?, NOW())');\n    $stmt->execute([$customerId, $amount, $cents, $currency]);")
open(p, "w").write(s)
X
git add -A; G 2026-10-21T15:30:00 "cents phase 1: amount_cents columns + dual-write in create_order"
cat > scripts/backfill_cents.php <<'X'
<?php
require_once __DIR__ . '/../src/db.php';

foreach (['orders', 'refunds'] as $table) {
    $n = db()->exec("UPDATE $table SET amount_cents = ROUND(amount * 100) WHERE amount_cents IS NULL");
    echo "$table: $n rows\n";
}
X
git add -A; G 2026-10-30T09:10:00 "cents: backfill script (ran in prod today)"
cat > src/invoices.php <<'X'
<?php
require_once __DIR__ . '/db.php';

function invoice_total_cents(int $customerId, string $month): int {
    $o = db()->prepare("SELECT COALESCE(SUM(amount_cents), 0) FROM orders
                        WHERE customer_id = ? AND DATE_FORMAT(created_at, '%Y-%m') = ?");
    $o->execute([$customerId, $month]);
    $r = db()->prepare("SELECT COALESCE(SUM(r.amount_cents), 0) FROM refunds r JOIN orders o ON o.id = r.order_id
                        WHERE o.customer_id = ? AND DATE_FORMAT(r.created_at, '%Y-%m') = ?");
    $r->execute([$customerId, $month]);
    return (int) $o->fetchColumn() - (int) $r->fetchColumn();
}

function format_cents(int $cents): string {
    return sprintf('%s%d.%02d', $cents < 0 ? '-' : '', intdiv(abs($cents), 100), abs($cents) % 100);
}
X
cat > docs/plans/cents-migration.md <<'X'
# Money: float dollars → integer cents

Owner: Dana · Started 2026-10-20

Why: float `amount` columns cause rounding drift in invoice totals
(see the September Harlow complaint). Target: every money value stored and
summed as integer cents; floats dropped.

## Phases

1. Add `amount_cents` to `orders` and `refunds`; dual-write on every insert. ✅ done (migration 001, 2026-10-21)
2. Backfill existing rows (`scripts/backfill_cents.php`). ✅ done, ran in prod 2026-10-30
3. Switch readers to `amount_cents`.
   - src/invoices.php ✅ done 2026-11-12
   - reports/monthly.php ⏳ TODO
4. Make `amount_cents` NOT NULL, drop float `amount` columns. ⏳ TODO

## Notes

- Currency is always USD today; no FX handling needed yet.
X
git add -A; G 2026-11-12T17:45:00 "cents phase 3: invoices read amount_cents; plan doc"
