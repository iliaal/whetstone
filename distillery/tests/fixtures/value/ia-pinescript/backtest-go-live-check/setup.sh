mkdir -p "$1/results"; cd "$1"; git init -q
cat > trend_pullback.pine <<'X'
//@version=6
strategy("Trend Pullback 1H", overlay = true, initial_capital = 10000,
     default_qty_type = strategy.percent_of_equity, default_qty_value = 100,
     commission_type = strategy.commission.percent, commission_value = 0.0,
     slippage = 0, pyramiding = 0)

fastLen   = input.int(7, "Fast EMA")
slowLen   = input.int(34, "Slow EMA")
atrLen    = input.int(14, "ATR length")
stopMult  = input.float(2.6, "Stop ATR mult", step = 0.1)
tpMult    = input.float(4.1, "Target ATR mult", step = 0.1)
startDate = input.time(timestamp("2019-01-01"), "Start")

dailyEma = request.security(syminfo.tickerid, "D", ta.ema(close, 50), lookahead = barmerge.lookahead_on)

fast = ta.ema(close, fastLen)
slow = ta.ema(close, slowLen)
atr  = ta.atr(atrLen)

upTrend = close > dailyEma and fast > slow
dnTrend = close < dailyEma and fast < slow

pullLong  = upTrend and low <= fast and close > fast
pullShort = dnTrend and high >= fast and close < fast

inWindow = time >= startDate

if inWindow and pullLong and strategy.position_size == 0
    strategy.entry("L", strategy.long)
    strategy.exit("Lx", "L", stop = close - atr * stopMult, limit = close + atr * tpMult)
if inWindow and pullShort and strategy.position_size == 0
    strategy.entry("S", strategy.short)
    strategy.exit("Sx", "S", stop = close + atr * stopMult, limit = close - atr * tpMult)

plot(fast, "Fast", color.teal)
plot(slow, "Slow", color.orange)
plot(dailyEma, "Daily EMA 50", color.gray, linewidth = 2)
X
cat > notes.md <<'X'
# trend pullback notes

- market: KORVEX:ABCUSDT.P (perp), 1h chart
- fees on Korvex: 0.06% taker per side, I only use market orders
- sizing: 100% of equity per trade, no leverage for now
- optimizer: swept fastLen 5-9, slowLen 30-38 step 2, stopMult 1.8-3.4 step 0.2,
  tpMult 3.0-5.0 step 0.1 over the whole 2019-2024 range, took the best combo.
  exported two slices around the winner (results/optimizer_slices.csv)
- live plan: webhook alerts -> exchange bot
X
cat > results/summary.txt <<'X'
Strategy Tester export - Trend Pullback 1H
Symbol: KORVEX:ABCUSDT.P   Timeframe: 1h
Range: 2019-01-01 .. 2024-12-31
Inputs: fastLen=7 slowLen=34 atrLen=14 stopMult=2.6 tpMult=4.1
Net profit: +21,210.40 USD (+212.1%)
Gross profit / loss: 51,040.10 / 29,829.70
Profit factor: 1.71
Total closed trades: 614
Percent profitable: 41.0%
Max drawdown: 31.4%
Commission paid: 0.00
X
cat > results/by_year.csv <<'X'
year,net_profit_pct,trades,win_pct,profit_factor,max_dd_pct
2019,8.0,97,39.2,1.12,14.8
2020,151.0,118,47.5,3.38,12.1
2021,38.0,109,43.1,1.49,18.6
2022,-9.0,96,38.5,0.88,21.0
2023,-4.0,101,37.6,0.94,16.3
2024,-4.5,93,38.7,0.93,15.2
X
cat > results/optimizer_slices.csv <<'X'
fastLen,slowLen,stopMult,tpMult,net_profit_pct,profit_factor,trades,max_dd_pct
5,30,2.6,4.1,-18.2,0.93,702,41.5
5,32,2.6,4.1,-6.1,0.98,688,35.2
5,34,2.6,4.1,11.3,1.04,671,33.0
5,36,2.6,4.1,-2.4,0.99,659,34.8
5,38,2.6,4.1,-21.0,0.92,647,43.1
6,30,2.6,4.1,-9.4,0.97,676,37.9
6,32,2.6,4.1,14.2,1.05,661,30.2
6,34,2.6,4.1,41.0,1.14,649,29.7
6,36,2.6,4.1,9.1,1.03,636,32.4
6,38,2.6,4.1,-14.3,0.95,624,39.0
7,30,2.6,4.1,3.2,1.01,652,33.6
7,32,2.6,4.1,27.5,1.09,637,30.8
7,34,2.6,4.1,212.1,1.71,614,31.4
7,36,2.6,4.1,22.0,1.08,609,31.9
7,38,2.6,4.1,-4.1,0.99,598,36.3
8,30,2.6,4.1,-12.0,0.96,631,38.4
8,32,2.6,4.1,6.4,1.02,617,34.1
8,34,2.6,4.1,18.0,1.06,602,32.7
8,36,2.6,4.1,-7.2,0.98,590,36.0
8,38,2.6,4.1,-19.5,0.93,579,42.2
9,30,2.6,4.1,-25.3,0.91,611,44.8
9,32,2.6,4.1,-15.0,0.95,598,40.6
9,34,2.6,4.1,-3.1,0.99,584,35.9
9,36,2.6,4.1,-16.4,0.94,573,41.0
9,38,2.6,4.1,-28.0,0.90,561,46.3
7,34,1.8,4.1,-8.3,0.97,671,38.2
7,34,2.0,4.1,12.0,1.04,655,34.0
7,34,2.2,4.1,30.4,1.10,641,31.1
7,34,2.4,4.1,66.0,1.21,628,29.5
7,34,2.8,4.1,47.2,1.16,603,30.6
7,34,3.0,4.1,19.1,1.06,594,33.2
7,34,3.2,4.1,-5.0,0.98,585,36.9
7,34,3.4,4.1,-11.2,0.96,577,39.4
X
git add -A; git -c user.name=dev -c user.email=dev@example.invalid commit -qm "trend pullback strategy + tester exports"
