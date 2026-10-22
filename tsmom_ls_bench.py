"""Layer 1-LS — long-short TSMOM walk-forward bench (contaminated diagnostic).

Spec: docs/layer-1-ls-tsmom-spec.md (v1, post-Codex).

Framing (predeclared): this is NOT a clean adjudicative OOS test — the long-short
variant was resurrected after the bear path was known. Inference is asymmetric:
FAIL on this trend-friendly sample = decisive (scoped terminal STOP); PASS only earns
a 3-month forward paper-trade. See spec.

Design points implemented here (all Codex-driven):
  - Signal/sizing/grid inherited VERBATIM from tsm_bench.py (2026-06-22), except
    tanh NOT clipped at zero (long-short) — the four documented deltas only.
  - 9-combo equal-weight ensemble, ZERO selection. Per-combo net stats reported.
  - Overlapping H-phase averaging (no i%H phase dependence).
  - Funding P&L on every position: -w * f_day. Missing-funding day -> w forced 0.
  - Costs 5 bps/side on per-coin one-way turnover; 5/10/15 bps sensitivity.
  - Path-independent gates only: rolling 6-mo windows >=60% positive; alpha vs BTC
    buy-and-hold NW-t >= 2. Bull/bear era table DESCRIPTIVE ONLY.
  - Co-primaries: 15-coin basket ensemble AND BTC-only.
  - Data gates: HL-vs-OKX return corr >= 0.95 (else trim/drop), sleeve audit table,
    cache re-validation.
  - Versioned outputs; never overwrites prior reports.

Run: uv run --with pandas --with numpy --with matplotlib --with pyarrow tsmom_ls_bench.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

RUN_TAG = "2026-07-01"
PERP_DIR = Path(__file__).parent / "data_perp"
SPOT_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"

COINS = ["BTC", "ETH", "SOL", "BNB", "XRP", "AVAX", "LINK", "DOT",
         "ADA", "TRX", "LTC", "ATOM", "NEAR", "APT", "DOGE"]

YEAR_DAYS = 365
GRID_L = [14, 28, 56]
GRID_H = [3, 7, 14]
SIGMA_WINDOW = 63
REAL_VOL_WINDOW = 20
TARGET_VOL_ANNUAL = 0.15
VOL_FLOOR_DAILY = 0.01 / math.sqrt(YEAR_DAYS)
POS_CAP = 2.0
WARMUP_DAYS = SIGMA_WINDOW + max(GRID_L)          # 119
FEE_SIDE = 0.0005                                  # 5 bps/side
FEE_SENS = [0.0005, 0.0010, 0.0015]
NW_LAG = 20
BOOT_ITERS = 2000
BOOT_SEED = 12345
BOOT_BLOCK = 2 * max(GRID_H)                       # 28

EVAL_START = pd.Timestamp("2024-03-01", tz="UTC")
EVAL_END = pd.Timestamp("2026-06-23", tz="UTC")
CORR_MIN = 0.95
ROLL_WIN, ROLL_STEP = 182, 30                      # 6-mo windows, monthly step
# descriptive only — appears in NO gate:
ERAS = {"bull(desc)": ("2024-03-01", "2025-09-30"),
        "bear(desc)": ("2025-10-01", "2026-06-23")}


# ---------- data + Step-0 gates ----------

def validate_frame(df: pd.DataFrame, name: str) -> None:
    assert df.index.is_monotonic_increasing, f"{name}: index not monotonic"
    assert df.index.is_unique, f"{name}: duplicate dates"
    assert len(df) > 200, f"{name}: only {len(df)} rows"


def load_all() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (close, funding, spot_close) wide panels, tz-aware UTC daily."""
    closes, fundings, spots = {}, {}, {}
    for c in COINS:
        o = pd.read_parquet(PERP_DIR / f"{c}_ohlcv.parquet")
        f = pd.read_parquet(PERP_DIR / f"{c}_funding.parquet")
        o.index = pd.to_datetime(o.index, utc=True).normalize()
        f.index = pd.to_datetime(f.index, utc=True).normalize()
        validate_frame(o, f"{c} ohlcv"); validate_frame(f, f"{c} funding")
        closes[c], fundings[c] = o["close"], f["funding"]
        sp = SPOT_DIR / f"{c}_USDT.parquet"
        if sp.exists():
            s = pd.read_parquet(sp)
            s.index = pd.to_datetime(s.index).tz_localize("UTC")
            spots[c] = s["close"]
    close = pd.concat(closes, axis=1).sort_index().astype(float)
    funding = pd.concat(fundings, axis=1).reindex(close.index).astype(float)
    spot = pd.concat(spots, axis=1).sort_index().astype(float) if spots else pd.DataFrame()
    assert close.index.max() >= EVAL_END, f"price panel ends {close.index.max()} < {EVAL_END}"
    return close, funding, spot


