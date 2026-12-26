mkdir -p "$1"; cd "$1"; git init -q
cat > orb_cross.pine <<'X'
//@version=5
indicator("ORB + EMA Cross", overlay = true)

orMinutes = input.int(30, "Opening range (minutes)", minval = 1)
fastLen   = input.int(9, "Fast EMA")
slowLen   = input.int(21, "Slow EMA")
sess      = input.session("0930-1600", "Regular session")
minVol    = input.int(0, "Min bar volume (0 = off)", minval = 0)

inSess  = not na(time(timeframe.period, sess, "America/New_York"))
newSess = inSess and not inSess[1]

var float orHigh    = na
var float orLow     = na
var int   sessStart = na
var bool  brokeUp   = na   // na = no break yet this session

if newSess
    orHigh    := high
    orLow     := low
    sessStart := time
    brokeUp   := na

inOR = inSess and time - sessStart < orMinutes * 60 * 1000
if inOR and not newSess
    orHigh := math.max(orHigh, high)
    orLow  := math.min(orLow, low)

afterOR = inSess and not inOR
volOk   = minVol ? volume >= minVol : true

breakUp = afterOR and na(brokeUp) and close > orHigh and volOk
breakDn = afterOR and na(brokeUp) and close < orLow and volOk
if breakUp
    brokeUp := true
if breakDn
    brokeUp := false

crossUp = afterOR and ta.crossover(ta.ema(close, fastLen), ta.ema(close, slowLen))
crossDn = afterOR and ta.crossunder(ta.ema(close, fastLen), ta.ema(close, slowLen))

plot(inSess ? orHigh : na, "OR high", color.green, style = plot.style_linebr)
plot(inSess ? orLow : na, "OR low", color.red, style = plot.style_linebr)
plot(ta.ema(close, fastLen), "Fast", color.aqua)
plot(ta.ema(close, slowLen), "Slow", color.orange)
plotshape(breakUp, "ORB up", shape.triangleup, location.belowbar, color.green)
plotshape(breakDn, "ORB down", shape.triangledown, location.abovebar, color.red)
plotshape(crossUp, "Cross up", shape.circle, location.belowbar, color.aqua, size = size.tiny)
plotshape(crossDn, "Cross down", shape.circle, location.abovebar, color.orange, size = size.tiny)

alertcondition(breakUp, "ORB up", "Opening range breakout up")
alertcondition(breakDn, "ORB down", "Opening range breakout down")
X
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "ORB + EMA cross indicator"
sed -i 's#//@version=5#//@version=6#' orb_cross.pine
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "bump to v6"
