# Layer 0.5 — Cross-Sectional Alpha-101 IC Bench

**Date**: 2026-06-21
**Status**: ✅ DONE — establishes ceiling, not a deployable strategy

## TL;DR

Kakushadze Alpha-101 formulas (originally designed for US equities) applied to a 15-coin large-cap USDT basket. **Top 3 factors are real signal but very small magnitude** — consistent with the published literature on large-cap crypto. This rules out price/volume cross-section as a primary alpha source for this universe.

## Setup

| Field | Value |
|---|---|
| Universe | 15 OKX USDT spot pairs (BTC, ETH, SOL, BNB, XRP, AVAX, LINK, DOT, ADA, TRX, LTC, ATOM, NEAR, APT, DOGE) |
| Period | 2024-01-01 → 2026-06-22 (904 daily bars × 15 symbols) |
| Factors tested | 82 (101 − 19 requires_sector skipped) |
| Method | Per-row Spearman IC of factor rank vs forward N-day return, aggregate to mean / std / IR / t-stat |
| Costs | **NONE — gross IC, not deployable as-is** |

## Headline result — Top 5 by \|IR\| at H=5

| Alpha | Theme | IC mean | IR | t-stat | n_obs |
|---|---|---|---|---|---|
| **#6** | volume + reversal | +0.047 | +0.165 | **+4.93** | 890 |
| **#14** | volume + momentum | +0.046 | +0.157 | **+4.70** | 890 |
| **#20** | reversal | +0.045 | +0.156 | **+4.68** | 898 |
| #75 | volume | +0.036 | +0.136 | +2.21 | 264 |
| #5 | reversal | +0.039 | +0.135 | +4.04 | 890 |

**Multiple testing correction**: Bonferroni critical |t| ≈ 3.1 for 82 tests. Top 3 clear it cleanly.

## H=1 vs H=5

Nothing clears Bonferroni at H=1 (best |t| ≈ 2.7). **5-day holding is the sweet spot** for these factors on this basket.

## Themes that survived vs failed

| Worked | Did NOT work |
|---|---|
| Cross-sectional reversal (#5, #6, #20) | Volatility-only factors |
| Volume-conditioned reversal (#6, #14, #29) | Pure long-run momentum |
| High-volume cross-sectional short side (#73, #77, #94, #65) | Most VWAP-deviation factors |

## Why this isn't deployable on its own

1. **IC mean 0.045 is small.** Real-world Sharpe after costs is bounded by IC × √breadth × √turnover frequency. On 15 coins with daily reshuffle, the gross-to-net haircut likely eats most of it.
2. **No IS/OOS split.** Full-sample fit. OOS expectation could drop 30-50%.
3. **Synthetic vwap = (H+L+C)/3** — biases all vwap-dependent factors downward, but doesn't help the survivors.
4. **No transaction costs.** Realistic OKX round-trip is 0.15–0.40% depending on liquidity tier (see [layer-1 spec cost model](layer-1-tsm-spec.md)).

## What it establishes

- **Cross-sectional ceiling on large-cap basket is ~IR 0.16 gross.** Borri et al. 2025 confirms working alphas concentrate in small-cap tail of a 16k-coin universe.
- **Reversal > momentum at cross-section**, but TSM > CSM at time-series ([research synthesis](../RESEARCH_CRYPTO_ALPHA_AND_BETA.md)).
- **Move to Layer 1 (TSM)** — higher expected ceiling per the research, same data available.

## Files (outside vault)

- Code: `bench.py`
- Full report: `REPORT.md`
- Raw results: `results/alpha101_crypto_h{1,5}.csv`

---
→ [framework.md](framework.md) · → [layer-1-tsm-spec.md](layer-1-tsm-spec.md)
