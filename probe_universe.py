"""Step-0 feasibility gate for Option A (expanded-universe TSM rerun).

Question Codex posed: do Hyperliquid perps supply ENOUGH names beyond the current 15
that (a) have price history back to 2024-01 and (b) have real liquidity — or is A
infeasible (=> STOP, don't invent backup #3)?

One metaAndAssetCtxs call gives every coin's day volume + OI + current funding; rank by
volume, then probe OHLCV start date for the top candidates. Run:
  uv run --with ccxt --with pandas probe_universe.py
"""
from __future__ import annotations

import time
import ccxt

CURRENT_15 = {"BTC", "ETH", "SOL", "BNB", "XRP", "AVAX", "LINK", "DOT",
              "ADA", "TRX", "LTC", "ATOM", "NEAR", "APT", "DOGE"}
NEED_BEFORE = ccxt.Exchange.parse8601("2024-01-01T00:00:00Z")
START = ccxt.Exchange.parse8601("2023-01-01T00:00:00Z")
TOP_N = 50                      # screen the 50 most liquid perps
MIN_DAY_VOL_USD = 20_000_000   # liquidity floor: $20M/day notional


def ohlcv_start(ex, coin):
    try:
        b = ex.fetch_ohlcv(f"{coin}/USDC:USDC", timeframe="1d", since=START, limit=1500)
        return b[0][0] if b else None
    except Exception as e:
        return f"ERR:{type(e).__name__}"


def main():
    ex = ccxt.hyperliquid({"enableRateLimit": True})
    ex.load_markets()
    meta, ctxs = ex.publicPostInfo({"type": "metaAndAssetCtxs"})
    rows = []
    for u, c in zip(meta["universe"], ctxs):
        name = u["name"]
        vol = float(c.get("dayNtlVlm") or 0)
        oi = float(c.get("openInterest") or 0)
        fund = float(c.get("funding") or 0)
        rows.append({"coin": name, "day_vol": vol, "oi": oi, "funding_1h": fund})
    rows.sort(key=lambda r: r["day_vol"], reverse=True)
    top = rows[:TOP_N]

    print(f"hyperliquid: {len(rows)} perps; screening top {TOP_N} by day volume")
    print(f"{'coin':8} {'day_vol($M)':12} {'OI($M)':10} {'fund/8h~':10} {'ohlcv_start':22} {'flags'}")
    feasible_new = []
    for r in top:
        coin = r["coin"]
        st = ohlcv_start(ex, coin)
        time.sleep(0.7)
        if isinstance(st, int):
            iso = ccxt.Exchange.iso8601(st)
            hist_ok = st <= NEED_BEFORE
        else:
            iso, hist_ok = str(st), False
        liq_ok = r["day_vol"] >= MIN_DAY_VOL_USD
        in15 = coin in CURRENT_15
        flags = []
        if in15: flags.append("in15")
        if hist_ok: flags.append("hist_ok")
        else: flags.append("SHORT")
        if liq_ok: flags.append("liq_ok")
        else: flags.append("thin")
        fund_8h = r["funding_1h"] * 8 * 100  # 1h rate -> ~8h %, rough display
        print(f"{coin:8} {r['day_vol']/1e6:>11.1f} {r['oi']/1e6:>9.1f} {fund_8h:>9.4f}% {iso:22} {','.join(flags)}")
        if hist_ok and liq_ok and not in15:
            feasible_new.append(coin)

    n_hist_liq = sum(1 for r in top if r["day_vol"] >= MIN_DAY_VOL_USD)  # liquidity only, pre-history
    print(f"\n[feasibility] NEW coins (not in current 15) with history->2024-01 AND >=${MIN_DAY_VOL_USD/1e6:.0f}M/day:")
    print(f"  count = {len(feasible_new)}: {feasible_new}")
    print(f"[feasibility] current-15 + new = {15 + len(feasible_new)} total candidate universe")
    print(f"[feasibility] GATE: expansion is meaningful if new >= ~15 (doubles the basket). "
          f"new={len(feasible_new)} -> {'FEASIBLE' if len(feasible_new) >= 15 else 'MARGINAL/INFEASIBLE'}")


if __name__ == "__main__":
    main()
