import json
import os
import re
import time
from datetime import datetime, timezone
import requests
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE_DIR = os.path.join(ROOT, "data", "archive")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})


def safe_get(url, params=None, timeout=15):
    try:
        r = S.get(url, params=params, timeout=timeout)
        if r.status_code != 200:
            print(f"[WARN] GET {url} -> HTTP {r.status_code}")
            return None
        return r.json()
    except Exception as e:
        print(f"[WARN] GET {url} failed: {e}")
        return None


def upsert_csv(filename: str, new_df: pd.DataFrame, dedup_cols: list[str], sort_cols: list[str]):
    if new_df.empty:
        return
    path = os.path.join(ARCHIVE_DIR, filename)
    if os.path.exists(path):
        old_df = pd.read_csv(path)
        merged = pd.concat([old_df, new_df], ignore_index=True)
    else:
        merged = new_df.copy()
    for c in dedup_cols:
        if c in merged.columns:
            merged[c] = merged[c].astype(str)
    merged = merged.drop_duplicates(subset=[c for c in dedup_cols if c in merged.columns], keep="last")
    valid_sort = [c for c in sort_cols if c in merged.columns]
    if valid_sort:
        merged = merged.sort_values(valid_sort)
    merged.to_csv(path, index=False)
    print(f"[OK] {filename}: {len(merged)} total rows")


def parse_strike(q: str):
    m = re.search(r"\$([\d,]+(?:\.\d+)?)", q)
    return float(m.group(1).replace(",", "")) if m else None


def archive_polymarket(snap_utc: str, snap_date: str):
    evs = []
    for offset in [0, 100, 200]:
        d = safe_get("https://gamma-api.polymarket.com/events", {
            "active": "true",
            "closed": "false",
            "limit": 100,
            "offset": offset,
            "order": "volume24hr",
            "ascending": "false",
        })
        if not d:
            break
        evs.extend(d)

    book_rows = []
    for ev in evs:
        title = ev.get("title", "")
        is_crypto = ("Bitcoin above ___ on " in title) or ("Ethereum above ___ on " in title)
        is_fed = title.startswith("Fed Decision in ")
        if not (is_crypto or is_fed):
            continue
        for m in ev.get("markets", []):
            toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds", [])
            pxs = json.loads(m["outcomePrices"]) if isinstance(m.get("outcomePrices"), str) else m.get("outcomePrices", [])
            if not toks:
                continue
            tok = str(toks[0])
            bk = safe_get("https://clob.polymarket.com/book", {"token_id": tok})
            best_bid, best_ask, bid_sz, ask_sz = None, None, 0.0, 0.0
            if isinstance(bk, dict):
                bids = sorted(bk.get("bids", []), key=lambda x: float(x["price"]), reverse=True)
                asks = sorted(bk.get("asks", []), key=lambda x: float(x["price"]))
                if bids:
                    best_bid, bid_sz = float(bids[0]["price"]), float(bids[0]["size"])
                if asks:
                    best_ask, ask_sz = float(asks[0]["price"]), float(asks[0]["size"])
            book_rows.append({
                "snapshot_date": snap_date,
                "snapshot_utc": snap_utc,
                "kind": "crypto" if is_crypto else "fed",
                "event_title": title,
                "event_slug": ev.get("slug"),
                "question": m.get("question"),
                "strike": parse_strike(m.get("question", "")) if is_crypto else None,
                "end_date": m.get("endDate"),
                "token_id_yes": tok,
                "gamma_yes_price": float(pxs[0]) if pxs else None,
                "best_bid": best_bid,
                "best_ask": best_ask,
                "bid_size": bid_sz,
                "ask_size": ask_sz,
                "mid_price": (best_bid + best_ask) / 2.0 if (best_bid is not None and best_ask is not None) else None,
                "spread": (best_ask - best_bid) if (best_bid is not None and best_ask is not None) else None,
                "liquidity": float(m.get("liquidityNum") or 0),
                "volume24hr": float(m.get("volume24hr") or 0),
            })
            time.sleep(0.03)
    upsert_csv("poly_clob_daily.csv", pd.DataFrame(book_rows), ["snapshot_date", "token_id_yes"], ["snapshot_date", "event_title", "strike"])

    # Also archive closed crypto threshold settlements from previously tracked slugs
    clob_path = os.path.join(ARCHIVE_DIR, "poly_clob_daily.csv")
    candidate_slugs = {
        "bitcoin-above-on-december-19-2026",
        "ethereum-above-on-december-19-2026",
    }
    if os.path.exists(clob_path):
        clob_df = pd.read_csv(clob_path)
        now_ts = pd.Timestamp.now(timezone.utc)
        ended = clob_df[pd.to_datetime(clob_df["end_date"], utc=True) <= now_ts]
        candidate_slugs.update(ended["event_slug"].dropna().unique().tolist())

    settle_rows = []
    for slug in sorted(candidate_slugs):
        ev = safe_get(f"https://gamma-api.polymarket.com/events/slug/{slug}")
        if not ev or not ev.get("closed"):
            continue
        title = ev.get("title", "")
        for m in ev.get("markets", []):
            toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds", [])
            pxs = json.loads(m["outcomePrices"]) if isinstance(m.get("outcomePrices"), str) else m.get("outcomePrices", [])
            if toks and pxs:
                settle_rows.append({
                    "settled_date": snap_date,
                    "event_title": title,
                    "question": m.get("question"),
                    "strike": parse_strike(m.get("question", "")),
                    "end_date": m.get("endDate"),
                    "token_id_yes": str(toks[0]),
                    "settled_yes_price": float(pxs[0]),
                    "uma_status": m.get("umaResolutionStatus"),
                })
        time.sleep(0.05)
    upsert_csv("poly_settlements.csv", pd.DataFrame(settle_rows), ["token_id_yes"], ["end_date", "event_title", "strike"])


