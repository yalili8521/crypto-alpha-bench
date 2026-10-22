"""Run alpha101 formulas on the crypto basket and compute cross-sectional IC.

Run: python bench.py [--horizon 1]
"""
from __future__ import annotations

import argparse
import importlib
import math
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

DATA_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"
MIN_SYMBOLS_PER_ROW = 6
ZOO = "alpha101"
N_ALPHAS = 101


def load_panel() -> dict[str, pd.DataFrame]:
    """Read every parquet under data/, stack into wide OHLCV panel.

    Returns dict with keys open/high/low/close/volume/vwap/returns; each value is a
    wide DataFrame (rows=date, cols=symbol).
    """
    frames: dict[str, pd.DataFrame] = {}
    for parq in sorted(DATA_DIR.glob("*.parquet")):
        sym = parq.stem.replace("_", "/")
        df = pd.read_parquet(parq)
        frames[sym] = df

    fields = ["open", "high", "low", "close", "volume"]
    panel = {f: pd.concat({s: frames[s][f] for s in frames}, axis=1) for f in fields}
    panel["vwap"] = (panel["high"] + panel["low"] + panel["close"]) / 3.0  # daily proxy
    panel["returns"] = panel["close"].pct_change()
    for f in panel:
        panel[f] = panel[f].sort_index().astype(np.float64)
    return panel


def discover_alphas() -> list[tuple[str, dict, callable]]:
    """Import every alpha_NNN module under the alpha101 zoo."""
    found: list[tuple[str, dict, callable]] = []
    for i in range(1, N_ALPHAS + 1):
        modname = f"src.factors.zoo.{ZOO}.alpha_{i:03d}"
        try:
            mod = importlib.import_module(modname)
            meta = getattr(mod, "__alpha_meta__", {})
            compute = getattr(mod, "compute", None)
            if compute is None:
                continue
            found.append((meta.get("id", f"alpha{i:03d}"), meta, compute))
        except Exception:
            continue
    return found


def ic_series(factor: pd.DataFrame, fwd_ret: pd.DataFrame) -> pd.Series:
    """Per-row Spearman correlation between factor and forward return.

    Skips rows with fewer than MIN_SYMBOLS_PER_ROW valid pairs.
    """
    factor, fwd_ret = factor.align(fwd_ret, join="inner")
    out: dict[pd.Timestamp, float] = {}
    for ts, f_row in factor.iterrows():
        r_row = fwd_ret.loc[ts]
        mask = f_row.notna() & r_row.notna()
        if mask.sum() < MIN_SYMBOLS_PER_ROW:
            continue
        f_vals = f_row[mask].to_numpy()
        r_vals = r_row[mask].to_numpy()
        if np.allclose(f_vals.std(), 0) or np.allclose(r_vals.std(), 0):
            continue
        rho, _ = spearmanr(f_vals, r_vals)
        if not math.isnan(rho):
            out[ts] = float(rho)
    return pd.Series(out, dtype=float).sort_index()


def summarize(ic: pd.Series) -> dict[str, float]:
    n = len(ic)
    if n < 30:
        return {"n_obs": n, "ic_mean": np.nan, "ic_std": np.nan, "ir": np.nan,
                "t_stat": np.nan, "pos_ratio": np.nan}
    mean, std = float(ic.mean()), float(ic.std(ddof=1))
    ir = mean / std if std > 0 else np.nan
    t_stat = mean / (std / math.sqrt(n)) if std > 0 else np.nan
    return {
        "n_obs": n,
        "ic_mean": mean,
        "ic_std": std,
        "ir": ir,
        "t_stat": t_stat,
        "pos_ratio": float((ic > 0).mean()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=1, help="Forward-return horizon in bars (default 1)")
    args = ap.parse_args()

    print(f"[load] panel from {DATA_DIR}")
    panel = load_panel()
    n_rows, n_syms = panel["close"].shape
    print(f"[load] {n_rows} bars x {n_syms} symbols, {panel['close'].index.min().date()} -> {panel['close'].index.max().date()}")

    fwd_ret = panel["close"].pct_change(args.horizon).shift(-args.horizon)

    alphas = discover_alphas()
    print(f"[load] {len(alphas)} alpha modules discovered")

    rows: list[dict] = []
    skipped: list[tuple[str, str]] = []
    for i, (aid, meta, compute) in enumerate(alphas, 1):
        if meta.get("requires_sector"):
            skipped.append((aid, "requires_sector"))
            continue
        missing = [c for c in meta.get("columns_required", []) if c not in panel]
        if missing:
            skipped.append((aid, f"missing:{missing}"))
            continue
        try:
            factor = compute(panel)
        except Exception as e:
            skipped.append((aid, f"compute_err:{type(e).__name__}"))
            continue
        try:
            ic = ic_series(factor, fwd_ret)
            stats = summarize(ic)
        except Exception as e:
            skipped.append((aid, f"ic_err:{type(e).__name__}"))
            continue
        stats.update({
            "alpha_id": aid,
            "theme": ",".join(meta.get("theme", [])),
            "nickname": meta.get("nickname", ""),
        })
        rows.append(stats)
        if i % 10 == 0:
            print(f"[bench] {i}/{len(alphas)}...")

    df = pd.DataFrame(rows).set_index("alpha_id")
    df = df.sort_values("ir", key=lambda s: s.abs(), ascending=False)
    cols = ["nickname", "theme", "n_obs", "ic_mean", "ic_std", "ir", "t_stat", "pos_ratio"]
    df = df[cols]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = RESULTS_DIR / f"alpha101_crypto_h{args.horizon}.csv"
    df.to_csv(out_csv, float_format="%.5f")
    print(f"\n[done] {len(df)} alphas evaluated, {len(skipped)} skipped")
    print(f"[done] CSV: {out_csv}")

    print(f"\n=== Top 15 by |IR| (h={args.horizon}) ===")
    print(df.head(15).to_string(float_format=lambda x: f"{x:+.4f}"))
    print(f"\n=== Skipped ({len(skipped)}) ===")
    for aid, reason in skipped[:30]:
        print(f"  {aid:18} {reason}")
    if len(skipped) > 30:
        print(f"  ... and {len(skipped) - 30} more")


if __name__ == "__main__":
    main()
