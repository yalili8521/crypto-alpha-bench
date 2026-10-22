"""Step 0 probe: how far back does perp funding history reach, OKX vs Binance?

Decides the venue for the funding bench (same-venue mandatory). Prints, per coin,
the earliest funding timestamp each exchange returns when paged back from now.

Run: uv run --with ccxt probe_funding.py
"""
from __future__ import annotations

import time

import ccxt

COINS = ["BTC", "ETH", "SOL", "BNB", "XRP", "AVAX", "LINK", "DOT",
         "ADA", "TRX", "LTC", "ATOM", "NEAR", "APT", "DOGE"]

# Need funding back to 2024-01 (warmup floor) for the IS/OOS split.
NEED_BEFORE_MS = int(ccxt.Exchange.parse8601("2024-01-01T00:00:00Z"))


def earliest_funding(ex: ccxt.Exchange, symbol: str, max_pages: int = 60) -> int | None:
    """Page funding history backward from now; return earliest ts reached (ms)."""
    earliest = None
    # ccxt paginates forward from `since`; to find the floor we walk from an early
    # guess forward and just record the min ts the exchange actually serves.
    since = int(ccxt.Exchange.parse8601("2023-06-01T00:00:00Z"))
    pages = 0
    while pages < max_pages:
        try:
            batch = ex.fetch_funding_rate_history(symbol, since=since, limit=100)
        except Exception as e:
            return f"ERR:{type(e).__name__}"  # type: ignore[return-value]
        if not batch:
            break
        ts0 = batch[0]["timestamp"]
        tsN = batch[-1]["timestamp"]
        if earliest is None or ts0 < earliest:
            earliest = ts0
        if tsN <= since or len(batch) < 100:
            break
        since = tsN + 1
        pages += 1
        time.sleep(ex.rateLimit / 1000.0)
    return earliest


def probe(name: str, ex: ccxt.Exchange, sym_fmt) -> None:
    print(f"\n=== {name} ===")
    ex.load_markets()
    for c in COINS:
        sym = sym_fmt(c)
        if sym not in ex.markets:
            print(f"  {c:5} {sym:18} NO MARKET")
            continue
        e = earliest_funding(ex, sym)
        if isinstance(e, int):
            iso = ccxt.Exchange.iso8601(e)
            ok = "OK " if e <= NEED_BEFORE_MS else "SHORT"
            print(f"  {c:5} {sym:18} earliest={iso}  {ok}")
        else:
            print(f"  {c:5} {sym:18} {e}")


def main() -> None:
    probe("OKX swap", ccxt.okx({"enableRateLimit": True}), lambda c: f"{c}/USDT:USDT")
    probe("Binance USDM", ccxt.binanceusdm({"enableRateLimit": True}), lambda c: f"{c}/USDT:USDT")


if __name__ == "__main__":
    main()
