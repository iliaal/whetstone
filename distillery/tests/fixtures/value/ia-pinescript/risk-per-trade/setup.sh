mkdir -p "$1"; cd "$1"; git init -q
cat > breakout.pine <<'X'
//@version=6
strategy("Breakout 55/20", overlay = true, initial_capital = 100000, currency = currency.USD,
     commission_type = strategy.commission.cash_per_contract, commission_value = 0.02, slippage = 1)

entryLen = input.int(55, "Breakout, bars", minval = 2)
exitLen  = input.int(20, "Exit, bars", minval = 2)
riskPct  = input.float(1.0, "Risk per trade, %", minval = 0.1, step = 0.1)
atrMult  = input.float(2.0, "Stop, ATR", step = 0.5)

upper = ta.highest(high, entryLen)[1]
lower = ta.lowest(low, exitLen)[1]
atr   = ta.atr(20)
stopDistance = atr * atrMult

qty = strategy.equity * riskPct / stopDistance

if close > upper and strategy.position_size == 0
    strategy.entry("Long", strategy.long, qty = qty)
    strategy.exit("Stop", "Long", stop = close - stopDistance)

if close < lower
    strategy.close("Long", comment = "channel")

plot(upper, "Entry", color.teal)
plot(lower, "Exit", color.orange)
X
git add -A; git commit -qm "Breakout"
