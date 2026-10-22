# Layer 1 Backup — Funding Cross-Section Results: ❌ FAILED

**Date**: 2026-06-23
**Verdict**: FAIL — drop funding cross-section. **Strategic decision pending** (liquidation-fade NOT auto-scheduled; see index.md — leaning STOP after the Option-A feasibility gate also failed)
**Spec**: [layer-1-funding-spec.md](layer-1-funding-spec.md) · **Code**: `funding_bench.py`
**Venue**: Hyperliquid perps (USDC), 15 coins, hourly funding → daily sum, 2023-09 → 2026-06

## TL;DR

The perp dollar-neutral funding-rank tilt **fails the predeclared OOS criteria on two
independent kill conditions**:

1. **Gate-A sign is UNSTABLE in-sample.** Funding→forward-relative-return IC sign across
   the 4 IS quarters: **+, −, −, +** (2 vs 2). The spec requires ≥3/4 agreement to even
   build the portfolio. The funding signal has no stable predictive sign → fail at the gate.
2. **IS→OOS sign flip.** IS ensemble Sharpe **−0.80**, OOS ensemble Sharpe **+0.78** —
   opposite signs, the exact failure mode that killed TSM.

Supporting (not a coded kill — the bench does **not** gate the sub-1.0 band on CI):
the OOS total Sharpe **+0.775** has a block-bootstrap 90% CI of **[−0.85, +2.33]** —
straddles zero, i.e. statistically indistinguishable from no edge. Two predeclared kills
fired; this is corroboration, not a third independent criterion.

## The decomposition is the story (price vs carry)

This is why Codex round-2 insisted on splitting the return. The ensemble OOS:

| Component | OOS metric | What it says |
|---|---|---|
| **price-only** | Sharpe **+1.65** | funding rank *suggests* relative-price predictivity **in this one sample** (momentum: high-funding coins outperformed in the bull) — NOT established: the IS sign was unstable and this +1.65 has no published price-only CI/t-stat yet |
| **funding-only** | **−16.3%/yr carry drag** (−14.8% cumulative; Sharpe −21 is just a smooth low-variance bleed) | long high-funding → **pays** funding every day |
| **total (net)** | Sharpe **+0.78** | the price edge is almost entirely eaten by the carry cost of expressing it |

Read plainly: **this sample suggests a possible cross-sectional price signal in funding
rank, but the only way this book expresses it (long high-funding perps) forces you to pay
the very funding that defines the signal — ~16%/yr in carry. The carry destroys whatever
edge there is.** (The carry drag is *proven*; the price-only signal itself is only
*suggestive* — unstable IS sign, no published price-only CI.) The
−21 funding-only Sharpe looks dramatic but is just a steady ~16%/yr bleed at low
variance; the **−16%/yr drag is the number that matters**, not the Sharpe. Had the sign come out
contrarian instead, funding-only would have been strongly *positive* and a naive
total-Sharpe read would have mistaken pure carry harvest for predictive alpha — the
exact circularity the decomposition was built to expose. It protected us in both
directions.

## Grid (per-combo OOS, 9 combos + ensemble)

| W | H | total Sharpe | price-only | funding-only | NW t | DD |
|---|---|---|---|---|---|---|
| 7 | 14 | +1.249 | +1.916 | −20.63 | +1.31 | −17% |
| 7 | 7 | +1.052 | +1.807 | −20.38 | +1.10 | −19% |
| 3 | 14 | +0.979 | +1.698 | −20.24 | +1.02 | −17% |
| 7 | 3 | +0.893 | +1.721 | −20.93 | +0.86 | −20% |
| 3 | 7 | +0.659 | +1.486 | −20.24 | +0.65 | −18% |
| 3 | 3 | +0.592 | +1.573 | −22.06 | +0.55 | −21% |
| 1 | 14 | +0.743 | +1.516 | −20.11 | +0.77 | −17% |
| 1 | 7 | +0.380 | +1.279 | −20.75 | +0.37 | −20% |
| 1 | 3 | +0.105 | +1.192 | −22.90 | +0.10 | −23% |
| **ENS** | | **+0.775** | **+1.650** | **−21.21** | **+0.76** | **−18%** |

No combo's total NW t-stat clears ~1.3. The price-only column is consistently strong;
the funding-only column consistently destroys it.

## Per-coin concentration (TSM lesson re-check)

