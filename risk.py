import os

class RiskManager:
    def __init__(self, cfg):
        r = cfg["risk"]
        self.risk_pct = r["risk_per_trade_pct"] / 100
        self.max_dd = r["max_daily_loss_pct"] / 100
        self.max_trades = r["max_trades_per_day"]
        self.max_consec = r["max_consecutive_losses"]
        self.cooldown = r["cooldown_minutes"] * 60
        self.max_lev = r["max_leverage"]
        self.day = None; self.day_start = None
        self.trades_today = 0; self.consec = 0; self.last_loss = None

    def _roll(self, equity, now):
        if now.date() != self.day:
            self.day, self.day_start = now.date(), equity
            self.trades_today = 0; self.consec = 0

    def can_trade(self, equity, now):
        if os.path.exists("KILL"): return False, "kill switch (file KILL)"
        self._roll(equity, now)
        if equity <= self.day_start * (1 - self.max_dd): return False, "batas rugi harian"
        if self.trades_today >= self.max_trades: return False, "batas trade harian"
        if self.consec >= self.max_consec: return False, "loss beruntun"
        if self.last_loss is not None and (now - self.last_loss).total_seconds() < self.cooldown:
            return False, "cooldown"
        return True, "ok"

    def size(self, equity, entry, sl):
        dist = abs(entry - sl)
        if dist <= 0: return 0.0
        units = equity * self.risk_pct / dist
        return min(units, equity * self.max_lev / entry)   # batasi leverage

    def on_open(self): self.trades_today += 1
    def on_close(self, pnl, now):
        if pnl < 0: self.consec += 1; self.last_loss = now
        else: self.consec = 0
