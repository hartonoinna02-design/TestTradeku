"""Unduh data historis untuk backtest.
Contoh:
  python download.py --provider ccxt --exchange binance --symbol BTC/USDT --days 30 --out btc_1m.csv
  python download.py --provider yfinance --ticker GC=F --interval 5m --out gold_5m.csv
(Yahoo hanya menyimpan 1m ~7 hari, 5m ~60 hari. Untuk data emas lebih panjang, ekspor dari MT5/broker Anda.)
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--provider", choices=["ccxt", "yfinance"], required=True)
ap.add_argument("--exchange", default="binance"); ap.add_argument("--symbol", default="BTC/USDT")
ap.add_argument("--ticker", default="GC=F"); ap.add_argument("--interval", default="1m")
ap.add_argument("--days", type=int, default=30); ap.add_argument("--out", required=True)
a = ap.parse_args()

if a.provider == "ccxt":
    import ccxt
    ex = getattr(ccxt, a.exchange)({"enableRateLimit": True})
    since, rows = ex.milliseconds() - a.days * 86_400_000, []
    while since < ex.milliseconds() - 120_000:
        batch = ex.fetch_ohlcv(a.symbol, a.interval, since=since, limit=1000)
        if not batch: break
        rows += batch; since = batch[-1][0] + 60_000
        print(f"\r{len(rows)} candle", end="")
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    df = df.drop_duplicates("time").set_index("time")
else:
    import data
    import yfinance as yf
    period = {"1m": "7d", "5m": "60d", "15m": "60d"}[a.interval]
    df = yf.download(a.ticker, period=period, interval=a.interval, progress=False, auto_adjust=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
    df.index = pd.to_datetime(df.index, utc=True) if df.index.tz is None else df.index.tz_convert("UTC")
    df.index.name = "time"
df.to_csv(a.out); print(f"\nTersimpan {len(df)} baris -> {a.out}")
