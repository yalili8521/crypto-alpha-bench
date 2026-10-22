# Layer 1-LS Report — 2026-07-01

Contaminated diagnostic (see spec): FAIL is decisive; PASS only earns a 3-month forward paper-trade.


### 15-coin basket ensemble
- net Sharpe **+0.346** (NW t +0.64), 90% CI [-0.69, +1.00], maxDD -5.0%
- rolling 6-mo windows positive: **65%** of 23
- alpha vs BTC B&H: +2.6%/yr (NW t +0.76), corr -0.27
- Sharpe @10bps: +0.304
- leave-out-best-coin Sharpe: +0.285
- bull(desc): Sharpe +0.23 (total +1.9%)  [descriptive only, not a gate]
- bear(desc): Sharpe +0.58 (total +2.7%)  [descriptive only, not a gate]
- gates: sharpe>=1.0=X, ci_lo>0=X, dd<=30%=OK, roll>=60%=OK, alpha_t>=2=X, sharpe10bps>=0.5=X, leave_out_best>=0.5=X
- **VERDICT: FAIL**

### BTC-only LS TSM
- net Sharpe **+0.118** (NW t +0.20), 90% CI [-1.11, +0.94], maxDD -9.6%
- rolling 6-mo windows positive: **52%** of 23
- alpha vs BTC B&H: +1.1%/yr (NW t +0.21), corr -0.03
- Sharpe @10bps: +0.073
- bull(desc): Sharpe -0.02 (total -0.8%)  [descriptive only, not a gate]
- bear(desc): Sharpe +0.39 (total +2.3%)  [descriptive only, not a gate]
- gates: sharpe>=1.0=X, ci_lo>0=X, dd<=30%=OK, roll>=60%=X, alpha_t>=2=X, sharpe10bps>=0.5=X
- **VERDICT: FAIL**

- correlation(basket ensemble, BTC-only TSM) = +0.75
- decomposition (basket ens, cum over eval): price +7.6%, funding -2.0%

## Decision (predeclared semantics)
BOTH co-primaries FAIL -> scoped terminal STOP for Layer 1 (retail daily systematic TSM/cross-section, US-reachable liquid crypto).