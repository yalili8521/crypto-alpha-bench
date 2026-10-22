# Layer 1-LS — Long-Short TSMOM Walk-Forward Spec (v1, post-Codex)

**Date**: 2026-07-01
**Status**: 📋 SPEC FINAL — coding as `tsmom_ls_bench.py`
**Reviewed by**: Codex (gpt-5.4) round 1 — [review record](codex-review-2026-07-01-tsmom-ls.md)
**Declared**: this is the **final Layer-1 test**. FAIL on both co-primaries → scoped
terminal STOP (retail-accessible daily systematic TSM/cross-section on US-reachable
liquid crypto). No backup #4.

## What this test IS (and is not) — the reframe Codex forced

**This is a CONTAMINATED DIAGNOSTIC, not a clean adjudicative OOS test.** The decision
to test the long-short variant was made *after* seeing that the 2025-07→2026-06 window
was a −41% bear (correcting my earlier false "single bull regime" claim). Parameter
provenance (below) cannot cure that variant-resurrection contamination — Codex round-1
Critical #1. Therefore the inference is **asymmetric**:

- **FAIL is decisive.** The sample contains two large trends (bull +70%, bear −41%) —
  maximally friendly terrain for trend-following, with funding and costs fully loaded.
  Failing *here* is high-confidence evidence of no retail-accessible edge → scoped
  terminal STOP.
- **PASS is NOT proof of edge.** It only earns a **3-month forward paper-trade** — the
  single uncontaminated instrument left. The paper trade is the real adjudication;
  no capital before it, regardless of backtest numbers.

## Hypothesis

Symmetric long-short TSM, vol-targeted per coin on Hyperliquid perps with funding P&L
fully loaded, is positive after costs with path-independent consistency across
2024-03→2026-06 — i.e. the original TSM failure was the long-only handicap, not the
absence of trend alpha.

## Co-primaries (Codex round-1 must-change #3)

