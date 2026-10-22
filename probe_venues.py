"""Find a perp venue reachable from here with funding history back to 2024-01.

Probes several exchanges for BTC funding depth + reachability. Run:
  uv run --with ccxt probe_venues.py
"""
from __future__ import annotations

import time
import ccxt

NEED_BEFORE = ccxt.Exchange.parse8601("2024-01-01T00:00:00Z")
CANDIDATES = [
    ("bybit", "BTC/USDT:USDT"),
    ("gate", "BTC/USDT:USDT"),
    ("kucoinfutures", "BTC/USDT:USDT"),
    ("bitget", "BTC/USDT:USDT"),
    ("hyperliquid", "BTC/USDC:USDC"),
    ("mexc", "BTC/USDT:USDT"),
    ("htx", "BTC/USDT:USDT"),
    ("coinex", "BTC/USDT:USDT"),
]


def earliest(ex, symbol, max_pages=80):
    since = ccxt.Exchange.parse8601("2023-09-01T00:00:00Z")
    seen_min = None
    pages = 0
    while pages < max_pages:
        batch = ex.fetch_funding_rate_history(symbol, since=since, limit=200)
        if not batch:
            break
        ts0, tsN = batch[0]["timestamp"], batch[-1]["timestamp"]
        seen_min = ts0 if seen_min is None else min(seen_min, ts0)
        if tsN <= since or len(batch) < 100:
            break
        since = tsN + 1
        pages += 1
        time.sleep(ex.rateLimit / 1000.0)
    return seen_min


def main():
    for exid, sym in CANDIDATES:
        print(f"\n=== {exid} {sym} ===")
        try:
            ex = getattr(ccxt, exid)({"enableRateLimit": True})
            ex.load_markets()
        except Exception as e:
            print(f"  load_markets FAIL: {type(e).__name__}: {str(e)[:120]}")
            continue
        if sym not in ex.markets:
            alts = [m for m in ex.markets if m.startswith("BTC/") and ":" in m][:5]
            print(f"  {sym} not found; BTC perps: {alts}")
            continue
        try:
            e = earliest(ex, sym)
            if e:
                ok = "OK" if e <= NEED_BEFORE else "SHORT"
                print(f"  earliest funding = {ccxt.Exchange.iso8601(e)}  [{ok}]")
            else:
                print("  no funding rows returned")
        except Exception as e:
            print(f"  funding FAIL: {type(e).__name__}: {str(e)[:120]}")


if __name__ == "__main__":
    main()
