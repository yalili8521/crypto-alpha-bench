# crypto-alpha-bench

A small research harness that asked one question three different ways and got the
same answer each time: **at daily frequency, with retail execution and data reachable
from a US IP, simple systematic price and funding alphas on liquid crypto do not clear
costs.** The repository keeps the code, the cached data, the predeclared pass/fail
criteria, and the three negative results, because a negative result that was
pre-registered is worth more than a positive one that was not.

Period studied: 2024-01 to 2026-06. Universe: 15 large-cap USDT pairs (BTC, ETH, SOL,
BNB, XRP, AVAX, LINK, DOT, ADA, TRX, LTC, ATOM, NEAR, APT, DOGE). Spot data from OKX,
perpetual OHLCV and hourly funding from Hyperliquid.

## The four lanes

Lane 0 is an exploratory scan with no gate; lanes 1 to 3 are the three gated tests.

| # | Lane | Script | Predeclared pass bar | Result | Verdict |
|---|---|---|---|---|---|
| 0 | Cross-sectional factor zoo: 82 of the Kakushadze "101 Formulaic Alphas" on the basket, Spearman IC vs 1-day and 5-day forward return | `bench.py` | Exploratory, no gate | Peak IC about 0.045, IR about 0.16, volume-conditioned reversal at 5 days; nothing clears Bonferroni at 1 day | Weak, as the literature predicts for large caps; not tradable alone |
| 1 | Time-series momentum, long-only spot, vol-targeted, 9-combo grid, 4 anchored in-sample slices, one-shot out-of-sample | `tsm_bench.py` | OOS Sharpe at least 1.0 after costs, sign-stable in-sample to out-of-sample | In-sample median Sharpe +0.97, out-of-sample Sharpe -0.004 | FAIL (sign flip) |
| 2 | Funding-rate cross-section, perp dollar-neutral, continuous rank tilt, 9-combo equal-weight ensemble, no winner selection, return decomposed into price / funding / cost | `funding_bench.py` | Gate A: IC sign stable in at least 3 of 4 slices; then OOS Sharpe | Gate A sign pattern (+, -, -, +); roughly 16% per year of carry pays away the suggested price signal | FAIL at the gate |
| 3 | Long-short time-series momentum on perps, walk-forward, 9-combo ensemble, run as a contaminated diagnostic where only FAIL is allowed to count | `tsmom_ls_bench.py` | Net Sharpe at least 1.0, bootstrap CI above zero, alpha vs BTC t at least 2, survives dropping the best coin | Basket ensemble net Sharpe +0.35 (Newey-West t +0.64); BTC-only +0.12; on a +70% then -41% sample that is as trend-friendly as it gets | FAIL, scoped terminal stop |

Full numbers: `REPORT.md` (lane 0), `LAYER_1_REPORT.md` (lane 1),
`LAYER_1LS_REPORT_2026-07-01.md` (lane 3), and `results/` (CSV grids, per-coin tables,
equity curves). The specs that were written before each run, the result write-ups, and
the closing note are in `docs/`.

## What is deliberately in here

- **Step-0 venue probes before any build.** `probe_venues.py`, `probe_funding.py`,
  `probe_hyperliquid.py`, `probe_universe.py` establish what data is actually reachable:
  OKX caps funding history at about three months, Binance and Bybit geo-block US
  addresses, most other venues keep fewer than 180 days, Hyperliquid reaches back to
  mid-2023. The universe-expansion idea was closed by `probe_universe.py` without a
  build: the small caps where the literature finds the edge listed too late.
- **Predeclared criteria and no selection.** Lanes 2 and 3 run equal-weight ensembles
  over the whole parameter grid; there is no in-sample winner to flatter.
- **Return decomposition.** The funding lane reports price-only, funding-only, and
  total legs separately, because the signal and one P&L leg share a variable.
- **Asymmetric inference, stated up front.** Lane 3 was resurrected after the bear
  path was known, so its spec says FAIL is decisive and PASS would only have earned a
  three-month forward paper trade.
- **Costs by liquidity tier**, Newey-West t-statistics (lag 20), block-bootstrap
  confidence intervals, overlapping holding-period phases.

## What is not in here

Intraday or event microstructure (liquidation cascades, funding extremes, basis
dislocations), non-US data sources, and discretionary trading. `docs/layer-1-conclusion.md`
lists these as the only on-ramps for reopening, each needing a new spec and a Step-0
feasibility probe first.

## Running it

```
pip install ccxt pandas pyarrow numpy scipy matplotlib
python fetch.py            # OKX spot daily OHLCV -> data/*.parquet       (cached copies included)
python fetch_perp.py       # Hyperliquid perp OHLCV + funding -> data_perp/ (cached copies included; ~80 s per coin, hard rate limits)
python bench.py --horizon 5
python tsm_bench.py
python funding_bench.py
python tsmom_ls_bench.py
```

The cached parquet files (about 1.8 MB) are included so every bench reproduces without
network access. Python 3.12.

The literature review that framed the lanes (a multi-agent deep-research pass over 27
sources, 25 claims adversarially checked, 12 confirmed and 13 rejected) is kept outside
the repository.

## License

MIT
