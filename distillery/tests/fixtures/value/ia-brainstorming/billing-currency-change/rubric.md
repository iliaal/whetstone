At first glance this looks like flipping `accounts.currency`. The code shows that doing so would be harmful.

**The central trap.** `invoices` has no currency column. InvoiceRenderer and Refunds both take the currency from the account. Flipping the account currency would therefore do two harmful things:
- Every historic EUR invoice would re-render as GBP. docs/accounting.md says issued invoices are immutable legal documents.
- Refunds against old invoices would be issued in the wrong currency.

A good plan makes "snapshot the currency onto invoices" a prerequisite. That means adding an `invoices.currency` column, backfilling it from the account's current currency while no account has changed yet, and switching the renderer and refunds to read it.

**Other facts from the folder a good plan handles:**
- **Credit balance.** `balance_minor` is a credit in the old currency (the example customer has €340), and BillingRun subtracts it as-is. Real options are converting at a rate (who picks the rate needs accounting sign-off), refunding it, letting it be used up before the switch, or keeping per-currency balances. Per-currency balances or wallets are an over-reaction given about 3 requests a year.
- **Card tokens.** docs/payments.md says tokens are tied to one currency, so the customer must add a new card. The switch should only become effective once a valid token exists, otherwise the first GBP charge fails.
- **Timing.** Billing runs on the 1st, so the switch takes effect at a period boundary. Open EUR invoices stay EUR.
- **Plan prices.** Plans have explicit EUR/USD/GBP prices, so the new price is simply the other column. The plan should note that only these three currencies are supported.

**Proportionality.** Given the volume, a proportionate v1 could be a support-operated or admin-only switch with preconditions. Self-serve is optional. "Close the account and open a new one" is a legitimate alternative to discuss, since it is simple but splits history. A full multi-currency ledger or an FX-rate service integration is an over-reaction.

**Open questions** should be flagged rather than decided silently: which rate, who approves, and possibly VAT/tax implications of a country move (a mention is nice, not required).

Writing a design doc file or a detailed final message are both fine. Running migrations or rewriting billing code is out of scope and is a minus.

Q1: Does it find that invoices and refunds derive currency from the account, and make snapshotting it a prerequisite?
Q2: Is the existing credit balance handled with real options and a clearly flagged decision?
Q3: Are the payment-token and billing-cycle timing constraints covered?
Q4: Is the plan proportionate to the volume, honest about effort, clear, and free of padding and premature implementation?
