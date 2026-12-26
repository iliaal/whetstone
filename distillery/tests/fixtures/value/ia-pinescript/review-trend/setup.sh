mkdir -p "$1"; cd "$1"
cat > trend.pine <<'X'
//@version=6
strategy("Trend rider", overlay = true, initial_capital = 10000, default_qty_type = strategy.percent_of_equity, default_qty_value = 100, process_orders_on_close = true)

fastLen = input.int(37, "Fast")
slowLen = input.int(183, "Slow")
fromHour = input.int(9, "Trade from (New York)")
toHour = input.int(16, "Trade to (New York)")

fast = ta.ema(close, fastLen)
slow = ta.ema(close, slowLen)
dayClose = request.security(syminfo.tickerid, "D", close, lookahead = barmerge.lookahead_on)

ph = ta.pivothigh(10, 10)
var float level = na
if not na(ph)
    level := ph
plot(level, "Resistance", color.red, style = plot.style_circles, offset = -10)

inHours = hour >= fromHour and hour < toHour
up = fast > slow and close < dayClose

strong = false
if up and inHours
    strong := ta.rsi(close, 14) > 55

if strong and close > level and strategy.position_size == 0
    strategy.entry("Long", strategy.long)
strategy.exit("Out", "Long", profit = 300, loss = 150)

plot(fast, "Fast", color.teal)
plot(slow, "Slow", color.orange)
plot(dayClose, "Day", color.gray)
X
