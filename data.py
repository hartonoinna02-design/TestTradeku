import os
import numpy as np
import pandas as pd
import requests

def fetch_ccxt(symbol, timeframe="1m", limit=300, exchange="binance"):
    import ccxt
    ex = getattr(ccxt, exchange)({"enableRateLimit": True})
    raw = ex.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(raw, columns=["time", "open", "high", "low", "close", "volume"])
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    return df.set_index("time").iloc[:-1]            # buang candle yang belum close

def fetch_oanda(instrument, timeframe="1m", count=300, practice=True):
    gran = {"1m": "M1", "5m": "M5", "15m": "M15"}[timeframe]
    host = "api-fxpractice.oanda.com" if practice else "api-fxtrade.oanda.com"
    r = requests.get(f"https://{host}/v3/instruments/{instrument}/candles",
                     headers={"Authorization": f"Bearer {os.environ['OANDA_TOKEN']}"},
                     params={"granularity": gran, "count": count, "price": "M"}, timeout=10)
    r.raise_for_status()
    rows = [(c["time"], float(c["mid"]["o"]), float(c["mid"]["h"]), float(c["mid"]["l"]),
             float(c["mid"]["c"]), c["volume"]) for c in r.json()["candles"] if c["complete"]]
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df.set_index("time")

def fetch_yf(ticker, timeframe="1m", limit=300):
    """Data gratis dari Yahoo Finance (agak tertunda, cukup untuk paper trading & uji)."""
    import yfinance as yf
    period = {"1m": "5d", "5m": "30d", "15m": "30d"}[timeframe]
    df = yf.download(ticker, period=period, interval=timeframe, progress=False, auto_adjust=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
    df.index = pd.to_datetime(df.index, utc=True) if df.index.tz is None else df.index.tz_convert("UTC")
    df.index.name = "time"
    return df.iloc[:-1].tail(limit)                  # buang candle yang belum close

def fetch(market, timeframe, limit=300):
    if market["provider"] == "yfinance":
        return fetch_yf(market["ticker"], timeframe, limit)
    if market["provider"] == "ccxt":
        return fetch_ccxt(market["symbol"], timeframe, limit, market.get("exchange", "binance"))
    if market["provider"] == "oanda":
        return fetch_oanda(market["symbol"], timeframe, limit)
    raise ValueError(market)

def synthetic(n=20000, seed=1, start=100.0, vol=0.0008):
    """Data random-walk (1m) untuk menguji pipeline. Tidak punya edge -> jangan dipakai menilai strategi."""
    rng = np.random.default_rng(seed)
    close = start * np.exp(np.cumsum(rng.normal(0, vol, n)))
    open_ = np.r_[start, close[:-1]]
    wick = np.abs(rng.normal(0, vol * 0.6, n)) * close
    high = np.maximum(open_, close) + wick * rng.random(n)
    low = np.minimum(open_, close) - wick * rng.random(n)
    idx = pd.date_range("2026-01-01", periods=n, freq="1min", tz="UTC")
    return pd.DataFrame(dict(open=open_, high=high, low=low, close=close, volume=1.0), index=idx)
