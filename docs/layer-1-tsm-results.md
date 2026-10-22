# Layer 1 — TSM Bench Results: ❌ FAILED

**Date**: 2026-06-22
**Verdict**: FAIL — drop TSM, pivot to **funding-rate cross-section (Layer 1 backup)**
**Spec**: [layer-1-tsm-spec.md](layer-1-tsm-spec.md)
**Code**: `tsm_bench.py`

## TL;DR

The post-Codex-revised long-only vol-targeted TSM strategy on the 15-coin equal-weight USDT basket **fails the predeclared OOS criteria**:
- Winner (L=56, H=7) IS median slice Sharpe **+0.965**, but OOS Sharpe **-0.004** → **sign flip** triggers hard-fail
- No combo in the 9-cell grid clears OOS Sharpe ≥ 0.5 (marginal threshold)
- 5 of 9 combos have negative OOS Sharpe

This is a **genuine failure, not a bug** (verified — see below).

## Grid summary (post-fix)

| L | H | IS median Sharpe | OOS Sharpe | NW t-stat | OOS DD |
|---|---|---|---|---|---|
| **56** | **7** | **+0.965** | **-0.004** | -0.01 | -3.2% |
| 56 | 14 | +0.616 | +0.215 | +0.26 | -3.9% |
| 14 | 7 | +0.109 | -0.319 | -0.40 | -6.4% |
| 28 | 14 | +0.090 | +0.165 | +0.20 | -4.1% |
| 14 | 14 | -0.248 | +0.188 | +0.22 | -4.4% |
| 28 | 7 | -0.403 | -0.093 | -0.14 | -3.8% |
| 56 | 3 | -0.614 | -0.272 | -0.40 | -3.3% |
| 14 | 3 | -1.350 | -0.418 | -0.39 | -8.3% |
| 28 | 3 | -1.474 | -0.177 | -0.20 | -5.4% |

## Why it failed (per-coin OOS breakdown, winner combo)

| Survivors (OOS Sharpe > 0) | Killed the basket |
|---|---|
| BNB +1.15 | **BTC -1.67** |
| ETH +0.77 | **APT -2.32** |
| NEAR +0.76 | ATOM -1.37 |
| TRX +0.67 | DOGE -0.88 |

Equal-weight aggregation: BTC and APT each contribute -1/15 of basket P&L each day, and at Sharpe ~-2 each they overwhelm BNB/ETH/NEAR which are +1 Sharpe.

**Root cause**: 56-day momentum signal on BTC in 2025H2-2026H1 caught chop / fakeout repeatedly. The IS window (2024H2-2025H1 = post-ETF bull tail) was a fundamentally different regime — exactly the failure mode Codex's spec-review #5 flagged.

## Codex code review (2026-06-22)

After running the bench and getting FAIL, asked Codex to review `tsm_bench.py` for bugs that could be inflating the failure. Codex caught **one real bug**:

> `cost_per_rt` was charged on full round-trip per rebalance, but each rebalance is a one-way trade (just one side of buy-sell). Fix: charge `0.5 * cost_per_rt` per unit of turnover.

**Bug-fix impact**: cost reduced by 50%. Winner OOS Sharpe moved -0.06 → -0.004 (basically still 0). Other combos moved similarly small amounts. **Verdict unchanged: still FAIL with sign-flip.**

Codex confirmed:
- ✅ No look-ahead bias (`held.shift(1) * daily_ret` is correct)
- ✅ Newey-West implementation standard
- ✅ Vol-target sizing not crushing signal (BTC sleeve ~26% gross exposure at 3% daily vol)
- ❌ Cost double-counting (now fixed)

Final verdict: **GENUINE FAIL** — proceed to Layer 1 backup per spec.

## Lessons (for future-me)

1. **Single regime IS = single regime OOS risk** — exactly what Codex flagged in the spec review. The 2024H2-2025H1 / 2025H2-2026H1 split spans two clearly different regimes, and a momentum signal that worked in regime 1 inverted in regime 2.
2. **Equal-weight on 15 coins is fragile** — BTC and APT each get 6.7% of the book, but their Sharpe range was -1.67 to -2.32. A risk-weighted or BTC-excluded basket might survive — but exploring that NOW would be a goalpost shift from the spec. Note for **Layer 1 backup**: consider whether funding-rate cross-section needs the same anti-concentration thinking.
3. **TSM long-only on a tight large-cap basket is structurally hard** — the surviving alpha is in the small-cap tail (per Han Kang Ryu + Borri et al.). Our basket has 0 small-cap exposure.
4. **Cost bugs hide in plain sight** — even with Codex pre-spec review, a turnover-cost double-count slipped through. Always re-verify cost math post-implementation.

## What's NOT being claimed

- NOT claiming "TSM doesn't work in crypto" — Han Kang Ryu's evidence is for a wider universe and longer history
- NOT claiming "the spec was wrong" — the spec held; it just got an honest negative result
- NOT abandoning the framework — moving to Layer 1 backup per the predeclared gating rule

## Files

- Code: `tsm_bench.py`
- Results: `results/tsm_grid_summary.csv`, `tsm_per_coin.csv`, `tsm_equity_curves.png`
- Bench report: `LAYER_1_REPORT.md` (auto-generated)

## Next: Layer 1 backup — funding-rate cross-section

Spec to be written: `layer-1-funding-spec.md` (next session). Implementation gated on Codex review of the spec (same pattern as TSM).

---
→ crypto-presale index · → [framework.md](framework.md) · → [layer-1-tsm-spec.md](layer-1-tsm-spec.md)
