mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src docs
cat > schema.sql <<'X'
CREATE TABLE plans (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  price_eur INTEGER NOT NULL,
  price_usd INTEGER NOT NULL,
  price_gbp INTEGER NOT NULL
);
CREATE TABLE accounts (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  currency CHAR(3) NOT NULL CHECK (currency IN ('EUR','USD','GBP')),
  plan_id INTEGER NOT NULL REFERENCES plans(id),
  balance_minor INTEGER NOT NULL DEFAULT 0, -- positive = credit owed to customer
  card_token TEXT,
  active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE invoices (
  id INTEGER PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  period_start DATE NOT NULL,
  period_end DATE NOT NULL,
  total_minor INTEGER NOT NULL,
  status TEXT NOT NULL,
  payment_ref TEXT
);
CREATE TABLE invoice_lines (
  invoice_id INTEGER NOT NULL REFERENCES invoices(id),
  description TEXT NOT NULL,
  amount_minor INTEGER NOT NULL
);
X
cat > src/Money.php <<'X'
<?php
final class Money
{
    private const SYMBOLS = ['EUR' => '€', 'USD' => '$', 'GBP' => '£'];

    public static function format(int $minor, string $currency): string
    {
        $sign = $minor < 0 ? '-' : '';
        return $sign . self::SYMBOLS[$currency] . number_format(abs($minor) / 100, 2);
    }
}
X
cat > src/BillingRun.php <<'X'
<?php
// Runs on the 1st of every month for the previous month.
final class BillingRun
{
    public function __construct(private PDO $db, private Gateway $gateway) {}

    public function run(string $periodStart, string $periodEnd): void
    {
        $rows = $this->db->query(
            "SELECT a.*, p.price_eur, p.price_usd, p.price_gbp
               FROM accounts a JOIN plans p ON p.id = a.plan_id WHERE a.active = 1"
        );
        foreach ($rows as $a) {
            $price = (int) $a['price_' . strtolower($a['currency'])];
            $credit = min(max((int) $a['balance_minor'], 0), $price);
            $total = $price - $credit;

            $this->db->prepare(
                "INSERT INTO invoices (account_id, period_start, period_end, total_minor, status)
                 VALUES (?, ?, ?, ?, 'open')"
            )->execute([$a['id'], $periodStart, $periodEnd, $total]);
            $invoiceId = (int) $this->db->lastInsertId();

            $this->line($invoiceId, 'Subscription', $price);
            if ($credit > 0) {
                $this->line($invoiceId, 'Account credit applied', -$credit);
                $this->db->prepare("UPDATE accounts SET balance_minor = balance_minor - ? WHERE id = ?")
                    ->execute([$credit, $a['id']]);
            }

            if ($total === 0) {
                $this->setStatus($invoiceId, 'paid', null);
                continue;
            }
            $ref = $this->gateway->charge($a['card_token'], $total, $a['currency']);
            $this->setStatus($invoiceId, $ref ? 'paid' : 'failed', $ref);
        }
    }

    private function line(int $invoiceId, string $desc, int $amount): void
    {
        $this->db->prepare("INSERT INTO invoice_lines VALUES (?, ?, ?)")->execute([$invoiceId, $desc, $amount]);
    }

    private function setStatus(int $invoiceId, string $status, ?string $ref): void
    {
        $this->db->prepare("UPDATE invoices SET status = ?, payment_ref = ? WHERE id = ?")
            ->execute([$status, $ref, $invoiceId]);
    }
}
X
cat > src/InvoiceRenderer.php <<'X'
<?php
final class InvoiceRenderer
{
    public function __construct(private PDO $db) {}

    public function render(int $invoiceId): string
    {
        $st = $this->db->prepare(
            "SELECT i.*, a.name, a.currency FROM invoices i JOIN accounts a ON a.id = i.account_id WHERE i.id = ?"
        );
        $st->execute([$invoiceId]);
        $inv = $st->fetch(PDO::FETCH_ASSOC);

        $lines = $this->db->prepare("SELECT description, amount_minor FROM invoice_lines WHERE invoice_id = ?");
        $lines->execute([$invoiceId]);

        $out = "Invoice #{$inv['id']} for {$inv['name']}\n";
        $out .= "Period {$inv['period_start']} to {$inv['period_end']}\n\n";
        foreach ($lines as $l) {
            $out .= sprintf("%-30s %12s\n", $l['description'], Money::format((int) $l['amount_minor'], $inv['currency']));
        }
        $out .= sprintf("%-30s %12s\n", 'Total', Money::format((int) $inv['total_minor'], $inv['currency']));
        return $out;
    }
}
X
cat > src/Refunds.php <<'X'
<?php
final class Refunds
{
    public function __construct(private PDO $db, private Gateway $gateway) {}

    public function refundInvoice(int $invoiceId, int $amountMinor): bool
    {
        $st = $this->db->prepare(
            "SELECT i.payment_ref, a.currency FROM invoices i JOIN accounts a ON a.id = i.account_id WHERE i.id = ?"
        );
        $st->execute([$invoiceId]);
        $row = $st->fetch(PDO::FETCH_ASSOC);
        return $this->gateway->refund($row['payment_ref'], $amountMinor, $row['currency']);
    }
}
X
cat > docs/payments.md <<'X'
# Payments

We charge stored cards through our processor. A card token is created in
one currency and can only be charged or refunded in that currency (processor
limitation). Charging a token in another currency is rejected.
X
cat > docs/accounting.md <<'X'
# Accounting rules

- Issued invoices are legal documents and must never change after issue,
  including how they are displayed or exported.
- Corrections are made with credit notes or refunds, always in the
  currency of the original invoice.
X
cat > docs/requests.md <<'X'
# Customer requests: billing currency

- Halvorsen Logistik moved its head office from Germany to the UK and wants
  GBP invoices starting next month. They currently have €340.00 account
  credit from a goodwill adjustment.
- Two similar requests earlier this year (USD -> EUR, EUR -> GBP); support
  told them it was not possible.
X
git add -A; git commit -qm init
