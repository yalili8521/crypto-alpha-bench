# Crypto Quant — 4-Layer Framework

**Last updated**: 2026-06-22

## The Stack

```
Layer 4: Beta management + portfolio construction
    ↑ at least 2 independent alphas survive OOS
Layer 3: Combine into full strategy, real costs (fees + slippage + funding)
    ↑ Layer 1 alpha + ≥1 Layer 2 overlay both clear OOS Sharpe ≥ 1
Layer 2: Add crypto-native overlays (funding rate, liquidation, positioning)
    ↑ Layer 1 has a base alpha
Layer 1: Find a base alpha    ← 🛑 TERMINAL STOP 2026-07-01: TSM ❌, funding ❌, LS-TSMOM final test ❌ (see layer-1-conclusion.md)
    ↑ Cross-sectional ceiling reached (validated, Layer 0.5)
Layer 0: Data + framework (DONE)
```

Each layer **gates** the next. If a layer's pass-criteria aren't met, the stack stops
there and we pivot to a same-layer alternative — **but only if a credible one is
feasible.** When no same-layer alternative survives a Step-0 feasibility/cost gate, the
correct outcome is a **terminal STOP** for that layer (an honest "no edge under these
constraints"), NOT an indefinite stream of backups. As of 2026-06-23, Layer 1 is at that
terminal-STOP decision: TSM failed, funding failed, and expanded-universe TSM (Option A)
failed its feasibility gate (Hyperliquid 2024-01 history ≈ large-caps only). See
index.md.

## What's driving each gate

### Layer 0 — Data + framework (DONE)
- 15 USDT pairs on OKX (BTC, ETH, SOL, BNB, XRP, AVAX, LINK, DOT, ADA, TRX, LTC, ATOM, NEAR, APT, DOGE)
- 904 daily bars × 15 symbols, cached parquet
- `bench.py` harness for arbitrary signal compute → cross-sectional IC

### Layer 0.5 — Cross-sectional reference baseline (DONE)
- Kakushadze Alpha-101 on the basket
- Result: top 3 alphas IR ~0.16, IC ~0.045, t > 4.5 at 5d horizon → **real signal but very small magnitude**
- See [layer-0-cross-sectional-results.md](layer-0-cross-sectional-results.md)
- This establishes the **ceiling** for price/volume cross-section on this universe. Continued mining = low ROI.

### Layer 1 — Time-Series Momentum (CURRENT)
- Why TSM not more cross-sectional: research (Han Kang Ryu 2023) shows TSM > CSM in crypto, survives costs
- Why this and not just deploying alpha101: cross-sectional IR 0.16 is too thin to fund alone; need a stronger base
- Spec: [layer-1-tsm-spec.md](layer-1-tsm-spec.md)
- Gating into Layer 2: OOS Sharpe ≥ 1.0, max DD ≤ 30%, sign-stable IS→OOS

### Layer 2 — Crypto-native overlays (gated)
Tests in order, each must independently clear OOS Sharpe ≥ 0.5:
1. **Funding-rate cross-section** — `ccxt.fetch_funding_rate_history()` per coin, rank, long-low / avoid-high. Data free. **→ PROMOTED to a Layer-1 backup after TSM failed (2026-06-22), and itself FAILED 2026-06-23 (see [layer-1-funding-results.md](layer-1-funding-results.md)). No longer in the Layer-2 queue.**
2. **Liquidation impulse fade** — Bybit/OKX liquidation stream via ccxt or Glassnode trial.
3. **Positioning ratio** — CoinGlass Top Trader Position Ratio (free web scrape).

These use different data sources from TSM; **orthogonality must be measured, not assumed** — the funding book's realized exposure turned out momentum-like (long high-funding), so it was not orthogonal to TSM in practice.

### Layer 3 — Combine + real costs (gated)
- Long-biased TSM base (60% risk budget)
- Overlay tilts from Layer 2 (30% risk budget)
- Cash sleeve (10%)
- Walk-forward validation: 6mo train / 3mo test, rolled monthly
- Real fees, real slippage scaled to ADV, real funding (if perp)

### Layer 4 — Beta management (gated)
- BTC ≈ high-beta risk asset (verified post-2024, correlated to QQQ) — NOT a hedge
- Vol-target the whole book at 15-20% annualized
- USDT cash is the only real hedge
- BTC perp directional sleeve sized to net exposure

## Hard rules (don't break)

1. **No layer skip.** Layer N requires Layer N-1 pass.
2. **No retuning on OOS.** Each layer gets ONE OOS evaluation per chosen config.
3. **Predeclare success criteria before running the test.** Tester pre-commits to pass/marginal/fail thresholds.
4. **Per-coin breakdown reported.** If basket performance is driven by 1-2 coins, that's fragility, not success.
5. **Document failures.** A failed layer that pivots to alternative is logged with its kill reason, not deleted.

## Anti-overfit posture

The research already validated that cross-section on large-cap basket is structurally weak. We are not searching for a hero alpha — we're trying to find a **boring, robust, small** alpha that survives:
- Predeclared parameter grid (no exploratory re-grids)
- Newey-West HAC adjustment for overlapping returns
- Multi-slice anchored CV inside IS
- Single OOS evaluation
- Bucketed transaction costs by liquidity tier

## What this framework is NOT

- Not a search for 2+ Sharpe heroes
- Not an attempt at true dollar-neutral (research showed it's structurally broken for retail)
- Not options / structured products
- Not HFT (sub-minute)
- Not discretionary

---
→ Back to crypto-presale index
