import numpy as np
import pandas as pd

def ema(s, n): return s.ewm(span=n, adjust=False).mean()

def rsi(s, n=14):
    d = s.diff()
    up, dn = d.clip(lower=0), -d.clip(upper=0)
    rs = up.ewm(alpha=1/n, adjust=False).mean() / dn.ewm(alpha=1/n, adjust=False).mean().replace(0, np.nan)
    return 100 - 100 / (1 + rs)

def atr(df, n=14):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def add_indicators(df):
    """Semua indikator kausal (hanya memakai data s/d bar ini) -> aman untuk backtest."""
    df = df.copy()
    df["ema_fast"], df["ema_slow"] = ema(df.close, 20), ema(df.close, 50)
    df["rsi"], df["atr"] = rsi(df.close), atr(df)
    body = (df.close - df.open).abs()
    rng = (df.high - df.low).replace(0, np.nan)
    upper = df.high - df[["open", "close"]].max(axis=1)
    lower = df[["open", "close"]].min(axis=1) - df.low
    po, pc = df.open.shift(), df.close.shift()
    df["bull_engulf"] = (pc < po) & (df.close > df.open) & (df.close >= po) & (df.open <= pc)
    df["bear_engulf"] = (pc > po) & (df.close < df.open) & (df.close <= po) & (df.open >= pc)
    df["bull_pin"] = (lower >= 2 * body) & (lower >= 0.6 * rng)
    df["bear_pin"] = (upper >= 2 * body) & (upper >= 0.6 * rng)
    return df