def step0_gates(close: pd.DataFrame, funding: pd.DataFrame, spot: pd.DataFrame
                ) -> dict[str, pd.Timestamp]:
    """Correlation gate + sleeve audit. Returns per-coin sleeve entry date."""
    print("\n[Step 0] sleeve audit (programmatic, per spec):")
    print(f"{'coin':6} {'px_start':12} {'fund_start':12} {'gaps_in_eval':12} "
          f"{'corr_okx':9} {'entry':12}")
    entry: dict[str, pd.Timestamp] = {}
    for c in COINS:
        px = close[c].dropna(); fu = funding[c].dropna()
        px_start, fu_start = px.index.min(), fu.index.min()
        start = max(px_start, fu_start)
        # corr gate vs OKX spot, quarterly trim if needed
        corr, corr_from = np.nan, start
        if c in spot.columns:
            probe = corr_from
            corr_from = None
            while probe <= EVAL_START:
                a = close[c].pct_change().loc[probe:]
                b = spot[c].pct_change().reindex(a.index)
                ok = a.notna() & b.notna()
                corr = a[ok].corr(b[ok]) if ok.sum() > 60 else np.nan
                if not np.isnan(corr) and corr >= CORR_MIN:   # NaN does NOT pass (Codex #1)
                    corr_from = probe
                    break
                probe = probe + pd.Timedelta(days=91)
            if corr_from is None:
                print(f"[DROP] {c}: corr vs OKX never reaches {CORR_MIN} (last={corr})")
                continue
        else:
            print(f"[WARN] {c}: no OKX spot panel for corr gate — accepting uncorroborated")
            corr_from = start
        valid_from = max(start, corr_from) + pd.Timedelta(days=WARMUP_DAYS)
        ent = max(EVAL_START, valid_from)
        # funding gaps inside the active window
        active_idx = px.index[(px.index >= ent) & (px.index <= EVAL_END)]
        gaps = int(funding[c].reindex(active_idx).isna().sum())
        entry[c] = ent
        print(f"{c:6} {str(px_start.date()):12} {str(fu_start.date()):12} "
              f"{gaps:<12d} {corr:9.4f} {str(ent.date()):12}")
        if ent > EVAL_START:
            print(f"       ^ {c} enters LATE ({ent.date()}) — logged")
    return entry


# ---------- signal / portfolio (verbatim inheritance) ----------

def target_weights(close_c: pd.Series, L: int) -> pd.Series:
    dlr = np.log(close_c / close_c.shift(1))
    sigma_daily = dlr.rolling(SIGMA_WINDOW).std()
    z = np.log(close_c / close_c.shift(L)) / (sigma_daily * math.sqrt(L))
    sig = np.tanh(z)                                   # long-short: NOT clipped
    sigma_eff = dlr.rolling(REAL_VOL_WINDOW).std().clip(lower=VOL_FLOOR_DAILY)
    psize = (TARGET_VOL_ANNUAL / math.sqrt(YEAR_DAYS) / sigma_eff).clip(upper=POS_CAP)
    return (sig * psize).fillna(0.0)


