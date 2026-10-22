"""
Time-Series Momentum (TSM) bench on the 15-coin USDT basket.

Spec: docs/layer-1-tsm-spec.md (post-Codex revision)

Key design choices (all from the spec — do NOT change without updating the spec):
  - Signal:  max(0, tanh(z)) where z = ln(P_t/P_{t-L}) / (sigma_63_daily * sqrt(L))
             (long-only spot — long-short variant requires perp funding, deferred)
  - Sizing:  per-coin position = clip( target_vol_annual / sqrt(365) / max(sigma_20d, floor) , 0, 2x)
  - Aggreg:  equal-weight 15 sleeves, basket daily return is mean of per-coin returns
  - Costs:   bucketed by liquidity tier (BTC/ETH 0.15%, large 0.25%, mid 0.40%)
  - Grid:    L in {14,28,56} x H in {3,7,14} = 9 combos
  - IS:      4 anchored quarterly slices for parameter selection; winner = median slice Sharpe
  - OOS:     single shot 2025-07..2026-06, no retuning
  - t-stat:  Newey-West HAC lag=20 (covers up to 14-day H overlap)

Crypto convention: 365 trading days/year (24/7 market).

Run: py tsm_bench.py
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"

# ---- Spec parameters ----------------------------------------------------------

COST_TIERS = {
    # Tier 1 (megacap)
    "BTC/USDT": 0.0015, "ETH/USDT": 0.0015,
    # Tier 2 (large-cap)
    "SOL/USDT": 0.0025, "BNB/USDT": 0.0025, "XRP/USDT": 0.0025,
    "ADA/USDT": 0.0025, "DOGE/USDT": 0.0025, "TRX/USDT": 0.0025,
    "LTC/USDT": 0.0025, "LINK/USDT": 0.0025, "DOT/USDT": 0.0025,
    "AVAX/USDT": 0.0025,
    # Tier 3 (mid-cap)
    "ATOM/USDT": 0.0040, "NEAR/USDT": 0.0040, "APT/USDT": 0.0040,
}

GRID_L = [14, 28, 56]
GRID_H = [3, 7, 14]

YEAR_DAYS = 365  # crypto is 24/7
TARGET_VOL_ANNUAL = 0.15
VOL_FLOOR_DAILY = 0.01 / math.sqrt(YEAR_DAYS)  # 1% annualized floor
POS_CAP = 2.0
SIGMA_WINDOW = 63
REAL_VOL_WINDOW = 20
NW_LAG = 20

IS_SLICES = [
    ("2024-07-01", "2024-09-30"),
    ("2024-10-01", "2024-12-31"),
    ("2025-01-01", "2025-03-31"),
    ("2025-04-01", "2025-06-30"),
]
OOS_START = "2025-07-01"
OOS_END = "2026-06-30"


# ---- Data ---------------------------------------------------------------------

def load_close_panel() -> pd.DataFrame:
    """Wide DataFrame: rows=date, cols=symbol, values=close."""
    frames: dict[str, pd.Series] = {}
    for parq in sorted(DATA_DIR.glob("*.parquet")):
        sym = parq.stem.replace("_", "/")
        frames[sym] = pd.read_parquet(parq)["close"]
    panel = pd.concat(frames, axis=1).sort_index().astype(np.float64)
    return panel


# ---- Signal + sizing ----------------------------------------------------------

def signal_long_only(close: pd.Series, L: int) -> pd.Series:
    """Vol-scaled log-return z-score, clipped to non-negative tanh.

    z = (L-day log return) / (L-day vol from daily sigma_63).
    """
    daily_log_ret = np.log(close / close.shift(1))
    sigma_daily = daily_log_ret.rolling(SIGMA_WINDOW).std()
    log_ret_L = np.log(close / close.shift(L))
    z = log_ret_L / (sigma_daily * math.sqrt(L))
    return np.tanh(z).clip(lower=0.0)


def position_size(close: pd.Series) -> pd.Series:
    """Per-coin vol-target position size, vol-floored, capped at 2x."""
    daily_log_ret = np.log(close / close.shift(1))
    sigma_real = daily_log_ret.rolling(REAL_VOL_WINDOW).std()
    sigma_eff = sigma_real.clip(lower=VOL_FLOOR_DAILY)
    daily_target = TARGET_VOL_ANNUAL / math.sqrt(YEAR_DAYS)
    return (daily_target / sigma_eff).clip(upper=POS_CAP)


# ---- Simulation ---------------------------------------------------------------

def simulate_one_coin(close: pd.Series, L: int, H: int, cost_per_rt: float
                      ) -> pd.Series:
    """Run one coin's TSM strategy. Returns daily P&L (after cost).

    Rebalance every H bars (bar-index modulo H). Position held constant
    between rebalances. Daily P&L = held_yesterday * close.pct_change.

    Cost note (post-Codex review 2026-06-22): cost_per_rt is the full ROUND-TRIP
    cost (buy + sell). Each rebalance is a ONE-WAY trade of size |Delta pos|,
    so we charge `0.5 * cost_per_rt` per unit of turnover. The original code
    charged the full round-trip per rebalance, double-counting the cost.
    """
    sig = signal_long_only(close, L)
    psize = position_size(close)
    target = (sig * psize).fillna(0.0)

    cost_per_oneway = 0.5 * cost_per_rt
    n = len(target)
    held = np.zeros(n, dtype=float)
    cost = np.zeros(n, dtype=float)
    last_pos = 0.0
    for i in range(n):
        if i % H == 0:
            new_pos = float(target.iat[i]) if pd.notna(target.iat[i]) else 0.0
            cost[i] = abs(new_pos - last_pos) * cost_per_oneway
            last_pos = new_pos
        held[i] = last_pos

    daily_ret = close.pct_change().fillna(0.0).values
    held_series = pd.Series(held, index=close.index)
    cost_series = pd.Series(cost, index=close.index)
    pnl = held_series.shift(1).fillna(0.0) * daily_ret - cost_series
    return pnl


def simulate_basket(close_panel: pd.DataFrame, L: int, H: int
                    ) -> tuple[pd.Series, dict[str, pd.Series]]:
    """Equal-weight basket. Returns (basket_daily_returns, per_coin_pnl_dict)."""
    per_coin: dict[str, pd.Series] = {}
    for sym in close_panel.columns:
        cost = COST_TIERS.get(sym, 0.0025)
        per_coin[sym] = simulate_one_coin(close_panel[sym], L, H, cost)
    basket = pd.DataFrame(per_coin).mean(axis=1)
    return basket, per_coin


# ---- Stats --------------------------------------------------------------------

def newey_west_se(x: np.ndarray, lag: int) -> float:
    """HAC standard error of the sample mean (Bartlett kernel, lag q)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return float("nan")
    e = x - x.mean()
    var = float((e * e).sum() / n)  # gamma_0
    for k in range(1, lag + 1):
        if k >= n:
            break
        w = 1.0 - k / (lag + 1)
        gamma_k = float((e[k:] * e[:-k]).sum() / n)
        var += 2.0 * w * gamma_k
    var = max(var, 0.0)
    return math.sqrt(var / n)


