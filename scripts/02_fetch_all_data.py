import json
import os
import re
import time
from datetime import datetime, timezone
import requests
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})


def get_json(url, params=None, timeout=15):
    r = S.get(url, params=params, timeout=timeout)
    if r.status_code != 200:
        return r.status_code, r.text[:200]
    return 200, r.json()


def parse_strike(question: str):
    m = re.search(r"\$([\d,]+(?:\.\d+)?)", question)
    return float(m.group(1).replace(",", "")) if m else None


def fetch_polymarket_targets():
    all_events = []
    for offset in [0, 100, 200, 300]:
        c, d = get_json("https://gamma-api.polymarket.com/events", {
            "active": "true",
            "closed": "false",
            "limit": 100,
            "offset": offset,
            "order": "volume24hr",
            "ascending": "false",
        })
        if c != 200 or not d:
            break
        all_events.extend(d)

    crypto_rows = []
    fed_rows = []
    for ev in all_events:
        title = ev.get("title", "")
        is_crypto = any(p in title for p in [
            "Bitcoin above ___ on December 19",
            "Bitcoin above ___ on December 20",
            "Bitcoin above ___ on December 21",
            "Ethereum above ___ on December 19",
            "Ethereum above ___ on December 20",
            "Ethereum above ___ on December 21",
        ])
        is_fed = any(p in title for p in [
            "Fed Decision in January",
            "Fed Decision in March",
            "Fed Decision in April",
        ])
        if not (is_crypto or is_fed):
            continue

        for m in ev.get("markets", []):
            toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds", [])
            pxs = json.loads(m["outcomePrices"]) if isinstance(m.get("outcomePrices"), str) else m.get("outcomePrices", [])
            if not toks:
                continue
            yes_tok = toks[0]
            # Fetch live CLOB orderbook
            cb, bk = get_json("https://clob.polymarket.com/book", {"token_id": yes_tok})
            best_bid, best_ask, bid_sz, ask_sz = None, None, 0.0, 0.0
            n_bids, n_asks = 0, 0
            if cb == 200 and isinstance(bk, dict):
                bids = sorted(bk.get("bids", []), key=lambda x: float(x["price"]), reverse=True)
                asks = sorted(bk.get("asks", []), key=lambda x: float(x["price"]))
                n_bids, n_asks = len(bids), len(asks)
                if bids:
                    best_bid = float(bids[0]["price"])
                    bid_sz = float(bids[0]["size"])
                if asks:
                    best_ask = float(asks[0]["price"])
                    ask_sz = float(asks[0]["size"])

            row = {
                "event_title": title,
                "event_slug": ev.get("slug"),
                "question": m.get("question"),
                "end_date": m.get("endDate"),
                "token_id_yes": yes_tok,
                "gamma_yes_price": float(pxs[0]) if pxs else None,
                "best_bid": best_bid,
                "best_ask": best_ask,
                "bid_size": bid_sz,
                "ask_size": ask_sz,
                "mid_price": (best_bid + best_ask) / 2.0 if (best_bid is not None and best_ask is not None) else None,
                "spread": (best_ask - best_bid) if (best_bid is not None and best_ask is not None) else None,
                "n_bids": n_bids,
                "n_asks": n_asks,
                "liquidity": float(m.get("liquidityNum") or 0),
                "volume24hr": float(m.get("volume24hr") or 0),
            }
            if is_crypto:
                row["asset"] = "BTC" if "Bitcoin" in title else "ETH"
                row["strike"] = parse_strike(m.get("question", ""))
                crypto_rows.append(row)
            else:
                fed_rows.append(row)
            time.sleep(0.05)

    df_c = pd.DataFrame(crypto_rows)
    df_f = pd.DataFrame(fed_rows)
    df_c.to_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"), index=False)
    df_f.to_csv(os.path.join(RAW_DIR, "poly_fed_snapshot.csv"), index=False)
    print(f"Polymarket crypto snapshot: {len(df_c)} contracts across {df_c['event_title'].nunique() if not df_c.empty else 0} events")
    print(f"Polymarket fed snapshot: {len(df_f)} contracts across {df_f['event_title'].nunique() if not df_f.empty else 0} events")
    return df_c, df_f


