"""Fetch Hyperliquid perp daily OHLCV + daily-aggregated funding for the basket.

Venue chosen at Step 0 (see probe_*.py): Hyperliquid is the only source reachable
from a US IP with funding history back past 2024-01. OKX caps funding at ~3 months;
Binance/Bybit are geo-blocked (451/403); gate/kucoin/bitget/mexc/coinex all < 180d.

Storage is tz-AWARE UTC (Codex round-2: naive midnight dates are hostile to funding
event alignment). Funding is summed to UTC calendar day:
  daily_funding[d] = sum of all hourly funding records with UTC date == d
The bench enters at t+1 using funding dates <= t, so no look-ahead.

Run: uv run --with ccxt --with pandas --with pyarrow fetch_perp.py
"""
from __future__ import annotations

import time
from pathlib import Path

import ccxt
import pandas as pd

COINS = ["BTC", "ETH", "SOL", "BNB", "XRP", "AVAX", "LINK", "DOT",
         "ADA", "TRX", "LTC", "ATOM", "NEAR", "APT", "DOGE"]
# Warmup floor: need funding/price before 2024-01 for smoothing. Start mid-2023.
SINCE = ccxt.Exchange.parse8601("2023-09-01T00:00:00Z")
NEED_BEFORE = pd.Timestamp("2024-01-01", tz="UTC")
DATA_DIR = Path(__file__).parent / "data_perp"


def _call_with_backoff(fn, *args, **kwargs):
    """Hyperliquid /info rate-limits hard (429). Exponential backoff."""
    delay = 1.2
    for attempt in range(8):
        try:
            return fn(*args, **kwargs)
        except ccxt.RateLimitExceeded:
            time.sleep(delay)
            delay = min(delay * 1.8, 30.0)
        except ccxt.DDoSProtection:
            time.sleep(delay)
            delay = min(delay * 1.8, 30.0)
    # final attempt, let it raise
    return fn(*args, **kwargs)


def fetch_ohlcv_daily(ex, sym) -> pd.DataFrame:
    rows = _call_with_backoff(ex.fetch_ohlcv, sym, timeframe="1d", since=SINCE, limit=5000)
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    df["date"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.normalize()
    df = df.drop_duplicates(subset=["date"]).set_index("date").sort_index()
    return df[["open", "high", "low", "close", "volume"]]


def fetch_funding_daily(ex, sym) -> pd.DataFrame:
    """Page hourly funding, aggregate to UTC-day sum + count."""
    raw: list[dict] = []
    since = SINCE
    for _ in range(400):
        batch = _call_with_backoff(ex.fetch_funding_rate_history, sym, since=since, limit=500)
        if not batch:
            break
        raw.extend(batch)
        last = batch[-1]["timestamp"]
        if last <= since or len(batch) < 100:
            break
        since = last + 1
        time.sleep(1.2)
    if not raw:
        return pd.DataFrame(columns=["funding", "n_prints"])
    fr = pd.DataFrame([{"ts": r["timestamp"], "rate": float(r["fundingRate"])} for r in raw])
    fr = fr.drop_duplicates(subset=["ts"])
    fr["date"] = pd.to_datetime(fr["ts"], unit="ms", utc=True).dt.normalize()
    daily = fr.groupby("date")["rate"].agg(funding="sum", n_prints="count")
    return daily.sort_index()


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ex = ccxt.hyperliquid({"enableRateLimit": True})
    _call_with_backoff(ex.load_markets)

    kept, dropped = [], []
    for c in COINS:
        sym = f"{c}/USDC:USDC"
        ohlcv_path = DATA_DIR / f"{c}_ohlcv.parquet"
        fund_path = DATA_DIR / f"{c}_funding.parquet"
        if ohlcv_path.exists() and fund_path.exists():
            o = pd.read_parquet(ohlcv_path)
            f = pd.read_parquet(fund_path)
            print(f"[skip] {c:5} cached  ohlcv {len(o)} bars, funding {len(f)} days")
            kept.append(c)
            continue
        if sym not in ex.markets:
            print(f"[DROP] {c:5} no market")
            dropped.append((c, "no_market"))
            continue
        try:
            o = fetch_ohlcv_daily(ex, sym)
            time.sleep(1.0)
            f = fetch_funding_daily(ex, sym)
        except Exception as e:
            print(f"[DROP] {c:5} fetch error: {type(e).__name__}: {str(e)[:80]}")
            dropped.append((c, f"err:{type(e).__name__}"))
            continue
        # coverage gate
        o_start = o.index.min() if len(o) else None
        f_start = f.index.min() if len(f) else None
        if o_start is None or f_start is None or o_start > NEED_BEFORE or f_start > NEED_BEFORE:
            print(f"[DROP] {c:5} short coverage  ohlcv_start={o_start}  funding_start={f_start}")
            dropped.append((c, "short_coverage"))
            continue
        o.to_parquet(ohlcv_path)
        f.to_parquet(fund_path)
        print(f"[ok]   {c:5} ohlcv {len(o)} bars {o_start.date()}->{o.index.max().date()} | "
              f"funding {len(f)} days {f_start.date()}->{f.index.max().date()} "
              f"(median {f['n_prints'].median():.0f} prints/day)")
        kept.append(c)
        time.sleep(1.0)

    print(f"\n[universe] KEEP {len(kept)}: {kept}")
    if dropped:
        print(f"[universe] DROP {len(dropped)}: {dropped}")


if __name__ == "__main__":
    main()
