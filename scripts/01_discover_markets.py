import json
import os
import requests
import pandas as pd

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})

def safe_get(url, params=None, timeout=15):
    try:
        r = SESSION.get(url, params=params, timeout=timeout)
        return r.status_code, (r.json() if r.status_code == 200 else r.text[:200])
    except Exception as e:
        return -1, str(e)

print("=== 1. POLYMARKET GAMMA API (ACTIVE EVENTS) ===")
all_events = []
for offset in [0, 100, 200, 300, 400]:
    code, data = safe_get("https://gamma-api.polymarket.com/events", {
        "active": "true",
        "closed": "false",
        "limit": 100,
        "offset": offset,
        "order": "volume24hr",
        "ascending": "false",
    })
    if code != 200 or not isinstance(data, list) or not data:
        print(f"Offset {offset} -> {code}")
        break
    all_events.extend(data)

print(f"Fetched {len(all_events)} active events")

crypto_hits = []
fed_hits = []
for ev in all_events:
    title = ev.get("title", "")
    tl = title.lower()
    vol24 = float(ev.get("volume24hr") or 0)
    liq = float(ev.get("liquidity") or 0)
    mkts = ev.get("markets", [])
    if any(k in tl for k in ["bitcoin", "btc", "ethereum", "eth ", "solana", "sol "]) and any(k in tl for k in ["price", "above", "hit", "reach", "below", "dip", "end of", "december", "january", "2026", "2027"]):
        crypto_hits.append((vol24, liq, title, len(mkts), ev.get("slug")))
    if any(k in tl for k in ["fed ", "fomc", "interest rate", "rate cut", "bps", "federal reserve"]):
        fed_hits.append((vol24, liq, title, len(mkts), ev.get("slug")))

print("\nTop Crypto Price Events (vol24hr, liq, title, n_mkts):")
for row in sorted(crypto_hits, reverse=True)[:15]:
    print(f"  ${row[0]:10,.0f} | liq=${row[1]:9,.0f} | mkts={row[3]:2d} | {row[2]}")

print("\nTop Fed / Rates Events (vol24hr, liq, title, n_mkts):")
for row in sorted(fed_hits, reverse=True)[:15]:
    print(f"  ${row[0]:10,.0f} | liq=${row[1]:9,.0f} | mkts={row[3]:2d} | {row[2]}")

# Test CLOB orderbook + prices-history on first market of top crypto or fed event
test_ev = None
for ev in all_events:
    if any(ev.get("slug") == h[4] for h in (crypto_hits + fed_hits)):
        for m in ev.get("markets", []):
            toks = m.get("clobTokenIds")
            if isinstance(toks, str):
                toks = json.loads(toks)
            if toks and m.get("active") and not m.get("closed"):
                test_ev = (ev.get("title"), m.get("question"), toks[0])
                break
    if test_ev:
        break

if test_ev:
    print(f"\n=== 2. TEST POLYMARKET CLOB ON: {test_ev[1]} ===")
    c_bk, bk = safe_get("https://clob.polymarket.com/book", {"token_id": test_ev[2]})
    print(f"CLOB /book -> {c_bk}: bids={len(bk.get('bids', [])) if isinstance(bk, dict) else bk}, asks={len(bk.get('asks', [])) if isinstance(bk, dict) else ''}")
    c_ph, ph = safe_get("https://clob.polymarket.com/prices-history", {"market": test_ev[2], "interval": "max", "fidelity": 60})
    print(f"CLOB /prices-history -> {c_ph}: points={len(ph.get('history', [])) if isinstance(ph, dict) else ph}")

print("\n=== 3. DERIBIT OPTIONS SNAPSHOT ===")
for ccy in ["BTC", "ETH", "SOL"]:
    c_idx, idx = safe_get("https://www.deribit.com/api/v2/public/get_index_price", {"index_name": f"{ccy.lower()}_usd"})
    c_opt, opt = safe_get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", {"currency": ccy, "kind": "option"})
    n_opt = len(opt.get("result", [])) if isinstance(opt, dict) else 0
    px = idx.get("result", {}).get("index_price") if isinstance(idx, dict) else None
    print(f"Deribit {ccy}: index={px}, active_option_contracts={n_opt}")

print("\n=== 4. YAHOO FINANCE RATES FUTURES (ZQ=F, SR3=F) ===")
for sym in ["ZQ=F", "SR3=F"]:
    c_y, y = safe_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", {"range": "1mo", "interval": "1d"})
    if c_y == 200:
        res = y["chart"]["result"][0]
        ts = res.get("timestamp", [])
        closes = res["indicators"]["quote"][0].get("close", [])
        print(f"Yahoo {sym}: {len(ts)} daily rows, latest={closes[-1] if closes else None}")
    else:
        print(f"Yahoo {sym}: HTTP {c_y}")
