# Layer 1 Backup — Funding-Rate Cross-Section Spec (v2, post 2× Codex)

**Date**: 2026-06-23
**Status**: 📋 SPEC READY — coding as `funding_bench.py`
**Reviewed by**: Codex (gpt-5.4) twice — [review record](codex-review-2026-06-23-funding.md)
**Supersedes**: the inline v0/v1 drafts (chat only). This file is v2.

## What changed from the TSM lane (why this is the backup)

TSM (Layer 1 primary) FAILED: in-sample winner sign-flipped OOS to ~0, and the
equal-weight-15 basket was dominated by BTC/APT at Sharpe ≈ -2. See
[layer-1-tsm-results.md](layer-1-tsm-results.md). The two structural lessons carried
into this spec: **(a) do not let the signal's sign be an in-sample-tuned free
parameter; (b) hard equal-weight/threshold construction on 15 names is fragile.**

## Claim (deliberately narrow)

**Does perp funding rank carry tradeable cross-sectional information on this basket,
after realistic perp costs?** Not "does funding alpha exist in crypto" generally. A
fail is scoped to "funding cross-section fails on *this universe / this venue*," not
"funding lane dead."

## Owner constraint (2026-06-23)

the author: *"long or short does not matter; market structure decides the direction"* — direction-agnostic, will trade long-short
perps. This flips the primary from a long-only spot tilt (v1) to a **perp
dollar-neutral long-short** book (v2). Spot long-only survives only as a diagnostic.

## Venue (forced by Step-0 data gate — see review record)

**Hyperliquid.** The only perp venue reachable from a US IP with funding history
back past 2024-01:

| Venue | Funding history depth | Verdict |
|---|---|---|
| OKX swap | ~3 months (caps 2026-03) | too short |
| Binance USDM | 451 geo-blocked | unreachable |
| Bybit | 403 CloudFront block | unreachable |
| gate / kucoinfutures / bitget / mexc / coinex | 30–180 days | too short |
| **Hyperliquid** | **funding → mid-2023, OHLCV → 2023-01** | **CHOSEN** |

Consequences, all logged as external-validity caveats:
- **USDC-margined** perps (`COIN/USDC:USDC`), not USDT. Daily basis vs USDT negligible for majors.
- Funding paid **hourly** (early history 8h). Aggregated to **UTC-day sum** → robust to interval changes.
- Hyperliquid funding mechanics (premium + clamped interest) differ from OKX/Binance; a pass here does **not** guarantee identical funding alpha on a CEX. Documented, not solved.
- **Price = Hyperliquid perp OHLCV** (same-venue MTM, per Codex round-2). Not OKX spot.

## Gate A — IC term-structure (scientific gate, runs BEFORE any portfolio)

Replaces v0's "theory-fixed contrarian sign," which Codex correctly called an unproven,
regime-dependent prior (in a bull, fading high funding gets run over).

- Compute **funding → forward cross-sectional *relative* perp return** Spearman IC at
  H ∈ {1, 3, 7, 14}, per IS slice, Newey-West lag-20 t-stat.
  - "Relative" = cross-sectionally demeaned returns (the dollar-neutral book trades
    relative, not absolute, returns — Codex round-2: using absolute returns lets market
    drift contaminate the sign).
- **Preregistered sign rule**: the portfolio adopts the sign IS-IC shows **only if** that
  sign is **stable across ≥3 of 4 IS slices** at H ∈ {3,7,14}. The sign is *derived from
  IS data with a stability requirement*, not assumed and not Sharpe-tuned.
