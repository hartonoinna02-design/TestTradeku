"""Membuat STATUS.md (dirender rapi oleh GitHub di web & aplikasi HP)."""
import os
import pandas as pd

def write_status(path, cfg, broker, rm, trades_csv="trades.csv"):
    now = pd.Timestamp.now(tz="UTC")
    start = cfg["start_equity"]
    L = ["# Scalper - STATUS (PAPER TRADING)", "",
         f"Update terakhir: **{now:%Y-%m-%d %H:%M} UTC** ({(now + pd.Timedelta(hours=7)):%H:%M} WIB)", "",
         f"- Equity: **{broker.equity:,.2f}** ({broker.equity / start - 1:+.2%} dari {start:,.0f})",
         f"- Status risiko: {'KILL SWITCH AKTIF (tidak buka posisi baru)' if os.path.exists('KILL') else 'normal'} | "
         f"trade hari ini: {rm.trades_today} | loss beruntun: {rm.consec}", "", "## Posisi terbuka"]
    if broker.positions:
        L += ["| Pair | Sisi | Entry | SL | TP | Size |", "|---|---|---|---|---|---|"]
        L += [f"| {p.symbol} | {p.side} | {p.entry:.5g} | {p.sl:.5g} | {p.tp:.5g} | {p.size:.4g} |" for p in broker.positions.values()]
    else:
        L.append("_Tidak ada._")
    if os.path.exists(trades_csv):
        tr = pd.read_csv(trades_csv)
        if len(tr):
            w, l = tr[tr.pnl > 0].pnl.sum(), -tr[tr.pnl <= 0].pnl.sum()
            L += ["", "## Statistik", f"- Trade: {len(tr)} | Win rate: {(tr.pnl > 0).mean():.1%} | "
                  f"Profit factor: {(w / l) if l else float('inf'):.2f} | Rata-rata PnL: {tr.pnl.mean():.3f}", "",
                  "## 15 trade terakhir", "| Waktu (UTC) | Pair | Sisi | Exit | Alasan | PnL |", "|---|---|---|---|---|---|"]
            L += [f"| {r.closed} | {r.symbol} | {r.side} | {r.exit:.5g} | {r.reason} | {r.pnl:+.2f} |" for r in tr.tail(15).iloc[::-1].itertuples()]
            eq = tr.equity.tail(60).round(2).tolist()
            if len(eq) > 2:
                L += ["", "## Kurva equity (60 trade terakhir)", "```mermaid", "xychart-beta", '    title "Equity"',
                      f"    x-axis [{', '.join(str(i + 1) for i in range(len(eq)))}]",
                      f'    y-axis "Equity" {min(eq) * 0.995:.0f} {max(eq) * 1.005:.0f}',
                      f"    line [{', '.join(map(str, eq))}]", "```"]
    L += ["", "> Paper trading, bukan saran keuangan. Untuk stop posisi baru dari HP: buat file bernama `KILL` di repo ini."]
    open(path, "w").write("\n".join(L) + "\n")
