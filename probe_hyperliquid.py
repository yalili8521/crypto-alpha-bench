"""Verify Hyperliquid per-coin coverage: funding depth + interval + OHLCV depth.

Decides the final universe for the funding bench. Run:
  uv run --with ccxt probe_hyperliquid.py
"""
from __future__ import annotations

import time
import ccxt

COINS = ["BTC", "ETH", "SOL", "BNB", "XRP", "AVAX", "LINK", "DOT",
         "ADA", "TRX", "LTC", "ATOM", "NEAR", "APT", "DOGE"]
NEED_BEFORE = ccxt.Exchange.parse8601("2024-01-01T00:00:00Z")
START = ccxt.Exchange.parse8601("2023-01-01T00:00:00Z")


def earliest_funding(ex, sym, max_pages=200):
    since, seen_min, pages, interval = START, None, 0, None
    while pages < max_pages:
        batch = ex.fetch_funding_rate_history(sym, since=since, limit=500)
        if not batch:
            break
        if interval is None and len(batch) >= 2:
            interval = (batch[1]["timestamp"] - batch[0]["timestamp"]) / 3600000.0
        ts0, tsN = batch[0]["timestamp"], batch[-1]["timestamp"]
        seen_min = ts0 if seen_min is None else min(seen_min, ts0)
        if tsN <= since or len(batch) < 100:
            break
        since = tsN + 1
        pages += 1
        time.sleep(ex.rateLimit / 1000.0)
    return seen_min, interval


def earliest_ohlcv(ex, sym):
    batch = ex.fetch_ohlcv(sym, timeframe="1d", since=START, limit=1500)
    if not batch:
        return None, 0
    return batch[0][0], len(batch)


def main():
    ex = ccxt.hyperliquid({"enableRateLimit": True})
    ex.load_markets()
    perps = [m for m in ex.markets if ex.markets[m].get("swap")]
    print(f"hyperliquid: {len(perps)} swap markets\n")
    print(f"{'coin':5} {'symbol':16} {'fund_start':22} {'int_h':6} {'ohlcv_start':22} {'bars':5} verdict")
    for c in COINS:
        sym = f"{c}/USDC:USDC"
        if sym not in ex.markets:
            print(f"{c:5} {'(no market)':16}")
            continue
        try:
            fstart, interval = earliest_funding(ex, sym)
            ostart, nbars = earliest_ohlcv(ex, sym)
            fs = ccxt.Exchange.iso8601(fstart) if fstart else "NONE"
            os_ = ccxt.Exchange.iso8601(ostart) if ostart else "NONE"
            ok = fstart and fstart <= NEED_BEFORE and ostart and ostart <= NEED_BEFORE
            verdict = "KEEP" if ok else "DROP(short)"
            print(f"{c:5} {sym:16} {fs:22} {str(interval):6} {os_:22} {nbars:5} {verdict}")
        except Exception as e:
            print(f"{c:5} {sym:16} ERR {type(e).__name__}: {str(e)[:60]}")
        time.sleep(0.3)


if __name__ == "__main__":
    main()
