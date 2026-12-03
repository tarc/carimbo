# Phase 7 deferred items

## 07-15: `usd8` formats a zero as `US$0E-8`

`python/src/carimbo_evals/results.py` (`_usd`, formats `usd2`, `usd4`, `usd8`) returns `str(Decimal.quantize(...))`, which for a zero value is scientific notation (`0E-8`). A figure anchor on a `run.json` `spent_usd` of `0.00000000` (the Phase 7 dev re-run, served wholly from the cache) therefore cannot be written as `US$0.00000000`. The README states "spent nothing" and anchors the notional cost instead. Fix when next touching the results tool: format with `format(value, "f")` and add a test for a zero. Out of scope for 07-15, which changes documents only.
