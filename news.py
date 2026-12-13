import os, re, time
import xml.etree.ElementTree as ET
import pandas as pd
import requests

POS = {"safe haven", "surge", "rally", "rises", "gains", "bullish", "beats", "upgrade", "approval", "inflows", "record high", "dovish", "rate cut"}
NEG = {"plunge", "falls", "drops", "bearish", "misses", "downgrade", "hack", "outflows", "ban", "lawsuit", "hawkish", "rate hike", "crash", "selloff"}
_cache = {"t": 0, "items": []}

def fetch_headlines(feeds, max_age=300, per_feed=15):
    if time.time() - _cache["t"] < max_age: return _cache["items"]
    items = []
    for url in feeds:
        try:
            root = ET.fromstring(requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"}).content)
            items += [(it.findtext("title") or "").strip() for it in root.iter("item")][:per_feed]
        except Exception:
            continue
    _cache.update(t=time.time(), items=items)
    return items

def keyword_sentiment(headlines, keywords):
    rel = [h for h in headlines if any(k.lower() in h.lower() for k in keywords)] or []
    if not rel: return 0.0
    s = 0
    for h in rel:
        low = h.lower()
        s += sum(w in low for w in POS) - sum(w in low for w in NEG)
    return max(-1.0, min(1.0, s / len(rel)))

def claude_sentiment(headlines, symbol, model):
    """Skor -1..1 untuk dampak jangka sangat pendek ke `symbol`. Fallback ke 0 jika gagal."""
    try:
        import anthropic
        txt = "\n".join(f"- {h}" for h in headlines[:25])
        msg = anthropic.Anthropic().messages.create(
            model=model, max_tokens=20,
            messages=[{"role": "user", "content":
                f"Judul berita terbaru:\n{txt}\n\nNilai dampak ke harga {symbol} dalam beberapa jam ke depan. "
                "Balas HANYA satu angka antara -1 (sangat bearish) dan 1 (sangat bullish), 0 jika tidak relevan."}])
        return max(-1.0, min(1.0, float(re.findall(r"-?\d+\.?\d*", msg.content[0].text)[0])))
    except Exception:
        return 0.0

def news_score(cfg, symbol):
    n = cfg["news"]
    heads = fetch_headlines(n["feeds"])
    kws = re.split(r"[/_]", symbol)
    if n.get("use_claude") and os.environ.get("ANTHROPIC_API_KEY"):
        return claude_sentiment(heads, symbol, n["claude_model"])
    return keyword_sentiment(heads, kws + {"BTC": ["bitcoin"], "ETH": ["ethereum"], "EUR": ["euro", "ecb"], "USD": ["fed", "dollar"], "XAU": ["gold", "xau"]}.get(kws[0], []))

def in_blackout(now, cfg):
    n = cfg["news"]; pre = pd.Timedelta(minutes=n.get("blackout_minutes_before", 15))
    for a, b in n.get("blackout_windows", []):
        if pd.Timestamp(a, tz="UTC") - pre <= now <= pd.Timestamp(b, tz="UTC"): return True
    return False
