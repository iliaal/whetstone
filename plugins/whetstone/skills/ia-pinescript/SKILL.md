---
name: ia-pinescript
class: language
description: >-
  Pine Script v6: syntax traps, platform limits, compile errors. Use when
  writing or debugging `.pine` files or TradingView Pine
  indicators/strategies.
paths: "**/*.pine"
---

# Pine Script

Look up version-specific syntax and new built-ins in the [TradingView Pine Script docs](https://www.tradingview.com/pine-script-docs/) before writing code; training data may be stale. If the script could not be compiled in TradingView, say so.

## Syntax

- **Continuation lines outside parentheses must be indented by a non-multiple of 4** (2 spaces is usual). The indentation of the first line errors, and 4, 8, or 12 spaces parse as a local block. Inside parentheses any indentation works.
- **Never call `plot()` in a local scope** (if, for, function). Use a conditional value: `plot(condition ? value : na)`.
- Call history-dependent functions such as `ta.rsi()` in the global scope on every bar and use the stored result in conditions: in v6 `and` and `or` [skip the second operand](https://www.tradingview.com/pine-script-docs/migration-guides/to-pine-version-6/#lazy-evaluation-of-conditions).
- Do not initialize a `var` or `varip` variable directly with a loop result: the loop stops after its first iteration. Declare first and assign with `:=`.
- To add or remove map entries in a `for...in` loop, iterate a `map.keys()` snapshot or a `map.copy()`.

## Repainting

- Say in the answer whether signals change inside a bar or wait for its close, and do the same for each requested timeframe. `barstate.isconfirmed` confirms only the chart's bar; check the offset and lookahead of `request.security()` separately.
- To test it, record live signals with timestamps and compare the same bars after a reload. `value[1]` is the preceding bar and does not show that an earlier value was revised.

## Limits

Check the current [platform limits](https://www.tradingview.com/pine-script-docs/writing/limitations/) before sizing a script.

- 64 plot counts (one call can use several); 40 unique `request.*()` calls, 64 on Ultimate; 100,000 compiled tokens.
- Up to 500 line, box, or label IDs each and 100 polyline IDs. About 50 per type are shown by default: set `max_*_count`, and delete the oldest object when a rolling buffer is full.
- With `xloc.bar_index`, drawings reach at most 9,999 bars back and 500 ahead. For anything older use `xloc.bar_time` with a timestamp.
