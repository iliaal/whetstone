mkdir -p "$1"; cd "$1"
cat > levels.pine <<'X'
//@version=4
study("Levels", overlay=true, max_labels_count=100)

len = input(21, "Length", type=input.integer, minval=2)
src = input(close, "Source", type=input.source)
tf = input("60", "Higher timeframe", type=input.resolution)
showLabels = input(true, "Labels", type=input.bool)

half = sma(src, len / 2)
full = sma(src, len)
hull = wma(2 * wma(src, len / 2) - wma(src, len), round(sqrt(len)))
top = security(syminfo.tickerid, tf, highest(high, 20))
bottom = security(syminfo.tickerid, tf, lowest(low, 20))

var bool above = na
if crossover(close, full)
    above := true
if crossunder(close, full)
    above := false

strength = rsi(src, 14)
signal = volume and close > full and rising(strength, 3) and barssince(crossover(half, full)) < 10
trendColor = na(above) ? color.gray : iff(above, color.green, color.red)

plot(hull, "Hull", color=trendColor, linewidth=2)
plot(top, "Top", color=color.red, transp=60)
plot(bottom, "Bottom", color=color.green, transp=60)
fill(plot(half, "Half", color=color.blue, transp=100), plot(full, "Full", color=color.blue, transp=100), color=color.blue, transp=90)

if signal and showLabels
    label.new(bar_index, low, tostring(strength, "#.0") + "\n" + tostring(abs(close - full) / atr(14), "#.00"),
         style=label.style_label_up, color=color.green, textcolor=color.white, yloc=yloc.belowbar)

alertcondition(signal, "Signal", "Close above the average")
X
