"""Simpan/muat state supaya bot bisa lanjut setelah job GitHub Actions berganti (tiap ~6 jam)."""
import json, os, datetime
from dataclasses import asdict
import pandas as pd
from broker import Position

def save_state(path, broker, rm, last_bar):
    d = {"equity": broker.equity,
         "positions": {k: {**asdict(v), "opened": str(v.opened)} for k, v in broker.positions.items()},
         "risk": {"day": str(rm.day) if rm.day else None, "day_start": rm.day_start,
                  "trades_today": rm.trades_today, "consec": rm.consec,
                  "last_loss": str(rm.last_loss) if rm.last_loss is not None else None},
         "last_bar": {k: str(v) for k, v in last_bar.items()},
         "updated": str(pd.Timestamp.now(tz="UTC"))}
    json.dump(d, open(path, "w"), indent=1)

def load_state(path, broker, rm, last_bar):
    if not os.path.exists(path): return False
    d = json.load(open(path))
    broker.equity = d["equity"]
    broker.positions = {k: Position(**{**v, "opened": pd.Timestamp(v["opened"])}) for k, v in d["positions"].items()}
    r = d["risk"]
    rm.day = datetime.date.fromisoformat(r["day"]) if r["day"] else None
    rm.day_start, rm.trades_today, rm.consec = r["day_start"], r["trades_today"], r["consec"]
    rm.last_loss = pd.Timestamp(r["last_loss"]) if r["last_loss"] else None
    last_bar.update({k: pd.Timestamp(v) for k, v in d["last_bar"].items()})
    return True
