# Codex Adversarial Review — Layer 1-LS (Long-Short TSMOM) Spec

**Date**: 2026-07-01
**Reviewer**: Codex (gpt-5.4) via codex-bridge MCP, effort=high
**Reviewed**: TSMOM-LS walk-forward spec v0 (drafted inline in chat)
**Context**: this test exists because the author's question "no edge even by shorting?"
exposed my false "single 2024-26 bull regime" claim — the OOS was actually a −41% bear
(IS +70% bull), and the original TSM spec never fairly judged the long-short variant.

## Round 1 verdict on v0 — 2 Critical, 3 High

### Critical 1 — the contamination clause does not hold
> "Parameter provenance is not enough when the *model class* being tested was
> resurrected only after you saw the bear path… That is post-hoc variant survivorship,
> not clean OOS adjudication."

**Accepted in full.** v1 reframes the whole test as a **contaminated diagnostic** with
asymmetric inference: FAIL (on maximally trend-friendly terrain) = decisive, scoped
terminal STOP; PASS = *only* a ticket to a 3-month forward paper-trade, which is the
real adjudication. PASS cannot by itself overturn STOP or justify capital.

### Critical 2 — the both-era gate was path-tuned
> "The boundary 2025-10-01 is chosen from the known peak month. Calling that
> 'descriptive segmentation' is not credible if it is also used in pass/fail criteria."

**Accepted.** All gates are now path-independent: rolling 6-month windows (≥60%
positive) + alpha-vs-BTC-buy-and-hold NW-t ≥ 2. The bull/bear era table survives as
descriptive reporting only, in no gate.

### High — 15-sleeve floating-net book may be timed BTC beta
**Accepted.** **BTC-only long-short TSM added as a named co-primary** (also directly
answers the author's original question), plus mandatory correlation reporting (ensemble vs BTC
B&H, ensemble vs BTC-only TSM) and the alpha-regression gate.

### High — bull-era Sharpe>0 bar too weak
**Accepted** (absorbed): the era gate is gone entirely; the anti-beta alpha gate
replaces it with a benchmark-relative requirement.

### High — sample is trend-friendly; rolling consistency should be a gate, not a footnote
**Accepted.** ≥60% of rolling 6-month windows positive is now a hard gate; <40% is an
explicit FAIL condition.

### Medium/other (all adopted)
- Ensemble may hide cost-dominated fast combos → per-combo net stats mandatory +
  5/10/15 bps sensitivity table; Sharpe@10bps < 0.5 caps at MARGINAL.
- Missing funding must not be imputed as zero carry in a judgment run → missing-funding
  day forces that sleeve's weight to 0.
- Sleeve/data gates must be programmatic and auditable (audit table printed), not
  asserted; cache re-validation on every load; funding pagination must stop only on
  empty batch / timestamp stall.
- `tsm_bench.py` overwrites `LAYER_1_REPORT.md` → all Layer-1LS reports are
  date-versioned, never overwritten.
- FAIL should not be an *irreversible class-level* STOP → STOP is scoped: "retail-
  accessible daily systematic TSM/cross-section on US-reachable liquid crypto," not
  "trend-following in crypto is dead."

## Codex's top-3 must-change (verbatim adoption status)

1. "Reframe Layer 1-LS as a contaminated diagnostic, not a clean adjudicative OOS
   test; PASS cannot by itself overturn STOP or justify capital." → **adopted, is now
   the spec's framing section**.
2. "Remove the peak-based bull/bear gate from pass criteria; use only path-independent
   splits and rolling-window consistency checks for robustness gating." → **adopted**.
3. "Add BTC-only long-short TSM as a co-primary benchmark and require the 15-sleeve
   ensemble to beat or add statistically defensible alpha beyond it after funding and
   costs." → **adopted** (co-primary + alpha gate + correlation reporting).

## Bias note

Same as prior rounds: Codex (OpenAI) and Claude (Anthropic) are independent model
families but share the quant-finance corpus; and both previously accepted my false
"single bull regime" framing for days — adversarial review inherits the factual errors
in its prompt. The regime error was caught by the author's question, not by either model.
That lesson is now part of why FAIL-only inference is trusted here.

---
→ [layer-1-ls-tsmom-spec.md](layer-1-ls-tsmom-spec.md) · → index
