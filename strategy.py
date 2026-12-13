from dataclasses import dataclass, field

@dataclass
class Signal:
    side: str
    entry: float
    sl: float
    tp: float
    score: float
    reasons: list = field(default_factory=list)

def evaluate(row, cfg, news_score=0.0):
    """row = baris terakhir (Series) yang sudah punya indikator. Return Signal atau None."""
    if row[["ema_slow", "rsi", "atr"]].isna().any() or row.atr <= 0:
        return None
    s = cfg["strategy"]
    best = None
    for side in ("long", "short"):
        L = side == "long"
        score, why = 0.0, []
        if L and row.ema_fast > row.ema_slow and row.close > row.ema_slow:
            score += 2; why.append("tren naik (EMA20>EMA50)")
        if (not L) and row.ema_fast < row.ema_slow and row.close < row.ema_slow:
            score += 2; why.append("tren turun (EMA20<EMA50)")
        lo, hi = s["rsi_pullback_long"] if L else s["rsi_pullback_short"]
        if lo <= row.rsi <= hi:
            score += 1; why.append(f"RSI pullback {row.rsi:.0f}")
        if (L and (row.bull_engulf or row.bull_pin)) or ((not L) and (row.bear_engulf or row.bear_pin)):
            score += 2; why.append("pola candle konfirmasi")
        n = news_score if L else -news_score
        if n >= 0.3: score += 1; why.append(f"berita searah ({news_score:+.2f})")
        elif n <= -0.3: score -= 1; why.append(f"berita berlawanan ({news_score:+.2f})")
        if score >= s["min_score"] and (best is None or score > best.score):
            d = 1 if L else -1
            best = Signal(side, row.close, row.close - d * row.atr * s["sl_atr"],
                          row.close + d * row.atr * s["tp_atr"], score, why)
    return best
