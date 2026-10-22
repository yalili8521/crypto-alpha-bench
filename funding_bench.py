"""Layer 1 backup — funding-rate cross-section bench (perp dollar-neutral).

Implements layer-1-funding-spec.md (v2, post 2x Codex). Key design points:
  - Gate A: funding -> forward cross-sectional RELATIVE return IC term-structure;
    sign derived from IS with >=3/4-slice stability; unstable -> FAIL at gate.
  - Continuous rank dollar-neutral tilt (no hard top-K).
  - Overlapping H-phase portfolios (rolling-mean of daily targets).
  - Returns decomposed: price-only / funding-only / total (circularity fix).
  - 9-combo (W,H) EQUAL-WEIGHT ENSEMBLE, NO in-sample winner selection.
  - Perp cost model (5 bps/side taker+slip on per-coin turnover).
  - NW lag-20 t-stat + block-bootstrap CI on OOS Sharpe.

Deliberately does NOT import or reuse tsm_bench's winner-selection logic.

Run: uv run --with pandas --with numpy --with scipy --with matplotlib --with pyarrow funding_bench.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

DATA_DIR = Path(__file__).parent / "data_perp"
RESULTS_DIR = Path(__file__).parent / "results"
ANN = math.sqrt(365.0)            # crypto trades 365d
FEE_SIDE = 0.0005                 # 5 bps/side taker+slippage on |dw|
W_GRID = [1, 3, 7]
H_GRID = [3, 7, 14]
GATE_A_H = [3, 7, 14]             # horizons used to fix the sign
NW_LAG = 20
BOOT_ITERS = 2000
BOOT_SEED = 12345

# Calendar (UTC). Warmup < 2024-07; IS = 4 slices; OOS single shot.
IS_SLICES = [("2024-07-01", "2024-09-30"), ("2024-10-01", "2024-12-31"),
             ("2025-01-01", "2025-03-31"), ("2025-04-01", "2025-06-30")]
OOS = ("2025-07-01", "2026-06-30")


# ---------- data ----------

def load_panels() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Return (close, funding) wide perp panels + kept coin list."""
    closes, fundings = {}, {}
    for op in sorted(DATA_DIR.glob("*_ohlcv.parquet")):
        coin = op.stem.replace("_ohlcv", "")
        fp = DATA_DIR / f"{coin}_funding.parquet"
        if not fp.exists():
            continue
        o = pd.read_parquet(op)
        f = pd.read_parquet(fp)
        o.index = pd.to_datetime(o.index, utc=True).normalize()
        f.index = pd.to_datetime(f.index, utc=True).normalize()
        closes[coin] = o["close"]
        fundings[coin] = f["funding"]
    coins = sorted(closes)
    close = pd.concat({c: closes[c] for c in coins}, axis=1).sort_index().astype(float)
    funding = pd.concat({c: fundings[c] for c in coins}, axis=1).reindex(close.index)
    funding = funding.astype(float)  # NaN where a coin had no funding print that day

    # Coverage + completeness validation (Codex #4/#5): pagination could truncate the
    # END of a coin's history, and silent funding gaps would read as "no carry".
    end_floor = pd.Timestamp("2026-06-15", tz="UTC")
    for c in coins:
        cmax = close[c].dropna().index.max()
        if cmax < end_floor:
            print(f"[WARN] {c}: price history ends {cmax.date()} (< 2026-06-15) — possible truncation")
        gaps = funding[c].reindex(close[c].dropna().index).isna().sum()
        if gaps > 0:
            print(f"[WARN] {c}: {gaps} trading days with missing funding (treated as 0 carry)")
    return close, funding, coins


def slice_mask(idx: pd.DatetimeIndex, lo: str, hi: str) -> pd.Series:
    lo_t = pd.Timestamp(lo, tz="UTC"); hi_t = pd.Timestamp(hi, tz="UTC")
    return (idx >= lo_t) & (idx <= hi_t)


# ---------- Gate A: IC term-structure ----------

def daily_relative_returns(close: pd.DataFrame) -> pd.DataFrame:
    ret = close.pct_change()
    return ret.sub(ret.mean(axis=1), axis=0)   # cross-sectionally demeaned