def annualized_sharpe(daily_ret: pd.Series) -> float:
    sd = daily_ret.std(ddof=1)
    if sd == 0 or len(daily_ret) < 2 or math.isnan(sd):
        return float("nan")
    return float(daily_ret.mean() / sd * math.sqrt(YEAR_DAYS))


def max_drawdown(daily_ret: pd.Series) -> float:
    eq = (1.0 + daily_ret).cumprod()
    peak = eq.cummax()
    return float(((eq - peak) / peak).min())


def summarize(ret: pd.Series) -> dict:
    if len(ret) < 30:
        return dict(sharpe=float("nan"), max_dd=float("nan"),
                    t_nw=float("nan"), n_days=len(ret))
    sharpe = annualized_sharpe(ret)
    dd = max_drawdown(ret)
    se = newey_west_se(ret.values, NW_LAG)
    t_nw = float(ret.mean() / se) if se and se > 0 else float("nan")
    return dict(sharpe=sharpe, max_dd=dd, t_nw=t_nw, n_days=len(ret))


# ---- Reporting ----------------------------------------------------------------

def write_report(grid_df: pd.DataFrame, winner: pd.Series, pc_df: pd.DataFrame,
                 verdict: str) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR.parent / "LAYER_1_REPORT.md"
    lines = []
    lines.append("# Layer 1 — TSM Bench Results")
    lines.append("")
    lines.append("**Date generated**: see file mtime")
    lines.append("")
    lines.append(f"**Verdict**: {verdict}")
    lines.append("")
    lines.append("## Grid summary (9 combos, ranked by IS median slice Sharpe)")
    lines.append("")
    lines.append(grid_df.to_markdown(index=False, floatfmt="+.4f"))
    lines.append("")
    lines.append(f"## Winner: L={int(winner['L'])}, H={int(winner['H'])}")
    lines.append("")
    lines.append(f"- IS median slice Sharpe (4 slices): **{winner['is_median_sharpe']:+.3f}**")
    lines.append(f"- IS mean slice Sharpe (sanity check): {winner['is_mean_sharpe']:+.3f}")
    lines.append(f"- OOS Sharpe (2025-07..2026-06): **{winner['oos_sharpe']:+.3f}**")
    lines.append(f"- OOS Newey-West t-stat (lag=20): **{winner['oos_t_nw']:+.3f}**")
    lines.append(f"- OOS max DD: {winner['oos_max_dd']:+.3f}")
    lines.append(f"- OOS n_days: {int(winner['oos_n_days'])}")
    lines.append("")
    lines.append("## Per-coin OOS breakdown (winner combo)")
    lines.append("")
    lines.append(pc_df.to_markdown(index=False, floatfmt="+.4f"))
    lines.append("")
    lines.append("## Pass criteria check")
    lines.append("")
    lines.append("| Criterion | Threshold | Actual | Pass? |")
    lines.append("|---|---|---|---|")
    sh_ok = "✅" if winner["oos_sharpe"] >= 1.0 else (
        "⚠️" if winner["oos_sharpe"] >= 0.5 else "❌")
    dd_ok = "✅" if winner["oos_max_dd"] >= -0.30 else (
        "⚠️" if winner["oos_max_dd"] >= -0.40 else "❌")
    sign_ok = "✅" if winner["oos_sharpe"] > 0 and winner["is_median_sharpe"] > 0 else "❌"
    lines.append(f"| OOS Sharpe (after costs) | ≥ 1.0 pass / ≥ 0.5 marginal | "
                 f"{winner['oos_sharpe']:+.3f} | {sh_ok} |")
    lines.append(f"| OOS Max DD | ≥ -0.30 pass / ≥ -0.40 marginal | "
                 f"{winner['oos_max_dd']:+.3f} | {dd_ok} |")
    lines.append(f"| Sign-stable IS→OOS | both > 0 | "
                 f"IS {winner['is_median_sharpe']:+.3f} / OOS {winner['oos_sharpe']:+.3f} "
                 f"| {sign_ok} |")
    lines.append("")
    lines.append("## Files")
    lines.append("")
    lines.append("- `results/tsm_grid_summary.csv`")
    lines.append("- `results/tsm_per_coin.csv`")
    lines.append("- `results/tsm_equity_curves.png`")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ---- Main ---------------------------------------------------------------------

