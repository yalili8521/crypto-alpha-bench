# Codex Adversarial Review — Layer 1 Spec

**Date**: 2026-06-22
**Reviewer**: Codex (gpt-5.4) via codex-bridge MCP
**Reviewed**: Layer 1 TSM bench spec (pre-revision)
**Method**: Codex given the spec inline + read access to `REPORT.md` and the literature review (kept outside the repository). Asked to push back blunt and specific.

## Verdict

**5 substantive catches.** Spec revised to address all 5. See [layer-1-tsm-spec.md](layer-1-tsm-spec.md) for the revised version.

## The 5 catches (ranked by severity)

### 1. Spot vs perp instrument mismatch — CRITICAL

> "You have an instrument mismatch. `sign(close[t]/close[t-L]-1)` is a symmetric long/short rule, but you said 'same 15-coin USDT basket / cached daily data', which sounds like spot bars. If you backtest negative weights on spot data, you are sneaking in perp shorts with zero funding and spot-like execution. That is exactly the leg your research says is structurally bad and jumpy."

**My response**: 100% right. The cached data is OKX spot. Long-short on spot is fictional execution.

**Action taken**: Split spec into `signal_long_only = max(0, tanh(z))` (PRIMARY, judged on this) and `signal_long_short = tanh(z)` (SECONDARY, only reportable with perp funding history loaded).

### 2. 0.13% flat cost too generous

> "For this basket [the flat 0.13%] is optimistic by roughly 2-4x on the weaker names. Under a realistic cost model, H=1 is probably dead and H=3 becomes suspect fast."

**Action taken**: Bucketed cost model:
- BTC, ETH: 0.15%
- SOL/BNB/XRP/ADA/DOGE/TRX/LTC/LINK/DOT/AVAX: 0.25%
- ATOM/NEAR/APT: 0.40%

Plus subtract perp funding by coin × day for long_short variant.

### 3. Overlapping returns → naive t-stat inflated

> "[The tests] are highly dependent and the return series are serially correlated because H-day holds overlap. A naive t-stat will be too optimistic; Bonferroni on 25 'independent' trials is the wrong model."

**Action taken**: Newey-West HAC adjustment with lag=20 (covers up to 14-day H). Documented that the 9-combo grid is not 9 independent tests (effective ≈ 3-5), critical |t| for FWER 5% closer to 2.2-2.4.

### 4. Sign-only signal discards magnitude

> "Sign-only throws away magnitude and creates hard flips around zero, which is exactly where noise lives and turnover comes from. If 90-day momentum is +0.5% you go just as long as at +50%; that is not a sane primary rule."

**Action taken**: Primary signal switched to `tanh(z)` continuous z-score. Sign-only kept as tertiary literature-comparison baseline only.

### 5. Chronological single OOS — insufficient regime defense

> "As a final holdout, yes [chronological OOS is defensible]. As the whole anti-overfit defense, no. Your own research says BTC/crypto beta is now tied to the same broader risk regime. One split in 2024-2026 does not buy you regime robustness."

**Action taken**: IS split into 4 anchored quarterly slices for CV-based selection. Score by **median** pseudo-OOS Sharpe across slices (median resists single-slice outlier). Single chronological OOS retained as final holdout — but explicit acknowledgment that 2024-2026 single bull regime is a limitation that one OOS can't fix.

## Smaller catches (also addressed)

- **vol floor missing** → added `realized_vol_floor = 0.01 / sqrt(252)`
- **target_vol not specified** → set to 15% annualized
- **portfolio gross/net cap not defined** → 2x cap retained, gross/net documented in spec
- **15 coins ≠ 15 independent experiments** → flagged in "open items"
- **DD ≤ 30% meaningless without vol target** → vol target now hard-coded

## What Codex did NOT object to

These were validated in the review (not raised as concerns):
- 4-layer gating structure
- Validated research findings (TSM > CSM, BTC ≡ equity-beta, etc.)
- Concept of long-biased vs dollar-neutral
- Use of cached data instead of refetching

## What Codex did NOT address (open)

- Layer 2 (funding rate) sequential vs parallel — I argued sequential, Codex didn't push back, but didn't endorse either
- Whether to expand basket size before Layer 1 starts — Codex flagged "effective breadth" issue but didn't say "expand the basket"
- Choice of 63-day realized vol window for z-score normalization — Codex's example used this number; I adopted it

## Codex's "TOP 3 CHANGES" (verbatim)

> 1. **Split the benchmark into two explicit variants and make `long_only_spot` the primary one.** Use:
>    - `signal_long_only = max(0, tanh( ln(close_t / close_{t-L}) / (sigma_63_t * sqrt(L/365)) ))`
>    - `signal_long_short = tanh( ln(close_t / close_{t-L}) / (sigma_63_t * sqrt(L/365)) )`
>    Report both, but judge pass/fail on `long_only_spot`. Only run `long_short` if you also load perp funding.
>
> 2. **Replace the flat `0.13%` round-trip with a bucketed cost model and add funding on shorts.** [Tiered table as above]. For `long_short`, subtract realized perp funding by coin and day; if you do not have funding history yet, do not claim a valid short-perp result.
>
> 3. **Narrow selection and harden inference.** Tune only `L ∈ {14,28,56}` and `H ∈ {3,7,14}` first. Inside IS, select by **median pseudo-OOS Sharpe** over four anchored slices: `2024-07..09`, `2024-10..12`, `2025-01..03`, `2025-04..06`. Then lock the winner and evaluate once on `2025-07..2026-06`. Compute Sharpe t-stats with Newey-West lag `20`, not naive iid t.

All three adopted verbatim in the revised spec.

## Acknowledgement of bias

Codex is gpt-5.4 (OpenAI), I am Opus 4.7 (Anthropic). We're different model families and were trained on overlapping but different data. Codex's review is genuinely independent in the model-family sense, but both models share academic-quant-finance corpus exposure. If both miss the same blind spot (e.g. some specific 2026 microstructure shift on OKX), neither would catch it. Mitigation: continue to publish results for human / external review.

---
→ [layer-1-tsm-spec.md](layer-1-tsm-spec.md) · → crypto-presale index
