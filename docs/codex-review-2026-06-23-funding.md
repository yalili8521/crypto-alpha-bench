# Codex Adversarial Review — Layer 1 Backup (Funding) Spec

**Date**: 2026-06-23
**Reviewer**: Codex (gpt-5.4) via codex-bridge MCP, effort=high (10-min timeout)
**Reviewed**: funding-rate cross-section spec, two rounds (v0→v1, then v1→v2)
**Method**: spec passed inline; Codex given read access to `tsm_bench.py`, `fetch.py`,
`LAYER_1_REPORT.md` and the literature review (kept outside the repository). Asked to be blunt.

## Round 1 — v0 draft → 3 Fatal + 6 Major

### Fatal
1. **"Long low funding = theory-fixed sign" is unproven / regime-dependent.** My own
   research note admits no established sign for this 2024-26 use case; in a bull, fading
   high funding is the bet most likely to get run over. → Replaced with **Gate A IC
   term-structure**: sign derived from IS data with a ≥3/4-slice stability requirement;
   unstable sign = fail at the gate.
2. **Spot long-K-minus-EW is only a spot-rotation overlay test, not a general funding
   test;** wording a fail as "funding failed" over-concludes. → Narrowed the claim;
   added a perp-carry context sleeve.
3. **Naive-midnight spot dates vs event-time 8h settled funding = look-ahead trap.**
   → Full UTC event-time alignment; entry t+1 uses only funding settled strictly before
   t+1 00:00 UTC.

### Major
4. Hard **K=5** on 15 names = brittle membership flips, hidden free param → continuous
   rank-weighted tilt.
5. 9-combo **winner-selection on tiny 3-mo slices** = TSM's overfit moved onto (W,H) →
   **no IS selection**, preregistered 9-combo ensemble.
6. **Rebalance phase dependence** (`i % H`) → overlapping H-phase averaging.
7. **Turnover cost** must be per-coin L1, benchmark costed symmetrically.
8. **Cross-venue funding+spot** = venue-specific crowding, not "negligible basis."
9. **Cached spot accepted blindly** → validate start/end/rows.
- Blunt: **OOS power weak**, Sharpe≥1.0 a noisy gate → added block-bootstrap CI, pass
  requires CI lower bound > 0.

## Owner input between rounds (2026-06-23)

the author: *"long or short does not matter; market structure decides the direction"* — direction-agnostic, will trade long-short
perps. This invalidated the v1 "long-biased / retail-can't-short" premise and motivated
round 2.

## Round 2 — v1 (+ proposed perp flip) → endorsed flip + 1 critical catch

Codex **endorsed** making the **perp dollar-neutral long-short the sole primary gate**
and demoting spot long-only to a constraint-cost diagnostic ("spot should NOT stay
co-primary; the owner trades long-short, so the primary gate should test that exact
book"). It confirmed v1 fixed all round-1 catches on paper.

**The critical new catch — circularity:**
> "When the primary return INCLUDES funding collected (it's a carry trade) and the
> SIGNAL is also funding rank, a positive total Sharpe can come entirely from harvesting
> funding, not price predictability."

Gate A choosing an anti-carry sign means it's not *literally* trivial-by-construction,
but a total-return pass still cannot be called predictive alpha. → **Decompose returns
into price-only / funding-only / total**; gate deployment on total, judge the alpha
claim on price-only.

**Other round-2 catches (all adopted):**
- Gate A must use **forward cross-sectional *relative* perp returns**, not absolute spot
  returns (else market drift contaminates the sign of a dollar-neutral book).
- **Same-venue mandatory** for a primary gate: cross-venue fallback was tolerable when
  spot was primary, too loose for a perp book driven by venue-specific funding.
- **Spot cost tiers don't transfer to perps** — need both-leg taker fees/slippage on
  gross turnover, realized 8h(→hourly) funding, perp prices for MTM, leverage/margin
  assumptions. The 0.15/0.25/0.40% tiers are wrong for perps.
- Keep `≥1.0 + CI>0` as PASS and `0.5–1.0` as MARGINAL — removing long beta removes
  drift but leaves a thinner, noisier edge; don't lower the bar.
- Repo: `fetch.py` stores naive dates (hostile to funding alignment) + trusts cached
  parquet + swallows exceptions; `tsm_bench.py` still encodes winner-selection — do NOT
  reuse as a template.

## Step-0 data gate outcome (the spec's own prerequisite, executed 2026-06-23)

Codex round-1 #8 + the spec's Step 0 forced a venue probe **before** coding. Result:
**every CEX funding source is unusable** from the author's US IP — OKX caps at ~3 months,
Binance/Bybit geo-block (451/403), gate/kucoin/bitget/mexc/coinex all < 180 days. Only
**Hyperliquid** serves funding back past 2024-01. Venue pivoted to Hyperliquid (USDC
perps, hourly funding summed to UTC-day, perp OHLCV for MTM). This is exactly the
failure the Step-0 gate existed to catch — caught at zero code cost.

## What Codex did NOT object to (validated)

- 4-layer gating structure, the no-sign-rescue posture, the ensemble approach,
  Newey-West lag-20, the 4-slice IS / single-OOS calendar.

## Bias note

Codex is gpt-5.4 (OpenAI); I am Opus 4.8 (Anthropic) — independent model families, but
shared academic-quant corpus exposure. A blind spot common to both (e.g. a
Hyperliquid-specific microstructure quirk) would survive both reviews. Mitigation:
publish results, keep the external-validity caveats explicit.

---
→ [layer-1-funding-spec.md](layer-1-funding-spec.md) · → index
