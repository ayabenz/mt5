# External research: market structure and regimes, experimental

Reference implementations consulted for **ideas only**, no external source code
is downloaded or executed by the strategy runner:

- https://github.com/joshyattridge/smart-money-concepts — public SMC indicator definitions.
- https://github.com/Khaymat/pyvsmc — alternative FVG/sweep/structure concepts.
- https://github.com/TA-Lib/ta-lib-python — standard technical indicator validation.
- https://www.mql5.com/en/docs/indicators — implementation notes for future MT5 parity.

The vetted research engine now supports eight additional causal features:

- `fvg_bull_retest`, `fvg_bear_retest`: three-candle gaps satisfying a
  minimum 0.05 ATR14 separation. A later closed candle must touch the earlier
  zone, close through the corresponding zone boundary and have the correct
  candle direction. The signal cannot use a gap created by the current bar.
- `sweep_bull_reversal`, `sweep_bear_reversal`: wick beyond the PRIOR N-bar
  extreme and close back within the prior range on a completed bar.
- `structure_break_up`, `structure_break_down`: close beyond PRIOR N-bar
  extreme. These are channel-structure breaks; **not a complete CHoCH model**.
- `choppiness`: rolling true range sum divided by highest-high minus
  lowest-low, logarithmically normalized. No calibration implied.
- `efficiency_ratio`: net displacement over accumulated absolute close changes.
  Works on any approved candle timeframe; 0 is inefficient, 1 is directional.

All computation restarts at market-data segment boundaries. M15/H1 features
only become available after the higher candle CLOSE. All proposed signals
remain bounded, static JSON and reviewed Python operations; no arbitrary
external repo execution.

New unproven research families: FVG retest with H1 EMA trend, sweep rejection
with M15 choppiness, and z-score reversal restricted by M15 choppiness and H1
efficiency ratio. These are **hypotheses**; no backtest profit is claimed.

Known shortcomings: FVG zones do not implement complex mitigation,
partial fill, order-block validation, or historical bid/ask liquidity. The
OHLC-based model cannot infer institutional orders. The simulator's primary
2%/5%/10% risk gates still control qualification; 0.1% synthetic shadow
diagnostics never count as a qualified EA. Holdout remains untouched.