def archive_deribit(snap_utc: str, snap_date: str):
    opt_rows = []
    for ccy in ["BTC", "ETH"]:
        idx = safe_get("https://www.deribit.com/api/v2/public/get_index_price", {"index_name": f"{ccy.lower()}_usd"})
        summ = safe_get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", {"currency": ccy, "kind": "option"})
        if not summ or "result" not in summ:
            continue
        spot = idx["result"]["index_price"] if idx and "result" in idx else None
        for x in summ["result"]:
            parts = x["instrument_name"].split("-")
            opt_rows.append({
                "snapshot_date": snap_date,
                "snapshot_utc": snap_utc,
                "currency": ccy,
                "spot_index": spot,
                "instrument_name": x["instrument_name"],
                "expiry_str": parts[1],
                "strike": float(parts[2]),
                "opt_type": parts[3],
                "underlying_price": x.get("underlying_price"),
                "mark_iv": x.get("mark_iv"),
                "mark_price": x.get("mark_price"),
                "bid_price": x.get("bid_price"),
                "ask_price": x.get("ask_price"),
                "open_interest": x.get("open_interest"),
            })
    upsert_csv("deribit_options_daily.csv", pd.DataFrame(opt_rows), ["snapshot_date", "instrument_name"], ["snapshot_date", "currency", "expiry_str", "strike"])


def archive_zq():
    zq_rows = []
    for sym in ["ZQ=F", "ZQF27.CBT", "ZQG27.CBT", "ZQH27.CBT", "ZQJ27.CBT"]:
        y = safe_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", {"range": "1mo", "interval": "1d"})
        if y and y.get("chart", {}).get("result"):
            res = y["chart"]["result"][0]
            ts = res.get("timestamp", [])
            cl = res["indicators"]["quote"][0].get("close", [])
            for t, px in zip(ts, cl):
                if px is not None:
                    zq_rows.append({
                        "date": pd.to_datetime(t, unit="s", utc=True).strftime("%Y-%m-%d"),
                        "symbol": sym,
                        "close": float(px),
                        "implied_rate_pct": 100.0 - float(px),
                    })
    upsert_csv("cme_zq_daily.csv", pd.DataFrame(zq_rows), ["date", "symbol"], ["date", "symbol"])


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    snap_utc = now.isoformat()
    snap_date = now.strftime("%Y-%m-%d")
    archive_polymarket(snap_utc, snap_date)
    archive_deribit(snap_utc, snap_date)
    archive_zq()