def main() -> None:
    close_panel = load_close_panel()
    n_rows, n_syms = close_panel.shape
    print(f"[load] {n_rows} bars x {n_syms} symbols, "
          f"{close_panel.index.min().date()} -> {close_panel.index.max().date()}")
    print(f"[load] coins: {list(close_panel.columns)}")
    print(f"[grid] {len(GRID_L) * len(GRID_H)} combos: "
          f"L={GRID_L} x H={GRID_H}")

    rows: list[dict] = []
    basket_cache: dict[tuple[int, int], pd.Series] = {}
    per_coin_cache: dict[tuple[int, int], dict[str, pd.Series]] = {}

    for L in GRID_L:
        for H in GRID_H:
            print(f"[grid] L={L:3d} H={H:3d}...")
            basket_ret, per_coin = simulate_basket(close_panel, L, H)
            basket_cache[(L, H)] = basket_ret
            per_coin_cache[(L, H)] = per_coin

            slice_sharpes = []
            for s_start, s_end in IS_SLICES:
                seg = basket_ret.loc[s_start:s_end]
                if len(seg) >= 30:
                    sh = annualized_sharpe(seg)
                    if not math.isnan(sh):
                        slice_sharpes.append(sh)
            is_median = float(np.median(slice_sharpes)) if slice_sharpes else float("nan")
            is_mean = float(np.mean(slice_sharpes)) if slice_sharpes else float("nan")

            oos = summarize(basket_ret.loc[OOS_START:OOS_END])
            rows.append(dict(
                L=L, H=H,
                is_median_sharpe=is_median,
                is_mean_sharpe=is_mean,
                n_slices=len(slice_sharpes),
                oos_sharpe=oos["sharpe"],
                oos_t_nw=oos["t_nw"],
                oos_max_dd=oos["max_dd"],
                oos_n_days=oos["n_days"],
            ))

    grid_df = pd.DataFrame(rows).sort_values("is_median_sharpe", ascending=False)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    grid_path = RESULTS_DIR / "tsm_grid_summary.csv"
    grid_df.to_csv(grid_path, index=False, float_format="%.4f")
    print(f"\n[done] grid -> {grid_path}")
    print(grid_df.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))

    # Winner: top by IS median slice Sharpe. Tie-break by IS mean.
    winner = grid_df.iloc[0]
    L_w, H_w = int(winner["L"]), int(winner["H"])

    # Per-coin OOS breakdown for winner
    per_coin_oos = []
    for sym, pnl in per_coin_cache[(L_w, H_w)].items():
        oos = pnl.loc[OOS_START:OOS_END]
        per_coin_oos.append(dict(
            symbol=sym,
            tier_cost=COST_TIERS.get(sym, 0.0025),
            oos_sharpe=annualized_sharpe(oos),
            oos_max_dd=max_drawdown(oos),
            oos_mean_daily=float(oos.mean()),
        ))
    pc_df = pd.DataFrame(per_coin_oos).sort_values("oos_sharpe", ascending=False)
    pc_path = RESULTS_DIR / "tsm_per_coin.csv"
    pc_df.to_csv(pc_path, index=False, float_format="%.5f")
    print(f"\n[done] per-coin -> {pc_path}")
    print(pc_df.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))

    # Equity curves for top 3 by IS median Sharpe
    fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    for _, row in grid_df.head(3).iterrows():
        Lr, Hr = int(row["L"]), int(row["H"])
        r = basket_cache[(Lr, Hr)].loc[IS_SLICES[0][0]:OOS_END].fillna(0.0)
        eq = (1.0 + r).cumprod()
        axes[0].plot(eq.index, eq.values, label=f"L={Lr}, H={Hr}")
        peak = eq.cummax()
        axes[1].plot(eq.index, ((eq - peak) / peak).values, label=f"L={Lr}, H={Hr}")
    for ax in axes:
        ax.axvline(pd.Timestamp(OOS_START), color="gray", linestyle="--", alpha=0.6)
        ax.legend(loc="best")
        ax.grid(True, alpha=0.3)
    axes[0].set_title("Top 3 TSM combos — basket equity curves (post-cost, vol-targeted)")
    axes[0].set_ylabel("Cumulative growth")
    axes[1].set_title("Drawdown")
    axes[1].set_ylabel("Drawdown")
    axes[1].axhline(0, color="black", linewidth=0.5)
    fig.tight_layout()
    eq_path = RESULTS_DIR / "tsm_equity_curves.png"
    fig.savefig(eq_path, dpi=100)
    plt.close(fig)
    print(f"\n[done] equity curves -> {eq_path}")

    # Verdict
    s, dd = winner["oos_sharpe"], winner["oos_max_dd"]
    sign_stable = (winner["is_median_sharpe"] > 0 and s > 0)
    if s >= 1.0 and dd >= -0.30 and sign_stable:
        verdict = "PASS — proceed to Layer 2 (funding-rate overlay)"
    elif 0.5 <= s < 1.0 and dd >= -0.40 and sign_stable:
        verdict = "MARGINAL — keep TSM, require Layer 2 confirmation before deploy"
    else:
        verdict = "FAIL — drop TSM, pivot to funding-rate cross-section (Layer 1 backup)"
    print(f"\n[winner] L={L_w} H={H_w}")
    print(f"  IS median Sharpe (4 slices): {winner['is_median_sharpe']:+.3f}")
    print(f"  OOS Sharpe:                  {s:+.3f}")
    print(f"  OOS t-stat (NW lag=20):      {winner['oos_t_nw']:+.3f}")
    print(f"  OOS max DD:                  {dd:+.3f}")
    print(f"\n[verdict] {verdict}")

    report_path = write_report(grid_df, winner, pc_df, verdict)
    print(f"[done] report -> {report_path}")


if __name__ == "__main__":
    main()
