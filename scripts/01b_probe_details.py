import json
import requests

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})

def get(url, params=None):
    r = S.get(url, params=params, timeout=15)
    return r.status_code, (r.json() if r.status_code == 200 else r.text[:200])

# 1. Inspect specific Polymarket events
slugs_to_check = [
    "bitcoin-above-on-december-19",
    "bitcoin-above-on-december-20",
    "fed-decision-in-january",
    "fed-decision-in-march",
]

# Search active events for exact slugs containing those phrases
_, evs = get("https://gamma-api.polymarket.com/events", {"active": "true", "closed": "false", "limit": 200, "order": "volume24hr", "ascending": "false"})
targets = []
for ev in evs:
    t = ev.get("title", "")
    if any(p in t for p in ["Bitcoin above ___ on December 19", "Bitcoin above ___ on December 20", "Ethereum above ___ on December 18", "Fed Decision in January", "Fed Decision in March", "What price will Bitcoin hit in December"]):
        targets.append(ev)

sample_token = None
for ev in targets:
    print(f"\nEVENT: {ev['title']} | endDate={ev.get('endDate')} | slug={ev.get('slug')}")
    for m in ev.get("markets", [])[:5]:
        toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds", [])
        outs = json.loads(m["outcomes"]) if isinstance(m.get("outcomes"), str) else m.get("outcomes", [])
        pxs = json.loads(m["outcomePrices"]) if isinstance(m.get("outcomePrices"), str) else m.get("outcomePrices", [])
        print(f"  Q: {m.get('question')} | end={m.get('endDate')} | prices={pxs} | liq={m.get('liquidityNum')}")
        if not sample_token and toks:
            sample_token = toks[0]

# 2. Test new data-api v2 prices-history
if sample_token:
    c, d = get("https://data-api.polymarket.com/v2/prices-history", {"market": sample_token, "interval": "max", "fidelity": 60})
    print(f"\ndata-api v2 prices-history -> {c}: {str(d)[:250]}")

# 3. Check Deribit BTC expiries
_, db = get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", {"currency": "BTC", "kind": "option"})
expiries = sorted({x["instrument_name"].split("-")[1] for x in db.get("result", [])})
print(f"\nDeribit BTC expiries ({len(expiries)}): {expiries[:12]}")

_, de = get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", {"currency": "ETH", "kind": "option"})
e_exp = sorted({x["instrument_name"].split("-")[1] for x in de.get("result", [])})
print(f"Deribit ETH expiries ({len(e_exp)}): {e_exp[:12]}")

# 4. Check CME ZQ monthly futures tickers on Yahoo Finance
print("\nYahoo ZQ monthly tickers:")
for sym in ["ZQF27.CBT", "ZQG27.CBT", "ZQH27.CBT", "ZQJ27.CBT", "SR3H27.CME"]:
    c, y = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", {"range": "1mo", "interval": "1d"})
    if c == 200 and y.get("chart", {}).get("result"):
        cl = y["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        print(f"  {sym}: rows={len(cl)}, latest={cl[-1]}")
    else:
        print(f"  {sym}: HTTP {c}")
