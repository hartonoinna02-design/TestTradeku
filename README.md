# Scalper Toolkit (paper trading) - BTC/USD & XAU/USD

## Install di Mac
    cd ~/Downloads && unzip scalper.zip && cd scalper
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    python backtest.py --synthetic            # tes pipeline (data acak, TIDAK punya edge)

## Data historis & backtest
    python download.py --provider ccxt --exchange binance --symbol BTC/USDT --days 30 --out btc_1m.csv
    python download.py --provider yfinance --ticker GC=F --interval 5m --out gold_5m.csv
    python backtest.py --csv btc_1m.csv

## Jalankan paper trading
    caffeinate -i python main.py              # caffeinate = Mac tidak tidur
Stop: Ctrl+C. Hentikan buka posisi baru: `touch KILL` (hapus dengan `rm KILL`).
Log trade tersimpan di trades.csv.

Opsional: OANDA_TOKEN (forex/emas OANDA), ANTHROPIC_API_KEY + news.use_claude: true.
LiveBroker sengaja belum diimplementasikan.
