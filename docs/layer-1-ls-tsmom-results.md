# Layer 1-LS — Long-Short TSMOM Results: ❌ BOTH CO-PRIMARIES FAIL → terminal STOP

**Date**: 2026-07-01
**Verdict**: FAIL (both books) — **scoped terminal STOP for Layer 1** per predeclared
semantics. No appeals, no backup #4.
**Spec**: [layer-1-ls-tsmom-spec.md](layer-1-ls-tsmom-spec.md) ·
**Code**: `tsmom_ls_bench.py` ·
**Review**: [codex-review-2026-07-01-tsmom-ls.md](codex-review-2026-07-01-tsmom-ls.md)

## Why this FAIL is decisive (the asymmetric-inference design)

This test was predeclared a *contaminated diagnostic*: PASS would have proven little
(variant resurrected after the bear path was known), but **FAIL is high-confidence** —
the evaluation span (2024-03 → 2026-06) contains a +70% bull AND a −41% bear, the most
trend-friendly terrain a TSM system could ask for, with funding P&L and costs fully
loaded and every gate path-independent. It still couldn't clear even the 0.5 marginal
bar.

## Results (eval 2024-03-01 → 2026-06-23, 15 sleeves, all Step-0 gates passed)

| Book | net Sharpe | 90% CI | maxDD | roll-6mo + | alpha-vs-BTC t | Sharpe@10bps | Verdict |
|---|---|---|---|---|---|---|---|
| **15-coin basket ensemble** | **+0.346** | [−0.69, +1.00] | −5.0% | 65% | +0.76 | +0.30 | **FAIL** (s<0.5) |
| **BTC-only LS TSM** | **+0.118** | [−1.11, +0.94] | −9.6% | 52% | +0.21 | +0.07 | **FAIL** (s<0.5) |

- **Per-combo fan (5bps)**: best cells (L=14,H=14) +0.416 and (L=28,H=7) +0.411 — *no
  combo* reaches 0.5. Not an ensemble-dilution artifact; the whole grid is weak.
- corr(basket, BTC-only) = **+0.75** — the basket is largely a BTC-trend book with
  cosmetic diversification (Codex's "timed BTC beta" concern, confirmed).
- Per-coin (post-cost): DOGE +0.012, TRX +0.010, ETH +0.010 top; APT −0.003 bottom
  (prior lanes' APT concentration did not recur). Leave-out-best (DOGE): +0.285.
- Step-0 audit: all 15 sleeves corr ≥ 0.9989 vs OKX spot, zero funding gaps in eval.

## The direct answer to the author's question ("is there an edge in shorting BTC?")

**No — not for this class of system.** A daily long-short vol-targeted trend follower
on BTC alone, over a window containing a full −41% bear it was free to short, earned
Sharpe **+0.118** after funding and 5bps costs, alpha-vs-BTC t = 0.21 (statistically
zero). The −41% bear was real, but capturing it with a *systematic daily* trend rule
was worth almost nothing net — whipsaw in transitions ate the trend gains (BTC-only
rolling windows only 52% positive). Being short *sometimes paid, discretionarily* is a
different claim from *a mechanical rule extracts it after costs*; the second is now
tested and rejected.

## What three failures together say

| Lane | Root cause |
|---|---|
| TSM long-only | long handicap + bear OOS — retested fairly here → still weak |
| Funding cross-section | carry (~16%/yr) mechanically pays away the signal |
| **TSMOM long-short (this)** | **trend alpha at daily granularity is too small vs costs/whipsaw even on two big trends** |

Consistent picture: **on US-reachable liquid crypto, at daily frequency, with retail
execution, simple systematic price/funding alphas do not clear costs.** The alpha that
plausibly exists on this asset class lives elsewhere: intraday/event microstructure
(different data + ops), or discretionary regime calls (untestable here), or venues/
universes a US retail IP cannot reach.

## Scope of the STOP (precise)

STOPPED: retail-accessible **daily systematic** TSM / cross-sectional / funding-carry
strategies on the US-reachable liquid-crypto universe (Hyperliquid perps + OKX spot).
NOT claimed: "crypto has no alpha", "trend-following is dead", or anything about
intraday/event/microstructure approaches or non-US data access.

## Files

- `tsmom_ls_bench.py` · `LAYER_1LS_REPORT_2026-07-01.md`
- `results/tsmom_ls_grid_2026-07-01.csv`, `tsmom_ls_per_coin_2026-07-01.csv`,
  `tsmom_ls_equity_2026-07-01.png`

---
→ [layer-1-conclusion.md](layer-1-conclusion.md) · → index · → [spec](layer-1-ls-tsmom-spec.md)