- **If IS-IC sign is unstable across slices → FAIL at the gate.** Sign instability *is*
  the kill criterion (the principled replacement for TSM's post-hoc sign flip).
  (Implementation note: the bench still *computes* the OOS portfolio after a Gate-A fail
  but reports it as **DIAGNOSTIC ONLY** — verdict is FAIL regardless. That diagnostic run
  is how the corroborating IS→OOS sign-flip was observed; it is not a second independent
  predeclared kill.)

## Signal (UTC event-time, no look-ahead)

```
daily_funding[c,d] = sum of hourly funding records with UTC date == d   # from fetch
F[c,t]             = mean(daily_funding[c, t-W+1 : t])                  # smooth over W
rank[c,t]          = cross-sectional rank of F across the kept universe on day t
centered[c,t]      = rank[c,t] - mean(rank[·,t])                        # mean-zero
```

Signal known at end of day t → position **entered t+1**, held with `weights.shift(1)`
against daily close-to-close perp returns (the no-look-ahead convention Codex verified
in `tsm_bench.py`). Entry at t+1 uses only funding dates ≤ t.

## Portfolio — continuous rank tilt, dollar-neutral (primary)

```
w[c,t] = sign_A * lambda * centered[c,t]        # sign_A from Gate A; sum_c w = 0
```

- **No hard top-K** (Codex: K=5 on 15 names = brittle membership flips, hidden free
  param). Continuous rank weight instead.
- `lambda` scaled so the book targets a **fixed predeclared gross/active risk**
  (gross normalised to 1.0 notional per side); not tuned.
- **Overlapping H-phase portfolios**: average over all H entry phases (Codex: avoids
  `i % H` rebalance-phase dependence).

## Return decomposition (the circularity fix — Codex round-2, critical)

The signal is funding rank **and** the book mechanically collects funding carry
(long low-funding receives, short high-funding receives → structurally positive carry
regardless of price). A positive *total* Sharpe could therefore be pure carry
accounting, not price predictability. So returns are split and judged separately:

| Component | Tests | Role |
|---|---|---|
| **price-only** | does funding rank predict *price* moves? | judges the **predictive-alpha** claim |
| **funding-only** | does the carry itself pay? | explains the return source |
| **total net** | is the actual trade worth running, after costs? | the **deploy gate** |

`total = price-only + funding-only − costs`. Pass/fail for graduating the lane is on
**total**; the *alpha narrative* is governed by **price-only**. A total pass with a
flat/negative price-only is reported honestly as "carry harvest, not price alpha."

## Parameter grid — ensemble, NO in-sample selection (Codex)

- `W ∈ {1, 3, 7}` days, `H ∈ {3, 7, 14}` days → 9 combos.
- **Preregistered config = equal-weight ENSEMBLE of all 9.** There is **no IS
  winner-pick** (that was TSM's overfit, just moved onto (W,H)). Per-combo OOS is
  reported only as a robustness fan, never to select.

## Costs (perp model — spot tiers do NOT transfer, Codex round-2)

- **Taker fee both legs** on gross turnover per rebalance. Hyperliquid taker ≈ 4.5 bps
  → model **5 bps/side** incl. light slippage; charge `Σ_c fee · |Δw_c|`.
- **Funding** is *realized in the funding-only component* at the UTC-day sum (not a
  cost add-on — it is part of the book's economics).
- **Perp prices** used for MTM (not spot + pasted funding).
- **Leverage/margin**: gross capped at 1.0/side (2.0 total) — no impossible exposure.
- Liquidation/path risk noted as a constraint, not modeled as an expected cost.

## Sample splits (same calendar as TSM)

- **Warmup**: 2023-09 → 2024-06 (covers W-smoothing + Gate-A history).
- **IS (Gate A + ensemble formation)**: 4 anchored slices — 2024-07~09, 2024-10~12,
  2025-01~03, 2025-04~06. Gate-A sign-stability judged across these 4.
- **OOS (single shot)**: 2025-07 → 2026-06. One evaluation of the locked ensemble +
  locked sign. No retune.

## Statistical hygiene

- Newey-West HAC **lag = 20** on the OOS return-series t-stat (overlapping H-day holds).
- **Block-bootstrap CI** on OOS Sharpe (Codex: 1-yr OOS with H=3–14 has few effective
  bets; a point Sharpe is noisy). Block length ≈ 2×max(H).
- **Per-coin contribution** to OOS total reported (TSM concentration lesson).
- **Funding-dispersion diagnostic**: cross-sectional std of F over time; if dispersion
  is structurally tiny, a near-zero Sharpe means "no cross-section," flagged up front.

## Success criteria (predeclared, binary — judged on OOS **total** Sharpe, after costs)

| Outcome | OOS total Sharpe | Extra requirement | Decision |
|---|---|---|---|
| ✅ **Pass** | ≥ 1.0 | bootstrap CI lower bound > 0 **and** OOS sign == IS-IC sign | Real overlay → up the stack |
| ⚠️ **Marginal** | 0.5 – 1.0 | CI lower bound > 0 | Keep as tilt; require a 2nd overlay's confirmation before deploy |
| ❌ **Fail** | < 0.5 | OR IS/OOS sign flip OR Gate-A sign unstable in IS | Drop funding cross-section; pivot to **liquidation-impulse fade** (next Layer-1 backup) |

**Interpretation guard**: on a fail, read price-only vs funding-only before declaring
funding dead — "spot/price can't capture it" ≠ "no carry." On a pass, do not call it
predictive alpha unless price-only is also positive.

## Secondary diagnostic — spot long-only (NOT a gate)

Re-run the same tilt as **long-only on OKX spot** (the legacy panel), reported only to
answer "how much does forbidding shorts cost?" No pass/fail attached.

## Reporting (in `results/`)

- `funding_ic_termstructure.csv` — Gate A: IC by H × IS slice, NW t, sign-stability call
- `funding_grid_oos.csv` — 9-combo OOS fan + ensemble: total/price-only/funding-only Sharpe, NW t, DD, turnover, CI
- `funding_per_coin.csv` — per-coin contribution to OOS total (concentration check)
- `funding_dispersion.png` — cross-sectional funding dispersion + ensemble equity/DD
- `LAYER_1_BACKUP_REPORT.md` — narrative: Gate-A decision, decomposition, CI, per-coin, scoped verdict

## Anti-overfit checklist (must hold)

- [ ] Sign derived via Gate A with ≥3/4 IS-slice stability — not Sharpe-tuned, not assumed
- [ ] No IS (W,H) winner-pick — preregistered 9-combo ensemble
- [ ] Continuous rank weights — no hard top-K
- [ ] Overlapping H-phase averaging
- [ ] price-only / funding-only / total reported separately (no carry-as-alpha claim)
- [ ] Perp cost model (not spot tiers); same-venue funding + price
- [ ] Single OOS evaluation; block-bootstrap CI; NW lag-20
- [ ] Per-coin breakdown + dispersion diagnostic

## Open items (flagged, not solved)

- **Single bull regime** 2024–2026: Codex notes this is *worse* for a contrarian funding
  bet (crowded winners stay crowded). Gate A's data-derived sign partly defends against
  pre-committing to the wrong sign, but one OOS can't manufacture regime diversity.
- **Hyperliquid-specific funding** mechanics + USDC margin — external validity to CEX
  funding is assumed, not proven.
- **Effective breadth < kept-N** — coins cluster in crypto-beta; IR not corrected for
  cross-coin correlation.

---
→ [framework.md](framework.md) · → [codex review record](codex-review-2026-06-23-funding.md) · → index