def fetch_poly_history(df_c: pd.DataFrame, df_f: pd.DataFrame):
    hist_rows = []
    targets = []
    if not df_c.empty:
        for _, r in df_c.iterrows():
            targets.append(("crypto", r["event_title"], r["question"], r["asset"], r["strike"], r["end_date"], r["token_id_yes"]))
    if not df_f.empty:
        for _, r in df_f.iterrows():
            targets.append(("fed", r["event_title"], r["question"], "FED", None, r["end_date"], r["token_id_yes"]))

    for kind, ev_t, q, asset, strike, end_d, tok in targets:
        c, d = get_json("https://data-api.polymarket.com/v2/prices-history", {
            "token_id": tok,
            "interval": "1m",
            "bucket_seconds": 3600,
        })
        if c != 200 or not isinstance(d, dict):
            # Try interval=max
            c, d = get_json("https://data-api.polymarket.com/v2/prices-history", {
                "token_id": tok,
                "interval": "max",
            })
        pts = d.get("history", []) if isinstance(d, dict) else []
        for pt in pts:
            hist_rows.append({
                "kind": kind,
                "event_title": ev_t,
                "question": q,
                "asset": asset,
                "strike": strike,
                "end_date": end_d,
                "token_id_yes": tok,
                "t": pt.get("t"),
                "p": pt.get("p"),
            })
        time.sleep(0.05)
    df_h = pd.DataFrame(hist_rows)
    df_h.to_csv(os.path.join(RAW_DIR, "poly_price_history.csv"), index=False)
    print(f"Polymarket price history: {len(df_h)} rows across {df_h['token_id_yes'].nunique() if not df_h.empty else 0} tokens")


def fetch_deribit():
    for ccy in ["BTC", "ETH"]:
        _, idx = get_json("https://www.deribit.com/api/v2/public/get_index_price", {"index_name": f"{ccy.lower()}_usd"})
        idx_px = idx["result"]["index_price"]
        _, summ = get_json("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", {"currency": ccy, "kind": "option"})
        rows = summ.get("result", [])
        df = pd.DataFrame(rows)
        df["spot_index_at_fetch"] = idx_px
        df["fetch_utc"] = datetime.now(timezone.utc).isoformat()
        # Parse instrument_name: BTC-19DEC26-45000-C
        parts = df["instrument_name"].str.split("-", expand=True)
        df["expiry_str"] = parts[1]
        df["strike"] = parts[2].astype(float)
        df["opt_type"] = parts[3]
        df.to_csv(os.path.join(RAW_DIR, f"deribit_{ccy.lower()}_options.csv"), index=False)
        print(f"Deribit {ccy} options: {len(df)} contracts, spot={idx_px}")

        # Hourly perp klines (last 14 days) for lead-lag
        end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        start_ms = end_ms - 14 * 86400 * 1000
        _, kl = get_json("https://www.deribit.com/api/v2/public/get_tradingview_chart_data", {
            "instrument_name": f"{ccy}-PERPETUAL",
            "start_timestamp": start_ms,
            "end_timestamp": end_ms,
            "resolution": "60",
        })
        if isinstance(kl, dict) and kl.get("result", {}).get("ticks"):
            res = kl["result"]
            df_k = pd.DataFrame({
                "timestamp": pd.to_datetime(res["ticks"], unit="ms", utc=True),
                "open": res["open"],
                "high": res["high"],
                "low": res["low"],
                "close": res["close"],
                "volume": res["volume"],
            })
            df_k.to_csv(os.path.join(RAW_DIR, f"deribit_{ccy.lower()}_klines_1h.csv"), index=False)
            print(f"Deribit {ccy} 1h klines: {len(df_k)} rows")


def fetch_zq_futures():
    all_zq = []
    for sym in ["ZQ=F", "ZQF27.CBT", "ZQG27.CBT", "ZQH27.CBT", "ZQJ27.CBT"]:
        c, y = get_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", {"range": "3mo", "interval": "1d"})
        if c == 200 and y.get("chart", {}).get("result"):
            res = y["chart"]["result"][0]
            ts = res.get("timestamp", [])
            cl = res["indicators"]["quote"][0].get("close", [])
            for t, px in zip(ts, cl):
                if px is not None:
                    all_zq.append({
                        "symbol": sym,
                        "timestamp": pd.to_datetime(t, unit="s", utc=True),
                        "close": float(px),
                        "implied_rate_pct": 100.0 - float(px),
                    })
    df_z = pd.DataFrame(all_zq)
    df_z.to_csv(os.path.join(RAW_DIR, "cme_zq_futures_1d.csv"), index=False)
    print(f"CME ZQ futures: {len(df_z)} rows across {df_z['symbol'].nunique() if not df_z.empty else 0} contracts")


if __name__ == "__main__":
    df_c, df_f = fetch_polymarket_targets()
    fetch_poly_history(df_c, df_f)
    fetch_deribit()
    fetch_zq_futures()
