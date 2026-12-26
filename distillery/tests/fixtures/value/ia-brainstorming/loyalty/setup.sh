mkdir -p "$1"/{docs,app}; cd "$1"; git init -q
printf '# Three cups\n\nThe ordering app of our three cafes: order on the way, pay, pick up. Two people build it in the evenings.\n' > README.md
cat > docs/numbers.md <<'X'
# Numbers, first quarter

| | |
|---|---|
| Orders | 18,400 |
| paid as a guest (no account) | 71 % |
| Average order | 6.40 |
| Margin after everything, coffee | 9 % |
| Margin after everything, food | 31 % |

How often people come back (by payment card, so guests count too): 58 % of new people order a second time,
only 22 % a third time. Who has ordered five times stays: these 900 people order 3.1 times a week.
X
cat > docs/2024-stamps.md <<'X'
# Stamp card in the app, March to June 2024: stopped

The tenth coffee was free. The staff had to scan the phone at the till. In the morning rush nobody did, people
got angry, and we gave stamps by hand. 4 % of the orders got a stamp. Nearly all free coffees went to people who
came every day anyway.
X
cat > app/orders.py <<'X'
def place(db, basket, card, account=None):
    """card is the token of the payment card, the same for each visit. account is None for guests."""
    return db.insert("orders", {"basket": basket, "card": card, "account": account})
X
git add -A; git commit -qm "Three cups"
