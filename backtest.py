import argparse, yaml
import numpy as np, pandas as pd
from indicators import add_indicators
from strategy import evaluate
from risk import RiskManager
from broker import PaperBroker
import data

def run(df, cfg, symbol="BT"):
    df = add_indicators(df)
    broker = PaperBroker(cfg["start_equity"], cfg["risk"]["fee_rate"], cfg["risk"]["max_bars_in_trade"])
    rm = RiskManager(cfg)
    for t, row in df.iloc[60:].iterrows():
        rec = broker.on_bar(symbol, row, t)
        if rec: rm.on_close(rec["pnl"], t)
        if symbol in broker.positions: continue
        ok, _ = rm.can_trade(broker.equity, t)
        if not ok: continue
        sig = evaluate(row, cfg)
        if not sig: continue
        size = rm.size(broker.equity, sig.entry, sig.sl)
        if size > 0:
            broker.open(symbol, sig, size, t); rm.on_open()
    return broker

def report(b, start):
    tr = pd.DataFrame(b.closed)
    if tr.empty: print("Tidak ada trade."); return
    w, l = tr[tr.pnl > 0].pnl, tr[tr.pnl <= 0].pnl
    eq = tr.equity.values; dd = (eq / np.maximum.accumulate(eq) - 1).min()
    print(f"Trades        : {len(tr)}")
    print(f"Win rate      : {len(w)/len(tr):.1%}")
    print(f"Profit factor : {w.sum()/abs(l.sum()) if len(l) and l.sum() else float('inf'):.2f}")
    print(f"Expectancy    : {tr.pnl.mean():.3f} per trade")
    print(f"Return        : {b.equity/start-1:+.1%}  (equity {b.equity:.2f})")
    print(f"Max drawdown  : {dd:.1%}")
    print("Exit reasons  :", tr.reason.value_counts().to_dict())

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv"); ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--config", default="config.yaml")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    df = data.synthetic() if a.synthetic else pd.read_csv(a.csv, parse_dates=["time"], index_col="time")
    report(run(df, cfg), cfg["start_equity"])