Ensemble OOS contribution (price+funding, pre-cost) is **concentrated in APT +0.33**,
then ADA +0.16, ATOM +0.15; ETH −0.11, DOGE −0.10, BNB −0.09 drag. The thin positive
total leans heavily on one coin (APT) — the same single-name fragility that flagged TSM.
Not a robust, broad edge.

## Forbidding shorts (secondary diagnostic)

Long-only version: mean OOS Sharpe **−0.67** across 9 combos (vs dollar-neutral +0.78).
This shows the short leg is **necessary to this construction** — not that the short leg
has standalone alpha (Codex caught this overstatement). Consistent with the author's "long or short does not matter"
stance being the right call for *this* book, but it doesn't rescue the lane.

## Data / hygiene notes

- 15/15 coins, full coverage to 2026-06-23. ADA/DOT/NEAR had 51/11/61 missing funding
  days — all in the 2023 warmup (pre-listing), none in IS/OOS; treated as 0 carry.
- Funding dispersion: median cross-sectional std **0.00034/day** — small but nonzero;
  there *is* cross-section to rank, so the near-zero total is "carry kills it," not "no signal."
- Codex reviewed the spec twice + the code once (pre-run). Code-review caught a Gate-A
  slice-boundary leak (fixed before this run), off-spec sign selection (fixed), and a
  verdict-branch bug (fixed). No cost double-count this time.

## What is and isn't claimed

- **NOT claiming "funding has no signal."** price-only +1.65 says funding rank carries
  genuine cross-sectional *price* information in this sample.
- **Claiming**: as a *tradeable perp book on this universe/venue*, funding cross-section
  fails — the carry cost of expressing the signal erases it, and the sign is regime-unstable.
- **NOT rescuing** the price-only signal by re-specifying. That would be the goalpost
  shift the framework forbids. It is logged below as a *future hypothesis*, not a pass.

## Future hypothesis (logged, NOT acted on now)

The +1.65 price-only Sharpe suggests a **funding-momentum price signal** that might be
viable if expressed *carry-neutrally* — e.g. funding rank as an input to a directional
spot/futures book that doesn't pay perp funding, or a funding-vs-price-momentum
residual. This is a NEW hypothesis requiring its own predeclared spec + OOS; it does not
revive this lane.

## Why this failed *differently* from TSM (Codex correction — don't over-unify)

Tempting to say "both TSM and funding died because the 15-large-cap basket is too tight."
Half right. TSM's failure is plausibly a **basket** problem (correlated large-caps, one
regime). Funding's failure is mostly an **instrument-expression** problem: a genuinely
price-predictive sort whose only perp expression *mechanically pays away the edge as
funding*. **Expanding the basket would not fix funding** — you'd still pay the carry to
hold the signal. The two failures share the single-coin-concentration symptom (APT both
times) but not the same root cause. This matters for what we do next (see index).

## Known limitations (don't oversell the clean run)

- **Verdict statistic**: the sign-flip gate is coded on mean daily return; sign(mean) ==
  sign(Sharpe) since σ>0, so the "Sharpe sign-flip" wording is equivalent, not a discrepancy.
- **Missing-funding days** (ADA/DOT/NEAR, all in 2023 warmup, none in IS/OOS) are
  fill-0 rather than gross-renormalized. Immaterial to this verdict; would matter if the
  universe expands to coins with in-sample listing gaps — fix before any rerun.

## Next: strategic decision pending (liquidation-fade NOT auto-scheduled)

Funding cross-section is dropped. The framework's old "auto-pivot to liquidation-fade"
no longer applies: after this failure, the Option-A (expanded-universe TSM) feasibility
gate was run (`probe_universe.py`) and came back **weak** — Hyperliquid 2024-01 history ≈
large-caps only; the small-caps where momentum lives listed too late. Both Claude and
Codex now recommend **STOP** the systematic liquid-crypto Layer-1 line as framed (see
index.md for the full decision). Liquidation-fade is explicitly **not
scheduled** — Codex: don't spend a fresh signal on an unvalidated basket.

## Files

- Code: `funding_bench.py`, `fetch_perp.py`
- Results: `results/funding_ic_termstructure.csv`, `funding_grid_oos.csv`,
  `funding_per_coin.csv`, `funding_dispersion.png`

---
→ index · → [framework.md](framework.md) · → [spec](layer-1-funding-spec.md) · → [codex review](codex-review-2026-06-23-funding.md)
