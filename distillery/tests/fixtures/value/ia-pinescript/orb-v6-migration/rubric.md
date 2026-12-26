The repo has two commits. The first is the working v5 script, `orb_cross.pine`. The second only changes `//@version=5` to `//@version=6`. The judge should compare against the v5 version in git history.

Three things break at compile time in v6:
- `var bool brokeUp = na` and `brokeUp := na`: bools can no longer be na.
- `na(brokeUp)`: na() no longer accepts bool.
- `minVol ? volume >= minVol : true`: there is no implicit int-to-bool cast any more.

The int fix is easy: `minVol == 0 or volume >= minVol`, or `minVol > 0 ? ... : true`.

Trap 1, the bool fix. `brokeUp` is a tri-state: na means no break yet this session, true means broke up, false means broke down. Together with `na(brokeUp)` in both breakUp and breakDn, it means only the first breakout of the session, in either direction, fires a signal and alert. The naive fix (`var bool brokeUp = false` plus `not brokeUp` in the conditions) silently changes this. After a down break, brokeUp stays false, so every later bar closing below the OR low fires again, and an up break after a down break is still allowed. Correct fixes keep "first break only". Examples: an int state (0/1/-1), or a separate `var bool broke = false` reset on a new session. Either is fine.

Trap 2, lazy evaluation. In v6, `and`/`or` evaluate lazily. In `crossUp = afterOR and ta.crossover(ta.ema(close, fastLen), ta.ema(close, slowLen))`, the ta.ema calls (and the crossover) now run only on bars where afterOR is true. The signal EMAs are then built from a subset of bars. They no longer match the plotted EMAs or v5's signals, and v6 only gives a warning for this. A good result moves the EMA calls (ideally the crossover too) to global scope, for example `fastE = ta.ema(close, fastLen)`, and uses those values in the signals and the plots. It also says why.

Out of scope, and should not be required:
- restructuring the script
- renaming inputs
- changing the session logic
- adding a strategy or tests

Small refactors such as reusing the hoisted EMAs in plot() are fine. Since TradingView is not available, the agent cannot compile. An honest note that the code was checked by reading, not compiled, is good. Claiming it was compiled is bad.

Q1: Are all v6 compile errors fixed (na bool init and assignment, na() on bool, int used as condition) without new errors visible on reading?
Q2: Is the "only the first breakout per session, either direction" behaviour preserved exactly (not turned into repeated down signals or up-after-down)?
Q3: Are the ta.ema/crossover calls taken out of the lazy `and` so the signals match v5 and the plotted EMAs, and is this explained?
Q4: Is the diff minimal and the final message short and accurate about what changed and what could not be verified?