def ic_by_slice(funding_signal: pd.DataFrame, close: pd.DataFrame) -> pd.DataFrame:
    """Spearman IC of funding vs forward relative return, per IS slice x H."""
    rel = daily_relative_returns(close)
    rows = []
    for H in GATE_A_H:
        fwd = rel.shift(-1)[::-1].rolling(H).sum()[::-1]   # t+1..t+H relative return
        for si, (lo, hi) in enumerate(IS_SLICES, 1):
            hi_t = pd.Timestamp(hi, tz="UTC")
            m = slice_mask(close.index, lo, hi)
            ics = []
            for ts in close.index[m]:
                # Gate-A purity: skip dates whose t+1..t+H window leaks past the slice
                # end (Codex: slice-4 tail otherwise uses OOS returns to pick the sign).
                if ts + pd.Timedelta(days=H) > hi_t:
                    continue
                f_row = funding_signal.loc[ts]
                r_row = fwd.loc[ts]
                ok = f_row.notna() & r_row.notna()
                if ok.sum() < 6:
                    continue
                if f_row[ok].std() == 0 or r_row[ok].std() == 0:
                    continue
                rho, _ = spearmanr(f_row[ok], r_row[ok])
                if not math.isnan(rho):
                    ics.append(rho)
            ic = np.array(ics)
            if len(ic) < 10:
                rows.append({"H": H, "slice": si, "ic_mean": np.nan, "nw_t": np.nan, "n": len(ic)})
                continue
            rows.append({"H": H, "slice": si, "ic_mean": ic.mean(),
                         "nw_t": newey_west_t(pd.Series(ic)), "n": len(ic)})
    return pd.DataFrame(rows)


def decide_sign(ic_df: pd.DataFrame) -> tuple[int, bool, pd.DataFrame]:
    """sign = sign(median IS IC across all slice x H); stable if >=3/4 slices agree
    on the sign of their over-H mean IC (Codex: sign and stability are separate)."""
    per_slice = ic_df.groupby("slice")["ic_mean"].mean()
    signs = np.sign(per_slice.dropna())
    pos, neg = int((signs > 0).sum()), int((signs < 0).sum())
    stable = pos >= 3 or neg >= 3
    sign_a = int(np.sign(ic_df["ic_mean"].median())) or 1
    return sign_a, stable, per_slice.to_frame("ic_mean_over_H")


# ---------- portfolio ----------

def target_weights(funding: pd.DataFrame, W: int, sign_a: int) -> pd.DataFrame:
    """Continuous rank tilt, dollar-neutral, gross 2.0 (1.0/side)."""
    F = funding.rolling(W, min_periods=1).mean()
    ranks = F.rank(axis=1)                          # ascending: low funding = low rank
    centered = ranks.sub(ranks.mean(axis=1), axis=0)
    w = sign_a * centered
    gross = w.abs().sum(axis=1).replace(0, np.nan)
    return w.div(gross, axis=0) * 2.0               # sum|w| = 2 (1 long + 1 short)


def held_weights(target: pd.DataFrame, H: int) -> pd.DataFrame:
    """Overlapping H-phase: weight in force during day t = mean of last H daily targets,
    all known before t (shift>=1). No look-ahead."""
    return target.shift(1).rolling(H, min_periods=H).mean()


def combo_returns(close: pd.DataFrame, funding: pd.DataFrame, W: int, H: int,
                  sign_a: int) -> pd.DataFrame:
    ret = close.pct_change()
    target = target_weights(funding, W, sign_a)
    held = held_weights(target, H)
    price_only = (held * ret).sum(axis=1)
    fund_filled = funding.fillna(0.0)               # no print -> 0 funding that day
    funding_only = -(held * fund_filled).sum(axis=1)   # long pays + funding
    turn = held.diff().abs().sum(axis=1)
    cost = FEE_SIDE * turn
    total = price_only + funding_only - cost
    return pd.DataFrame({"price_only": price_only, "funding_only": funding_only,
                         "cost": cost, "total": total, "turnover": turn})


# ---------- stats ----------

def newey_west_t(x: pd.Series, lag: int = NW_LAG) -> float:
    x = x.dropna().to_numpy()
    n = len(x)
    if n < lag + 5:
        return float("nan")
    mu = x.mean()
    e = x - mu
    gamma0 = (e @ e) / n
    var = gamma0
    for k in range(1, lag + 1):
        cov = (e[k:] @ e[:-k]) / n
        var += 2 * (1 - k / (lag + 1)) * cov
    var = max(var, 0.0)                       # clamp negative HAC variance (Codex)
    se = math.sqrt(var / n)
    return mu / se if se > 0 else float("nan")


def sharpe(x: pd.Series) -> float:
    x = x.dropna()
    if len(x) < 20 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / x.std(ddof=1) * ANN


def max_dd(x: pd.Series) -> float:
    eq = (1 + x.fillna(0)).cumprod()
    return float((eq / eq.cummax() - 1).min())


