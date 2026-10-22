# Alpha101 on Crypto Basket — IC Bench Report

**Generated**: 2026-06-21
**Universe**: 15 USDT spot pairs on OKX (BTC, ETH, SOL, BNB, XRP, AVAX, LINK, DOT, ADA, TRX, LTC, ATOM, NEAR, APT, DOGE)
**Period**: 2024-01-01 → 2026-06-22 (904 daily bars per symbol)
**Method**: For each Kakushadze 101 alpha, compute cross-sectional Spearman IC between the factor and forward N-day return, per day. Aggregate to IC mean / IR / t-stat.
**Alphas evaluated**: 82 (19 skipped — `requires_sector` flag, no sector mapping for crypto)

## TL;DR

Equity-style cross-sectional alphas **do carry over** to a crypto basket, but the effects are small (peak IC ≈ 4%) and dominated by **volume + reversal** themes at the 5-day horizon. At the 1-day horizon signals are noisier and only borderline-significant after multiple-testing correction.

## Headline numbers

### Horizon = 5 days (forward return), Top 10 by |IR|

| Alpha | Theme | IC mean | IR | t-stat | Pos ratio | n_obs |
|---|---|---|---|---|---|---|
| **#6** | volume + reversal | +0.0468 | +0.165 | **+4.93** | 52.3% | 890 |
| **#14** | volume + momentum | +0.0456 | +0.157 | **+4.70** | 53.6% | 890 |
| **#20** | reversal | +0.0454 | +0.156 | **+4.68** | 55.3% | 898 |
| #75 | volume | +0.0361 | +0.136 | +2.21 | 54.5% | 264 |
| #5 | reversal | +0.0386 | +0.135 | +4.04 | 55.1% | 890 |
| #29 | reversal + volume | -0.0397 | -0.128 | -3.81 | 42.7% | 888 |
| #73 | volume | -0.0388 | -0.127 | -3.75 | 44.4% | 880 |
| #77 | volume | -0.0355 | -0.118 | -3.51 | 44.8% | 880 |
| #24 | momentum | -0.0319 | -0.114 | -3.40 | 45.7% | 895 |
| #94 | volume | -0.0334 | -0.111 | -3.18 | 43.1% | 813 |

### Horizon = 1 day (forward return), Top 10 by |IR|

| Alpha | Theme | IC mean | IR | t-stat |
|---|---|---|---|---|
| #75 | volume | +0.0427 | +0.163 | +2.64 |
| #71 | volume + reversal | +0.0256 | +0.093 | +2.77 |
| #94 | volume | -0.0258 | -0.089 | -2.56 |
| #42 | reversal | -0.0237 | -0.086 | -2.58 |
| #5 | reversal | +0.0249 | +0.086 | +2.57 |

All other 1d top finds had |t| in the 2.0–2.6 range — modestly significant but **none clear Bonferroni** for 82 tests (which would need |t| ≥ ~3.1).

## What survived vs what didn't

**Survived (5d horizon, t > 3 after multiple-testing concern)**:
- Cross-sectional **reversal**: #5, #6, #20 — buy yesterday's losers in the basket
- **Volume-conditioned reversal**: #6, #14, #29 — volume shock amplifies the reversal signal
- **High-volume = next-week underperformance** short side: #73, #77, #94, #65 — the crypto basket punishes the daily-volume leaders over the next 5d

**Did NOT survive (small IC, t < 2 even at h=5)**:
- Volatility-only factors
- Pure long-run momentum factors  
- Most VWAP-deviation factors (likely because synthetic daily VWAP `(H+L+C)/3` is a poor proxy for true tick-VWAP)

## Important caveats

1. **Multiple testing**: 82 alphas tested. With t = 1.96 threshold, ~4 would clear by pure chance. The h=5 top finds at t > 3.5 are real, but the marginal t = 2 candidates at h=1 are noise-suspect.
2. **Single basket, single period**: No in-sample / out-of-sample split. The next robustness step is to (a) split 2024 vs 2025+ and verify IR signs persist, (b) walk the basket — drop SOL and rerun, etc.
3. **Daily bars only**: Cross-sectional reversal at 5d is a known *mean-reversion* signal that decays fast. The actual tradable horizon may be shorter than the signal life.
4. **No transaction costs**: This is gross IC. A long-short top/bottom-quintile of 15 names = portfolio of 6 names (3 long, 3 short) with daily turnover — fees would chew measurably into the marginal IRs.
5. **Synthetic vwap**: `vwap = (H+L+C)/3` is a crude proxy and biases all vwap-dependent alphas downward.

## What to do with this

**Conservative read**: The top 3 (alphas #6, #14, #20) are real, low-magnitude, mean-reverting + volume-aware cross-sectional signals on a major-cap USDT basket. They are NOT a trading edge by themselves; they're a *factor* you'd combine with others.

**Next-step experiments worth running** (in order of expected info value):
1. **OOS split**: rerun with 2024-01..2025-06 in-sample and 2025-07..2026-06 OOS. If top 3 keep sign + IR > 0.05 OOS, the signal is real.
2. **Layered-NAV backtest**: form weekly long-short top/bottom 3 portfolios from alpha #6, hold 5d, see if the cumulative return matches what the IC implies. (~1 hour of code.)
3. **GTJA191 zoo**: rerun with `--zoo gtja191` (already supported by the harness — change the constant and rerun). GTJA factors are A-share-tuned, more diverse, and may include different reversal/volume formulations.
4. **Combine top 3 into a composite** (rank-average of #6, #14, #20) and re-test — usually IR rises when low-correlation alphas are stacked.

## Files

- `fetch.py` — OKX OHLCV puller
- `bench.py` — alpha runner + IC computer
- `data/*.parquet` — cached OHLCV per symbol
- `results/alpha101_crypto_h1.csv` — full ranked results, 1d horizon
- `results/alpha101_crypto_h5.csv` — full ranked results, 5d horizon
