from dataclasses import dataclass

@dataclass
class Position:
    symbol: str; side: str; entry: float; sl: float; tp: float; size: float; opened: object; bars: int = 0

class PaperBroker:
    """Simulasi eksekusi. Jika SL & TP tersentuh di bar yang sama, diasumsikan SL duluan (konservatif)."""
    def __init__(self, equity, fee_rate=0.0004, max_bars=30):
        self.equity, self.fee, self.max_bars = equity, fee_rate, max_bars
        self.positions, self.closed = {}, []

    def open(self, symbol, sig, size, time):
        self.positions[symbol] = Position(symbol, sig.side, sig.entry, sig.sl, sig.tp, size, time)

    def on_bar(self, symbol, bar, time):
        p = self.positions.get(symbol)
        if not p: return None
        p.bars += 1
        d = 1 if p.side == "long" else -1
        px = why = None
        if d == 1:
            if bar.low <= p.sl: px, why = p.sl, "SL"
            elif bar.high >= p.tp: px, why = p.tp, "TP"
        else:
            if bar.high >= p.sl: px, why = p.sl, "SL"
            elif bar.low <= p.tp: px, why = p.tp, "TP"
        if px is None and p.bars >= self.max_bars: px, why = bar.close, "TIME"
        if px is None: return None
        pnl = (px - p.entry) * d * p.size - (p.entry + px) * p.size * self.fee
        self.equity += pnl
        rec = dict(symbol=symbol, side=p.side, entry=p.entry, exit=px, reason=why,
                   pnl=pnl, opened=p.opened, closed=time, equity=self.equity)
        self.closed.append(rec); del self.positions[symbol]
        return rec

class LiveBroker:
    """SENGAJA belum diisi. Eksekusi live harus ditulis & diuji hati-hati per broker/exchange
    (order market + stop-loss/take-profit reduce-only, penanganan reject, partial fill, reconnect).
    Jalankan paper trading minimal beberapa minggu dengan hasil positif sebelum menyentuh ini."""
    def __init__(self, *a, **k):
        raise NotImplementedError("Live execution belum diimplementasikan. Gunakan mode: paper.")