def sleeve_returns(close_c: pd.Series, funding_c: pd.Series, L: int, H: int,
                   entry: pd.Timestamp) -> pd.DataFrame:
    """One coin, one combo. Columns: price, fund, cost5, held."""
    target = target_weights(close_c, L)
    held = target.shift(1).rolling(H, min_periods=H).mean()
    held = held.where(held.index >= entry, 0.0)
    held = held.where(funding_c.notna(), 0.0)          # missing funding -> flat
    held = held.fillna(0.0)
    ret = close_c.pct_change().fillna(0.0)
    price = held * ret
    fund = -held * funding_c.fillna(0.0)               # w=0 on NaN days anyway
    cost5 = FEE_SIDE * held.diff().abs().fillna(0.0)
    return pd.DataFrame({"price": price, "fund": fund, "cost5": cost5, "held": held})


def book_returns(close: pd.DataFrame, funding: pd.DataFrame,
                 entry: dict[str, pd.Timestamp], coins: list[str]
                 ) -> dict[tuple[int, int], dict[str, pd.DataFrame]]:
    """All combos x coins sleeve frames."""
    out: dict[tuple[int, int], dict[str, pd.DataFrame]] = {}
    for L in GRID_L:
        for H in GRID_H:
            out[(L, H)] = {c: sleeve_returns(close[c], funding[c], L, H, entry[c])
                           for c in coins}
    return out


def combo_net(sleeves: dict[str, pd.DataFrame], fee_mult: float = 1.0) -> pd.Series:
    """Basket net daily return for one combo (mean over sleeves)."""
    nets = {c: s["price"] + s["fund"] - fee_mult * s["cost5"] for c, s in sleeves.items()}
    return pd.concat(nets, axis=1).mean(axis=1)


# ---------- stats ----------

def annualized_sharpe(x: pd.Series) -> float:
    x = x.dropna()
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(YEAR_DAYS)) if len(x) > 30 and sd > 0 else float("nan")


def max_drawdown(x: pd.Series) -> float:
    eq = (1.0 + x.fillna(0)).cumprod()
    return float((eq / eq.cummax() - 1).min())


def newey_west_t(x: pd.Series, lag: int = NW_LAG) -> float:
    v = x.dropna().to_numpy()
    n = len(v)
    if n < lag + 5:
        return float("nan")
    e = v - v.mean()
    var = float(e @ e) / n
    for k in range(1, lag + 1):
        var += 2 * (1 - k / (lag + 1)) * float(e[k:] @ e[:-k]) / n
    var = max(var, 0.0)
    se = math.sqrt(var / n)
    return float(v.mean() / se) if se > 0 else float("nan")


def block_bootstrap_ci(x: pd.Series, block: int = BOOT_BLOCK) -> tuple[float, float]:
    v = x.dropna().to_numpy()
    n = len(v)
    if n < block * 3:
        return float("nan"), float("nan")
    rng = np.random.default_rng(BOOT_SEED)
    nblocks = int(np.ceil(n / block))
    sh = []
    for _ in range(BOOT_ITERS):
        starts = rng.integers(0, n - block + 1, size=nblocks)
        s = np.concatenate([v[i:i + block] for i in starts])[:n]
        sd = s.std(ddof=1)
        if sd > 0:
            sh.append(s.mean() / sd * math.sqrt(YEAR_DAYS))
    return (float(np.percentile(sh, 5)), float(np.percentile(sh, 95))) if sh else (float("nan"),) * 2


def rolling_windows_positive(x: pd.Series) -> tuple[float, int]:
    """Fraction of 6-mo windows (30d step) with positive net total return."""
    x = x.dropna()
    idx = x.index
    wins, pos = 0, 0
    t = idx.min()
    while t + pd.Timedelta(days=ROLL_WIN - 1) <= idx.max():
        seg = x.loc[t:t + pd.Timedelta(days=ROLL_WIN - 1)]   # inclusive slice: 182 days exactly
        if len(seg) >= 150:
            wins += 1
            pos += int((1 + seg).prod() - 1 > 0)
        t += pd.Timedelta(days=ROLL_STEP)
    return (pos / wins if wins else float("nan")), wins


