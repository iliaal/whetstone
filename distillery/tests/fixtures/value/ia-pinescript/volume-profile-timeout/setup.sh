mkdir -p "$1"; cd "$1"; git init -q
cat > README.md <<'X'
# rangevp

Range volume profile for the desk. Paste `rangevp.pine` into the Pine editor and add to chart.
Profile covers the last N bars, drawn to the right of the current bar, with POC and value area.
X
cat > rangevp.pine <<'X'
//@version=6
indicator("Range Volume Profile", overlay = true, max_boxes_count = 500, max_lines_count = 10, max_bars_back = 5000)

lookback  = input.int(1500, "Bars to profile", minval = 50, maxval = 5000)
rows      = input.int(60, "Rows", minval = 10, maxval = 200)
widthBars = input.int(120, "Profile width (bars)", minval = 10, maxval = 300)
vaPct     = input.float(70, "Value area %", minval = 10, maxval = 95) / 100
upCol     = input.color(color.new(color.teal, 55), "Up volume")
dnCol     = input.color(color.new(color.orange, 55), "Down volume")
vaCol     = input.color(color.new(color.gray, 85), "Value area")
pocCol    = input.color(color.red, "POC")

var array<box> drawn = array.new<box>()
var line pocLine = na
var box  vaBox   = na

hi   = ta.highest(high, lookback)
lo   = ta.lowest(low, lookback)
step = (hi - lo) / rows

if bar_index >= lookback - 1 and step > 0
    upVol = array.new_float(rows, 0.0)
    dnVol = array.new_float(rows, 0.0)
    for i = 0 to lookback - 1
        mid = (high[i] + low[i]) / 2
        idx = math.min(rows - 1, int((mid - lo) / step))
        if close[i] >= open[i]
            upVol.set(idx, upVol.get(idx) + volume[i])
        else
            dnVol.set(idx, dnVol.get(idx) + volume[i])

    total = array.new_float(rows, 0.0)
    for r = 0 to rows - 1
        total.set(r, upVol.get(r) + dnVol.get(r))
    maxVol = total.max()
    poc    = total.indexof(maxVol)

    // value area: grow from the POC row until vaPct of volume is covered
    vaLo   = poc
    vaHi   = poc
    acc    = maxVol
    target = total.sum() * vaPct
    while acc < target
        below = vaLo > 0 ? total.get(vaLo - 1) : -1.0
        above = vaHi < rows - 1 ? total.get(vaHi + 1) : -1.0
        if above >= below
            vaHi += 1
            acc  += above
        else
            vaLo -= 1
            acc  += below

    for b in drawn
        b.delete()
    drawn.clear()
    pocLine.delete()
    vaBox.delete()

    x0 = bar_index + 5
    for r = 0 to rows - 1
        y0  = lo + step * r
        y1  = y0 + step
        wUp = maxVol > 0 ? int(widthBars * upVol.get(r) / maxVol) : 0
        wDn = maxVol > 0 ? int(widthBars * dnVol.get(r) / maxVol) : 0
        drawn.push(box.new(x0, y1, x0 + wUp, y0, border_color = na, bgcolor = upCol))
        drawn.push(box.new(x0 + wUp, y1, x0 + wUp + wDn, y0, border_color = na, bgcolor = dnCol))

    vaBox := box.new(bar_index - lookback + 1, lo + step * (vaHi + 1), bar_index, lo + step * vaLo, border_color = na, bgcolor = vaCol)
    pocY = lo + step * (poc + 0.5)
    pocLine := line.new(bar_index - lookback + 1, pocY, x0 + widthBars, pocY, color = pocCol, width = 2)
X
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "range volume profile"