1. **15-coin basket ensemble** (equal-weight sleeves, net exposure floats)
2. **BTC-only long-short TSM** (identical machinery, BTC sleeve alone — directly
   answers the author's "does shorting BTC have an edge?" question)

Each judged independently on the same criteria. Either passing earns its own
paper-trade ticket. Mandatory cross-reporting: correlation of basket ensemble to BTC
buy-and-hold and to BTC-only TSM (is the basket anything more than timed BTC beta?).

## Signal & sizing (inherited VERBATIM from `tsm_bench.py` / the 2026-06-22 spec)

```python
# signal (long-short: the tanh is NOT clipped at zero — the only change)
daily_log_ret = ln(close / close.shift(1))
sigma_daily   = daily_log_ret.rolling(63).std()
z             = ln(close / close.shift(L)) / (sigma_daily * sqrt(L))
signal        = tanh(z)                              # negative z → short

# sizing (verbatim)
sigma_eff     = max(daily_log_ret.rolling(20).std(), 0.01/sqrt(365))
psize         = min( (0.15/sqrt(365)) / sigma_eff, 2.0 )
target_w      = signal * psize                       # |w| ≤ 2 per sleeve
```

Grid **verbatim**: `L ∈ {14,28,56}` × `H ∈ {3,7,14}` = 9 combos. **Equal-weight
ensemble, zero selection** (per-combo fan is mandatory reporting, never selection).
Provenance: every formula and grid value predates all results (2026-06-22). The four
deltas vs the original, each with documented non-peeking justification:
long-short (owner constraint, documented pre-funding-run) · perp+funding P&L (Codex
instrument-honesty catch) · ensemble-no-selection (Codex anti-selection catch) ·
overlapping H-phase averaging (Codex phase-dependence catch). Nothing else changes.

## Mechanics

- 15 Hyperliquid perp sleeves (`data_perp/`), independent per-coin signal; basket =
  mean of sleeve returns; **net exposure floats** (can be net short) — time-series, not
  dollar-neutral.
- Overlapping H-phase: held weight = `target.shift(1).rolling(H, min_periods=H).mean()`.
- **Funding P&L on every position**: daily `−w · f_day` (long pays positive funding,
  short receives; signs flip with funding). **Missing-funding day → that sleeve's w
  forced to 0 that day** (Codex: never impute missing carry as zero while holding).
- Costs: **5 bps/side** on per-coin one-way turnover `Σ 0.5·c·|Δw|`. Mandatory
  **5/10/15 bps sensitivity table** + per-combo net-after-cost stats (an ensemble may
  not launder a cost-dominated fast combo — Codex round-1 #6).

## Data gates (Step 0, programmatic + auditable)

1. **Early-history quality**: per coin, daily-return correlation Hyperliquid perp vs
   cached OKX spot over their overlap ≥ 0.95; if not, trim that sleeve's start forward
   (quarterly steps) until it holds; still failing → drop sleeve + log.
2. **Sleeve audit table** (printed, not asserted): first price date, first funding
   date, funding gaps/print counts, `valid_from = max(price_start, funding_start) +
   119d` (63 vol + 56 max-L). Sleeve enters at `max(2024-03-01, valid_from)`.
3. **Cache re-validation on every load** (start/end/rows/monotonic index) — cache-hit
   trust was a flagged fetch bug.

## Evaluation (all gates path-independent — Codex round-1 must-change #2)

- **Span**: 2024-03-01 → 2026-06-23 (~28 months).
- **Rolling consistency**: 6-month windows stepped monthly; **gate: ≥ 60% of windows
  net-positive**.
- **Anti-beta gate**: OLS of daily net returns on BTC buy-and-hold daily returns;
  **alpha NW-t(lag 20) ≥ 2.0** required for PASS.
- Bull/bear era table (2024-03→2025-09 / 2025-10→2026-06) is **descriptive reporting
  ONLY** — the peak-anchored boundary appears in NO gate (Codex Critical #2).
- Stats: NW lag-20; block-bootstrap CI (block 28d, 2000 iters, fixed seed);
  price-vs-funding decomposition; per-coin table (BTC called out); turnover;
  leave-out-best-coin (basket only).

## Success criteria (predeclared per co-primary, on full-span net Sharpe)

| Verdict | Requirements |
|---|---|
| ✅ **PASS** | Sharpe ≥ 1.0 AND CI_lo > 0 AND maxDD ≤ 30% AND ≥60% rolling windows positive AND alpha-vs-BTC NW-t ≥ 2.0 AND (basket only) leave-out-best ≥ 0.5 AND Sharpe@10bps ≥ 0.5 |
| ⚠️ **MARGINAL** | Sharpe 0.5–1.0 with CI_lo > 0; or Sharpe ≥ 1.0 failing exactly one secondary gate (incl. DD ≤ 40%) |
| ❌ **FAIL** | Sharpe < 0.5, or maxDD > 40%, or < 40% rolling windows positive |

**Decision semantics** (predeclared): both co-primaries FAIL → **scoped terminal
STOP**, conclusion doc, no appeals. Any PASS → that book gets a 3-month forward
paper-trade with its own predeclared live criteria (set at graduation); **no capital
before the paper trade passes**. MARGINAL → default STOP; the author may elect the paper
trade anyway (cheap), flagged as weaker.

## Reporting (versioned filenames — never overwrite)

`results/tsmom_ls_grid_2026-07-01.csv` · `tsmom_ls_windows_2026-07-01.csv` ·
`tsmom_ls_per_coin_2026-07-01.csv` · `tsmom_ls_equity_2026-07-01.png` (equity/DD +
net-exposure trace) · `LAYER_1LS_REPORT_2026-07-01.md`

## Open items (declared, unsolved)

- Two big trends in-sample = favorable terrain even with path-independent gates; the
  paper-trade requirement is the residual-contamination control, not the gates.
- Hyperliquid 2023–24 thin books may flatter early fills; correlation gate mitigates,
  doesn't eliminate.
- 15 correlated sleeves ≠ 15 independent bets (unchanged).
- Even a paper-trade pass samples ONE 3-month regime; sizing at deploy must reflect that.

---
→ [framework.md](framework.md) · → [codex review](codex-review-2026-07-01-tsmom-ls.md) · → index
