# Layer 1 — Terminal Conclusion (2026-07-01)

**Layer 1 of the crypto basket pipeline is closed with an honest negative result.**
Three independent alpha families were spec'd, adversarially reviewed (9 Codex rounds
total), implemented, and evaluated against predeclared criteria. All three failed.

## The record

| # | Lane | Dates | Kill reason | Docs |
|---|---|---|---|---|
| 1 | TSM long-only (spot) | 06-22 | IS→OOS sign flip; long handicap in a bear OOS | [spec](layer-1-tsm-spec.md) · [results](layer-1-tsm-results.md) |
| 2 | Funding cross-section (perp, dollar-neutral) | 06-23 | Gate-A sign unstable (+,−,−,+); ~16%/yr carry pays away the suggested price signal | [spec](layer-1-funding-spec.md) · [results](layer-1-funding-results.md) |
| 3 | TSMOM long-short (perp, final test) | 07-01 | Basket +0.35 / BTC-only +0.12 net Sharpe on maximally trend-friendly terrain — below even the 0.5 marginal bar | [spec](layer-1-ls-tsmom-spec.md) · [results](layer-1-ls-tsmom-results.md) |

Also closed by evidence, without a build: **universe expansion** (Hyperliquid 2024-01
history ≈ large-caps only; the small-caps where the literature's edge lives listed too
late — `probe_universe.py`) and **funding-carry harvest** (four converging external
sources: decaying, cost-eaten, crowded).

## The finding (worth keeping)

**At daily frequency, with retail execution and US-reachable data, simple systematic
price/funding alphas on liquid crypto do not clear costs.** This is a real result, not
a failure of effort: the last test handed trend-following its best possible terrain
(+70% bull then −41% bear, shortable, funding loaded) and it still earned ~0.3 Sharpe.
The 2024-26 sample says the residual edge at this granularity is smaller than
fees + whipsaw.

## What was NOT tested (honest boundary — future on-ramps, each needs its own spec)

1. **Intraday / event microstructure** (liquidation cascades, funding-extreme events,
   basis dislocations) — different data, different ops, explicitly outside this
   pipeline's scope. The one direction Codex called a genuinely different game.
2. **Carry-neutral funding-momentum price signal** (the in-sample-only +1.65 hint) —
   predeclared kill-test if ever opened: quarter-by-quarter sign stability + survives
   dropping APT; dies fast if either fails.
3. Non-daily discretionary regime trading — untestable systematically; not a lane.

Any future reopening must (a) be a NEW spec, (b) pass a Step-0 data/cost feasibility
gate first, (c) carry a forward paper-trade requirement before capital. Do not
re-litigate the three closed lanes on the same data.

## Process lessons (for every future quant project)

1. **Step-0 feasibility probes before any build** — saved two full wasted builds here.
2. **Predeclared criteria + no-selection ensembles** — three verdicts, zero goalpost
   shifts. The discipline held under temptation each time.
3. **Adversarial review inherits the prompt's factual errors.** Codex missed the
   "single bull regime" mischaracterization for days because I fed it; the author's one
   casual question caught it. Verify regime facts against raw data before narrating.
4. **Return decomposition (price/carry/cost) is mandatory** whenever the signal and a
   P&L leg share a variable — it prevented a false-alpha claim in both directions.
5. **Contaminated tests are still useful if the inference is asymmetric** — declare
   which side of the result you're allowed to believe, before running.

## Time redeployment

Per the standing recommendation: this effort returns to the areas with demonstrated
edge and infrastructure — gold/futures trading (Walk The Dog), the equity/ETF
analysis stack, and Auctura AI. Crypto stays as: existing BTC strategies in
`trading/strategies/` (separate, single-coin, unaffected by this conclusion) + the
on-ramps above if ever deliberately reopened.

---
→ index · → [framework.md](framework.md)