def alpha_vs_btc(y: pd.Series, btc_ret: pd.Series) -> tuple[float, float, float]:
    """OLS y = a + b*btc; return (annualized alpha, NW-t of alpha proxy, corr)."""
    df = pd.concat({"y": y, "x": btc_ret}, axis=1).dropna()
    if len(df) < 100:
        return float("nan"), float("nan"), float("nan")
    b = float(df["y"].cov(df["x"]) / df["x"].var())   # consistent ddof (Codex #4)
    resid_plus_a = df["y"] - b * df["x"]               # alpha + residual series
    a_ann = float(resid_plus_a.mean() * YEAR_DAYS)
    t = newey_west_t(resid_plus_a)                     # HAC t of the mean (b fixed)
    corr = float(df["y"].corr(df["x"]))
    return a_ann, t, corr


# ---------- evaluation of one book ----------

def evaluate_book(name: str, per_combo_net: dict[tuple[int, int], pd.Series],
                  btc_ret: pd.Series, per_combo_net10: dict, lines: list[str],
                  leave_one_out_sharpe: float | None = None) -> dict:
    ens = pd.concat(per_combo_net, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
    ens10 = pd.concat(per_combo_net10, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
    s = annualized_sharpe(ens); dd = max_drawdown(ens)
    ci_lo, ci_hi = block_bootstrap_ci(ens)
    frac_pos, n_win = rolling_windows_positive(ens)
    a_ann, a_t, corr_btc = alpha_vs_btc(ens, btc_ret)
    s10 = annualized_sharpe(ens10)
    nw = newey_west_t(ens)

    gates = {
        "sharpe>=1.0": s >= 1.0,
        "ci_lo>0": ci_lo > 0,
        "dd<=30%": dd >= -0.30,
        "roll>=60%": frac_pos >= 0.60,
        "alpha_t>=2": a_t >= 2.0,
        "sharpe10bps>=0.5": s10 >= 0.5,
    }
    if leave_one_out_sharpe is not None:
        gates["leave_out_best>=0.5"] = leave_one_out_sharpe >= 0.5

    if s < 0.5 or dd < -0.40 or (not np.isnan(frac_pos) and frac_pos < 0.40):
        verdict = "FAIL"
    elif all(gates.values()):
        verdict = "PASS"
    else:
        secondary_fails = [k for k, v in gates.items() if not v and k != "sharpe>=1.0"]
        if 0.5 <= s < 1.0 and ci_lo > 0:
            verdict = "MARGINAL"
        elif s >= 1.0 and len(secondary_fails) == 1 and dd >= -0.40:
            verdict = "MARGINAL"
        else:
            verdict = "FAIL"

    lines.append(f"\n### {name}")
    lines.append(f"- net Sharpe **{s:+.3f}** (NW t {nw:+.2f}), 90% CI [{ci_lo:+.2f}, {ci_hi:+.2f}], "
                 f"maxDD {dd:.1%}")
    lines.append(f"- rolling 6-mo windows positive: **{frac_pos:.0%}** of {n_win}")
    lines.append(f"- alpha vs BTC B&H: {a_ann:+.1%}/yr (NW t {a_t:+.2f}), corr {corr_btc:+.2f}")
    lines.append(f"- Sharpe @10bps: {s10:+.3f}")
    if leave_one_out_sharpe is not None:
        lines.append(f"- leave-out-best-coin Sharpe: {leave_one_out_sharpe:+.3f}")
    for era, (lo, hi) in ERAS.items():
        seg = ens.loc[lo:hi]
        lines.append(f"- {era}: Sharpe {annualized_sharpe(seg):+.2f} "
                     f"(total {((1+seg).prod()-1):+.1%})  [descriptive only, not a gate]")
    lines.append(f"- gates: " + ", ".join(f"{k}={'OK' if v else 'X'}" for k, v in gates.items()))
    lines.append(f"- **VERDICT: {verdict}**")
    print(f"[{name}] Sharpe {s:+.3f} CI[{ci_lo:+.2f},{ci_hi:+.2f}] DD {dd:.1%} "
          f"roll+ {frac_pos:.0%} alpha_t {a_t:+.2f} s10 {s10:+.2f} -> {verdict}")
    return {"name": name, "sharpe": s, "ci_lo": ci_lo, "dd": dd, "frac_pos": frac_pos,
            "alpha_t": a_t, "s10": s10, "verdict": verdict, "series": ens}


# ---------- main ----------

def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    close, funding, spot = load_all()
    print(f"[load] {close.shape[0]} bars x {close.shape[1]} coins, "
          f"{close.index.min().date()} -> {close.index.max().date()}")
    entry = step0_gates(close, funding, spot)
    coins = [c for c in COINS if c in entry]
    print(f"[universe] {len(coins)} sleeves active")
    assert "BTC" in coins, "BTC dropped at Step-0 — BTC-only co-primary impossible; abort"
    assert len(coins) >= 3, f"degenerate universe ({len(coins)} sleeves) — abort"

    books = book_returns(close, funding, entry, coins)
    # alpha benchmark = BTC PERP close (deliberate: it's the book's own MTM instrument,
    # i.e. the beta the book actually carries — not spot BTC; Codex flagged, decided)
    btc_bh = close["BTC"].pct_change().loc[EVAL_START:EVAL_END]

    # per-combo basket nets (5 & 10 bps) + BTC-only nets
    basket5 = {k: combo_net(v, 1.0) for k, v in books.items()}
    basket10 = {k: combo_net(v, 2.0) for k, v in books.items()}
    basket15 = {k: combo_net(v, 3.0) for k, v in books.items()}
    btc5 = {k: v["BTC"]["price"] + v["BTC"]["fund"] - v["BTC"]["cost5"] for k, v in books.items()}
    btc10 = {k: v["BTC"]["price"] + v["BTC"]["fund"] - 2 * v["BTC"]["cost5"] for k, v in books.items()}

    # per-combo table (Codex: ensemble may not launder cost-dominated combos)
    grid_rows = []
    for (L, H) in basket5:
        e5 = basket5[(L, H)].loc[EVAL_START:EVAL_END]
        e10 = basket10[(L, H)].loc[EVAL_START:EVAL_END]
        e15 = basket15[(L, H)].loc[EVAL_START:EVAL_END]
        turn = np.mean([books[(L, H)][c]["held"].diff().abs().loc[EVAL_START:EVAL_END].mean()
                        for c in coins])
        grid_rows.append({"L": L, "H": H, "sharpe_5bps": annualized_sharpe(e5),
                          "sharpe_10bps": annualized_sharpe(e10),
                          "sharpe_15bps": annualized_sharpe(e15),
                          "dd_5bps": max_drawdown(e5), "avg_daily_turnover": turn})
    grid = pd.DataFrame(grid_rows)
    grid.to_csv(RESULTS_DIR / f"tsmom_ls_grid_{RUN_TAG}.csv", index=False, float_format="%.4f")
    print("\n[grid] per-combo net (cost sensitivity):")
    print(grid.to_string(index=False, float_format=lambda v: f"{v:+.3f}"))

    # per-coin net contribution (post-cost) under the ensemble
    contrib = {}
    for c in coins:
        tot = 0.0
        for k in books:
            s = books[k][c]
            tot += float((s["price"] + s["fund"] - s["cost5"]).loc[EVAL_START:EVAL_END].sum()) / len(books)
        contrib[c] = tot / len(coins)      # basket sleeve divisor (Codex #7)
    pc = pd.Series(contrib).sort_values()
    pc.to_csv(RESULTS_DIR / f"tsmom_ls_per_coin_{RUN_TAG}.csv", header=["net_contrib_post_cost"])
    print("\n[per-coin] ensemble net contribution (POST-cost):")
    print(pc.to_string(float_format=lambda v: f"{v:+.4f}"))
    best_coin = pc.idxmax()

    # leave-out-best basket ensemble
    loo5 = {k: combo_net({c: v for c, v in books[k].items() if c != best_coin}, 1.0)
            for k in books}
    loo_ens = pd.concat(loo5, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
    loo_sharpe = annualized_sharpe(loo_ens)
    print(f"[leave-one-out] drop {best_coin}: ensemble Sharpe {loo_sharpe:+.3f}")

    lines = [f"# Layer 1-LS Report — {RUN_TAG}", "",
             "Contaminated diagnostic (see spec): FAIL is decisive; PASS only earns a "
             "3-month forward paper-trade.", ""]

    res_basket = evaluate_book("15-coin basket ensemble", basket5, btc_bh, basket10,
                               lines, leave_one_out_sharpe=loo_sharpe)
    res_btc = evaluate_book("BTC-only LS TSM", btc5, btc_bh, btc10, lines)

    # cross-reporting: basket vs BTC-only correlation
    corr_books = float(res_basket["series"].corr(res_btc["series"]))
    lines.append(f"\n- correlation(basket ensemble, BTC-only TSM) = {corr_books:+.2f}")
    print(f"[cross] corr(basket, BTC-only) = {corr_books:+.2f}")

    # decomposition (ensemble, price vs funding vs cost)
    pr = pd.concat({k: pd.concat({c: books[k][c]["price"] for c in coins}, axis=1).mean(axis=1)
                    for k in books}, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
    fu = pd.concat({k: pd.concat({c: books[k][c]["fund"] for c in coins}, axis=1).mean(axis=1)
                    for k in books}, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
    lines.append(f"- decomposition (basket ens, cum over eval): price {(pr.sum()):+.1%}, "
                 f"funding {(fu.sum()):+.1%}")

    # verdict block
    lines.append("\n## Decision (predeclared semantics)")
    if res_basket["verdict"] == "FAIL" and res_btc["verdict"] == "FAIL":
        decision = ("BOTH co-primaries FAIL -> scoped terminal STOP for Layer 1 "
                    "(retail daily systematic TSM/cross-section, US-reachable liquid crypto).")
    else:
        passing = [r["name"] for r in (res_basket, res_btc) if r["verdict"] == "PASS"]
        marginal = [r["name"] for r in (res_basket, res_btc) if r["verdict"] == "MARGINAL"]
        parts = []
        if passing:
            parts.append(f"PASS ({', '.join(passing)}) -> 3-month forward paper-trade ticket")
        if marginal:
            parts.append(f"MARGINAL ({', '.join(marginal)}) -> default STOP; author may elect paper-trade")
        decision = "; ".join(parts) + ". No capital before a paper-trade pass."
    lines.append(decision)
    print(f"\n[DECISION] {decision}")

    # plot
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
        (1 + res_basket["series"].fillna(0)).cumprod().plot(ax=ax[0], label="basket ens")
        (1 + res_btc["series"].fillna(0)).cumprod().plot(ax=ax[0], label="BTC-only")
        (1 + btc_bh.fillna(0)).cumprod().plot(ax=ax[0], label="BTC B&H", alpha=0.5)
        ax[0].legend(); ax[0].set_title(f"Layer 1-LS equity ({RUN_TAG})"); ax[0].grid(alpha=0.3)
        eq = (1 + res_basket["series"].fillna(0)).cumprod()
        (eq / eq.cummax() - 1).plot(ax=ax[1]); ax[1].set_title("basket drawdown"); ax[1].grid(alpha=0.3)
        netexp = pd.concat({k: pd.concat({c: books[k][c]["held"] for c in coins}, axis=1).mean(axis=1)
                            for k in books}, axis=1).mean(axis=1).loc[EVAL_START:EVAL_END]
        netexp.plot(ax=ax[2]); ax[2].set_title("basket net exposure (avg sleeve weight)")
        ax[2].axhline(0, color="k", lw=0.5); ax[2].grid(alpha=0.3)
        fig.tight_layout(); fig.savefig(RESULTS_DIR / f"tsmom_ls_equity_{RUN_TAG}.png", dpi=110)
        print(f"[plot] saved tsmom_ls_equity_{RUN_TAG}.png")
    except Exception as e:
        print(f"[plot] skipped: {e}")

    report = Path(__file__).parent / f"LAYER_1LS_REPORT_{RUN_TAG}.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"[report] {report}")


if __name__ == "__main__":
    main()
