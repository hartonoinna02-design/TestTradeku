import argparse, os, subprocess, time, yaml, logging
import pandas as pd
from indicators import add_indicators
from strategy import evaluate
from risk import RiskManager
from broker import PaperBroker, LiveBroker
from news import news_score, in_blackout
from state import save_state, load_state
from report import write_status
import data

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("scalper")
COLS = ["symbol", "side", "entry", "exit", "reason", "pnl", "opened", "closed", "equity"]

def log_trade(rec):
    new = not os.path.exists("trades.csv")
    pd.DataFrame([rec])[COLS].to_csv("trades.csv", mode="a", header=new, index=False)

def sync(msg):
    """Di GitHub Actions: commit hasil + tarik perubahan (mis. file KILL dari HP) + push."""
    if not os.environ.get("GITHUB_ACTIONS"): return
    git = lambda *c: subprocess.run(("git",) + c, capture_output=True, text=True)
    git("config", "user.name", "scalper-bot"); git("config", "user.email", "bot@users.noreply.github.com")
    git("add", "state.json", "trades.csv", "STATUS.md")
    if git("diff", "--cached", "--quiet").returncode != 0: git("commit", "-m", msg)
    git("pull", "--rebase", "--autostash"); git("push")

def main(path="config.yaml", minutes=0, commit_every=10):
    cfg = yaml.safe_load(open(path))
    broker = (PaperBroker if cfg["mode"] == "paper" else LiveBroker)(
        cfg["start_equity"], cfg["risk"]["fee_rate"], cfg["risk"]["max_bars_in_trade"])
    rm, last_bar = RiskManager(cfg), {}
    if load_state("state.json", broker, rm, last_bar): log.info("State dimuat, equity %.2f", broker.equity)
    end = time.time() + minutes * 60 if minutes else None
    last_sync = time.time()
    log.info("Mulai (%s). File KILL = stop buka posisi baru.", cfg["mode"])
    while True:
        for m in cfg["markets"]:
            sym = m["symbol"]
            try:
                df = add_indicators(data.fetch(m, cfg["timeframe"]))
            except Exception as e:
                log.warning("%s fetch gagal: %s", sym, e); continue
            t, row = df.index[-1], df.iloc[-1]
            if last_bar.get(sym) == t: continue          # tunggu candle baru
            last_bar[sym] = t
            rec = broker.on_bar(sym, row, t)
            if rec:
                rm.on_close(rec["pnl"], t); log_trade(rec)
                log.info("CLOSE %s %s %s pnl=%.2f equity=%.2f", sym, rec["side"], rec["reason"], rec["pnl"], broker.equity)
            if sym in broker.positions: continue
            ok, why = rm.can_trade(broker.equity, t)
            if not ok: log.info("%s skip: %s", sym, why); continue
            if in_blackout(t, cfg): log.info("%s skip: blackout berita", sym); continue
            sig = evaluate(row, cfg, news_score(cfg, sym))
            if not sig: continue
            size = rm.size(broker.equity, sig.entry, sig.sl)
            if size > 0:
                broker.open(sym, sig, size, t); rm.on_open()
                log.info("OPEN %s %s @%.5f SL %.5f TP %.5f size %.4f skor %.1f | %s",
                         sym, sig.side, sig.entry, sig.sl, sig.tp, size, sig.score, "; ".join(sig.reasons))
        save_state("state.json", broker, rm, last_bar); write_status("STATUS.md", cfg, broker, rm)
        if time.time() - last_sync >= commit_every * 60:
            sync("update status"); last_sync = time.time()
        if end and time.time() >= end: break
        time.sleep(cfg["poll_seconds"])
    sync("final update")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--minutes", type=int, default=0, help="0 = jalan terus (lokal)")
    ap.add_argument("--commit-every", type=int, default=10)
    a = ap.parse_args()
    main(a.config, a.minutes, a.commit_every)