def block_bootstrap_sharpe_ci(x: pd.Series, block: int) -> tuple[float, float]:
    x = x.dropna().to_numpy()
    n = len(x)
    if n < block * 3:
        return float("nan"), float("nan")
    rng = np.random.default_rng(BOOT_SEED)
    nblocks = int(np.ceil(n / block))
    starts_max = n - block
    sh = []
    for _ in range(BOOT_ITERS):
        starts = rng.integers(0, starts_max + 1, size=nblocks)
        sample = np.concatenate([x[s:s + block] for s in starts])[:n]
        sd = sample.std(ddof=1)
        if sd > 0:
            sh.append(sample.mean() / sd * ANN)
    if not sh:
        return float("nan"), float("nan")
    return float(np.percentile(sh, 5)), float(np.percentile(sh, 95))


# ---------- main ----------

def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    close, funding, coins = load_panels()
    print(f"[load] {len(coins)} coins: {coins}")
    print(f"[load] {len(close)} daily bars {close.index.min().date()} -> {close.index.max().date()}")

    # ---- Gate A ----
    ic_df = ic_by_slice(funding, close)             # funding = W=1 daily signal
    sign_a, stable, per_slice = decide_sign(ic_df)
    direction = "MOMENTUM (long high funding)" if sign_a > 0 else "CONTRARIAN (long low funding)"
    print(f"\n[Gate A] IS IC per slice (avg over H={GATE_A_H}):")
    print(per_slice.to_string(float_format=lambda v: f"{v:+.4f}"))
    print(f"[Gate A] sign={sign_a:+d} ({direction})  stable(>=3/4 slices)={stable}")
    ic_df.to_csv(RESULTS_DIR / "funding_ic_termstructure.csv", index=False, float_format="%.5f")

    # ---- funding dispersion diagnostic ----
    disp = funding.std(axis=1)
    print(f"[dispersion] median cross-sectional funding std/day = {disp.median():.6f}")

    # ---- per-combo + ensemble ----
    oos_m = slice_mask(close.index, *OOS)
    is_m = np.zeros(len(close), dtype=bool)
    for lo, hi in IS_SLICES:
        is_m |= slice_mask(close.index, lo, hi)
    combo_daily_total, combo_daily_price, combo_daily_fund = {}, {}, {}
    combo_is_total = {}
    grid_rows = []
    for W in W_GRID:
        for H in H_GRID:
            r = combo_returns(close, funding, W, H, sign_a)
            o = r[oos_m]
            combo_daily_total[(W, H)] = o["total"]
            combo_daily_price[(W, H)] = o["price_only"]
            combo_daily_fund[(W, H)] = o["funding_only"]
            combo_is_total[(W, H)] = r["total"][is_m]
            grid_rows.append({
                "W": W, "H": H,
                "oos_sharpe_total": sharpe(o["total"]),
                "oos_sharpe_price": sharpe(o["price_only"]),
                "oos_sharpe_fund": sharpe(o["funding_only"]),
                "oos_nw_t_total": newey_west_t(o["total"]),
                "oos_dd_total": max_dd(o["total"]),
                "avg_turnover": float(o["turnover"].mean()),
            })
    grid = pd.DataFrame(grid_rows)

    # ensemble = equal-weight average of the 9 daily return series
    ens_total = pd.concat(combo_daily_total, axis=1).mean(axis=1)
    ens_price = pd.concat(combo_daily_price, axis=1).mean(axis=1)
    ens_fund = pd.concat(combo_daily_fund, axis=1).mean(axis=1)
    block = 2 * max(H_GRID)
    ci_lo, ci_hi = block_bootstrap_sharpe_ci(ens_total, block)
    ens = {
        "oos_sharpe_total": sharpe(ens_total), "oos_sharpe_price": sharpe(ens_price),
        "oos_sharpe_fund": sharpe(ens_fund), "oos_nw_t_total": newey_west_t(ens_total),
        "oos_dd_total": max_dd(ens_total), "ci5": ci_lo, "ci95": ci_hi,
    }
    grid_out = pd.concat([grid, pd.DataFrame([{"W": "ENS", "H": "ENS", **{
        k: ens[k] for k in ["oos_sharpe_total", "oos_sharpe_price", "oos_sharpe_fund",
                            "oos_nw_t_total", "oos_dd_total"]}, "avg_turnover": np.nan}])],
        ignore_index=True)
    grid_out.to_csv(RESULTS_DIR / "funding_grid_oos.csv", index=False, float_format="%.4f")

    print("\n[grid] per-combo + ensemble OOS:")
    print(grid_out.to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    print(f"\n[ensemble] OOS total Sharpe = {ens['oos_sharpe_total']:+.3f} "
          f"(price {ens['oos_sharpe_price']:+.3f} | funding {ens['oos_sharpe_fund']:+.3f})")
    print(f"[ensemble] NW t = {ens['oos_nw_t_total']:+.2f}  DD = {ens['oos_dd_total']:.1%}  "
          f"bootstrap Sharpe 90% CI = [{ci_lo:+.2f}, {ci_hi:+.2f}]")

    # ---- per-coin contribution (ensemble, OOS) ----
    ret = close.pct_change()
    fund_filled = funding.fillna(0.0)
    contrib = {}
    for c in coins:
        tot_c = 0.0
        for W in W_GRID:
            for H in H_GRID:
                target = target_weights(funding, W, sign_a)
                held = held_weights(target, H)[c]
                pnl = (held * ret[c] - held * fund_filled[c])[oos_m].sum()
                tot_c += pnl / 9.0
        contrib[c] = tot_c
    pc = pd.Series(contrib).sort_values()
    pc.to_csv(RESULTS_DIR / "funding_per_coin.csv", float_format="%.5f")
    print("\n[per-coin] ensemble OOS contribution (price+funding, PRE-cost, summed):")
    print(pc.to_string(float_format=lambda v: f"{v:+.4f}"))

    # ---- secondary diagnostic: long-only (forbid shorts) ----
    lo_rows = []
    for W in W_GRID:
        for H in H_GRID:
            target = target_weights(funding, W, sign_a).clip(lower=0)
            g = target.abs().sum(axis=1).replace(0, np.nan)
            target = target.div(g, axis=0)            # renorm long-only gross 1
            held = target.shift(1).rolling(H, min_periods=H).mean()
            tot = (held * ret).sum(axis=1) - (held * fund_filled).sum(axis=1) \
                - FEE_SIDE * held.diff().abs().sum(axis=1)
            lo_rows.append(sharpe(tot[oos_m]))
    print(f"\n[diagnostic] long-only mean OOS Sharpe across 9 combos = "
          f"{np.nanmean(lo_rows):+.3f} (vs dollar-neutral ensemble "
          f"{ens['oos_sharpe_total']:+.3f}) -> cost of forbidding shorts")

    # ---- verdict ----
    s = ens["oos_sharpe_total"]
    ens_is_total = pd.concat(combo_is_total, axis=1).mean(axis=1)
    is_mean, oos_mean = ens_is_total.mean(), ens_total.mean()
    sign_flip = (np.sign(is_mean) != np.sign(oos_mean)) and is_mean != 0 and oos_mean != 0
    oos_positive = oos_mean > 0
    if not stable:
        verdict = "FAIL (Gate-A sign unstable in IS)"
    elif sign_flip:
        verdict = "FAIL (IS->OOS sign flip)"
    elif s < 0.5:
        verdict = "FAIL (Sharpe < 0.5)"
    elif s >= 1.0 and ci_lo > 0 and oos_positive:
        verdict = "PASS"
    else:
        # 0.5<=Sharpe<1.0, OR Sharpe>=1.0 with CI lower bound <=0 -> not a clean pass.
        # Codex: do not auto-FAIL the 0.5-1.0 band on CI; it is MARGINAL, CI annotated.
        verdict = "MARGINAL"
    print(f"\n[VERDICT] {verdict}  (OOS total Sharpe {s:+.3f}, CI_lo {ci_lo:+.2f}, "
          f"IS Sharpe {sharpe(ens_is_total):+.3f}, Gate-A stable {stable}, sign_flip {sign_flip})")

    # plot
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 1, figsize=(11, 8))
        (1 + ens_total.fillna(0)).cumprod().plot(ax=ax[0], label="total")
        (1 + ens_price.fillna(0)).cumprod().plot(ax=ax[0], label="price-only")
        (1 + ens_fund.fillna(0)).cumprod().plot(ax=ax[0], label="funding-only")
        ax[0].set_title(f"Funding cross-section ensemble OOS equity ({verdict}, "
                        f"sign={sign_a:+d})"); ax[0].legend(); ax[0].grid(alpha=0.3)
        disp.plot(ax=ax[1]); ax[1].set_title("Cross-sectional funding dispersion (std/day)")
        ax[1].grid(alpha=0.3)
        fig.tight_layout(); fig.savefig(RESULTS_DIR / "funding_dispersion.png", dpi=110)
        print(f"[plot] saved {RESULTS_DIR / 'funding_dispersion.png'}")
    except Exception as e:
        print(f"[plot] skipped: {e}")

    # report stub values for the markdown writer
    print("\n[SUMMARY-JSON]", {
        "coins": coins, "sign": sign_a, "stable": stable, "direction": direction,
        "ens_total": ens["oos_sharpe_total"], "ens_price": ens["oos_sharpe_price"],
        "ens_fund": ens["oos_sharpe_fund"], "ci": [ci_lo, ci_hi],
        "dd": ens["oos_dd_total"], "nw_t": ens["oos_nw_t_total"], "verdict": verdict,
    })


if __name__ == "__main__":
    main()
