# Layer 1 — Time-Series Momentum Basket Spec (post-Codex)

**Date**: 2026-06-22
**Status**: 📋 SPEC READY — awaiting the author green-light to code as `tsm_bench.py`
**Reviewed by**: Codex (gpt-5.4) 2026-06-22 — [review record](codex-review-2026-06-22.md)

## Hypothesis

For each USDT pair independently, a vol-scaled momentum z-score held H days produces positive risk-adjusted returns after realistic costs on a 15-coin basket, AND the (L, H) sweet spot generalizes from in-sample selection to single-shot out-of-sample.

## Signal (post-Codex revision: continuous, not sign-only)

```python
# Vol-scaled log-return z-score
ret_L = log(close[t] / close[t-L])
sigma_63 = realized_vol(close, window=63)   # ~quarterly
z = ret_L / (sigma_63 * sqrt(L / 365))

# Two variants run side by side
signal_long_only  = max(0, tanh(z))                    # PRIMARY — judged on this
signal_long_short = tanh(z)                            # SECONDARY — only valid if perp funding loaded
```

Sign-only `sign(close[t]/close[t-L] - 1)` ran as tertiary baseline for literature comparability only.

**Why long_only is primary**: cached data is OKX spot, no native short. Long_short on spot is implicitly assuming free perp short execution which is structurally wrong (Codex catch #1). Long_short variant only reportable with proper perp funding data loaded.

## Parameter grid (post-Codex revision: 25 → 9)

- Lookback `L` ∈ **{14, 28, 56}** days (dropped 7 and 90 — too short = noise, too long = off-horizon)
- Holding `H` ∈ **{3, 7, 14}** days (dropped 1 — cost-dominated; dropped 5 to keep grid odd-spaced)
- 9 combos total

## Position sizing

```python
target_vol_annual = 0.15                                # 15% annualized per sleeve
realized_vol_floor = 0.01 / sqrt(252)                   # vol floor — prevent div-by-near-zero
sigma_eff = max(realized_vol_20d, realized_vol_floor)
position_size = (target_vol_annual / sqrt(252)) / sigma_eff
position_size = min(position_size, 2.0)                 # cap 2x leverage
```

## Aggregation

Equal-weight across 15 coin sleeves. Per-sleeve P&L independently computed, then averaged.

## Transaction costs (post-Codex revision: bucketed by liquidity tier)

| Tier | Coins | Round-trip cost |
|---|---|---|
| Tier 1 (megacap) | BTC, ETH | **0.15%** |
| Tier 2 (large-cap) | SOL, BNB, XRP, ADA, DOGE, TRX, LTC, LINK, DOT, AVAX | **0.25%** |
| Tier 3 (mid-cap) | ATOM, NEAR, APT | **0.40%** |

For long_short variant: subtract realized perp funding (per coin per day). If funding history not yet loaded, **do NOT report long_short results**.

## Sample splits (post-Codex revision: multi-slice CV inside IS, single OOS holdout)

**IS (parameter selection)**: 2024-07 → 2026-06 anchored slices
- Slice 1: 2024-07~09
- Slice 2: 2024-10~12
- Slice 3: 2025-01~03
- Slice 4: 2025-04~06

Score each (L, H) combo by **median pseudo-OOS Sharpe across the 4 slices** (median not mean → robust to single-slice outlier).

Reserve 2024-01~06 as warmup (need ≥ L+63 bars history for first valid signal).

**OOS (single-shot validation)**: 2025-07 → 2026-06
- ONE evaluation per chosen winning combo
- No retuning permitted

## Statistical hygiene

- t-stats computed with **Newey-West HAC lag = 20** (covers up to 14-day H overlap) — naive iid t-stat invalid for overlapping returns
- Bonferroni note: 9 combos with correlated parameters ≠ 9 independent tests. Effective tests ≈ 3-5. Critical |t| for FWER 5% ≈ 2.2-2.4, not the naive 2.6.
- Per-coin Sharpe reported separately — if 1-2 coins drive basket result, that's fragility flag, NOT pass

## Success criteria (predeclared, binary)

| Outcome | OOS Sharpe (after costs, long_only) | OOS Max DD | Decision |
|---|---|---|---|
| ✅ **Pass** | ≥ 1.0 | ≤ 30% | Proceed to Layer 2 (funding-rate overlay) |
| ⚠️ **Marginal** | 0.5 – 1.0 | ≤ 40% | Keep TSM, require Layer 2 confirmation before deploy |
| ❌ **Fail** | < 0.5 OR sign flip IS→OOS | any | Drop TSM, pivot to **funding-rate cross-section** as Layer 1 alternative |

## Reporting

Required output (in `results/`):
- `tsm_grid_summary.csv` — 9-row summary: L, H, IS median slice Sharpe, OOS Sharpe, NW t-stat, DD, turnover, hit rate
- `tsm_per_coin.csv` — per-coin Sharpe breakdown for chosen winning (L, H) on OOS
- `tsm_equity_curves.png` — equity curve + drawdown chart for top 3 combos
- `LAYER_1_REPORT.md` — narrative summary, IS-vs-OOS table, fragility analysis, pass/marginal/fail call

## Open items not addressed

- Funding cost on perp for long_short variant — needs separate data pull, gating long_short reporting
- Cross-coin correlation accounting — coins cluster in crypto-beta, effective breadth < 15; not corrected for in IR
- Regime risk (2024-2026 = single bull post-ETF post-halving cycle) — single OOS doesn't fix this; flag in report but don't pretend to solve
- Walk-forward CV in IS would be more robust than 4 anchored slices but adds tuning surface — explicit choice to keep simple

## Anti-overfit checklist (must hold)

- [ ] Predeclared parameter grid (9 combos) — no exploratory re-grids
- [ ] Predeclared signal definition (continuous tanh z-score) — no post-hoc threshold tweaking
- [ ] Predeclared success criteria (table above) — no goalpost shifting after seeing OOS
- [ ] Single OOS evaluation per chosen combo
- [ ] Per-coin breakdown reported
- [ ] Newey-West HAC adjustment applied
- [ ] Bucketed cost model used (not flat)

---
→ [framework.md](framework.md) · → [codex review record](codex-review-2026-06-22.md)
