mkdir -p "$1"; cd "$1"; git init -q
cat > pullback.pine <<'X'
//@version=6
indicator("Pullback in the trend of the hour", shorttitle = "Pullback", overlay = true)

emaLen   = input.int(21, "EMA")
trendTf  = input.timeframe("60", "Timeframe of the trend")
trendLen = input.int(50, "EMA of the trend")

trend = request.security(syminfo.tickerid, trendTf, ta.ema(close, trendLen))
ema   = ta.ema(close, emaLen)

up   = close > trend
down = close < trend

longSignal  = up and ta.crossover(close, ema)
shortSignal = down and ta.crossunder(close, ema)

varip int fired = 0

if longSignal
    fired += 1
    alert("Long " + syminfo.ticker + " at " + str.tostring(close, format.mintick), alert.freq_all)
if shortSignal
    fired += 1
    alert("Short " + syminfo.ticker + " at " + str.tostring(close, format.mintick), alert.freq_all)

plot(trend, "Trend", color.gray, linewidth = 2)
plot(ema, "EMA", color.teal)
plotshape(longSignal, "Long", shape.arrowup, location.belowbar, color.green, size = size.small)
plotshape(shortSignal, "Short", shape.arrowdown, location.abovebar, color.red, size = size.small)

var label count = label.new(na, na, style = label.style_label_left)
if barstate.islast
    label.set_xy(count, bar_index + 2, close)
    label.set_text(count, "Signals: " + str.tostring(fired))
X
git add -A; git commit -qm "Pullback"
