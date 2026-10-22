"""Fetch OHLCV for a USDT spot basket from OKX, cache to parquet.

Run: python fetch.py
"""
from __future__ import annotations

import time
from pathlib import Path

import ccxt
import pandas as pd

BASKET = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
    "AVAX/USDT", "LINK/USDT", "DOT/USDT", "ADA/USDT", "TRX/USDT",
    "LTC/USDT", "ATOM/USDT", "NEAR/USDT", "APT/USDT", "DOGE/USDT",
]
TIMEFRAME = "1d"
SINCE_MS = int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)
DATA_DIR = Path(__file__).parent / "data"


def fetch_one(ex: ccxt.Exchange, symbol: str) -> pd.DataFrame:
    """Page through OHLCV from SINCE until exchange returns nothing new."""
    rows: list[list] = []
    since = SINCE_MS
    limit = 300
    while True:
        batch = ex.fetch_ohlcv(symbol, timeframe=TIMEFRAME, since=since, limit=limit)
        if not batch:
            break
        rows.extend(batch)
        last_ts = batch[-1][0]
        if last_ts <= since or len(batch) < limit:
            break
        since = last_ts + 1
        time.sleep(ex.rateLimit / 1000.0)
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    df = df.drop_duplicates(subset=["ts"]).sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.tz_convert(None).dt.normalize()
    return df.set_index("date")[["open", "high", "low", "close", "volume"]]


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ex = ccxt.okx({"enableRateLimit": True})
    ex.load_markets()

    for symbol in BASKET:
        slug = symbol.replace("/", "_")
        out = DATA_DIR / f"{slug}.parquet"
        if out.exists():
            df = pd.read_parquet(out)
            print(f"[skip] {symbol:12} {len(df):4d} bars cached")
            continue
        try:
            df = fetch_one(ex, symbol)
        except Exception as e:
            print(f"[FAIL] {symbol:12} {e}")
            continue
        df.to_parquet(out)
        print(f"[ok]   {symbol:12} {len(df):4d} bars {df.index.min().date()} -> {df.index.max().date()}")


if __name__ == "__main__":
    main()
