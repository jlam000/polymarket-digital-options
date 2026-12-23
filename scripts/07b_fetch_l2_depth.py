"""
Fetch multi-level Polymarket CLOB orderbook depth curves for active Crypto & Fed FOMC contracts
so CI/econometrics can compute exact $50 -> $5,000 sweep slippage & arbitrage capacity deterministically.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
ARCHIVE_DIR = os.path.join(ROOT, "data", "archive")

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})


def sweep_levels(levels: list[tuple[float, float]], target_usd: float, side: str, mid: float) -> tuple[float | None, float]:
    """Compute share-weighted execution VWAP & slippage (cents) for a $target_usd market sweep; return (slip_cents, filled_usd)."""
    rem = target_usd
    notional, shares = 0.0, 0.0
    for px, sz in levels:
        usd_avail = px * sz
        take_usd = min(rem, usd_avail)
        shares += take_usd / px if px > 0 else 0.0
        notional += take_usd
        rem -= take_usd
        if rem <= 1e-6:
            break
    filled = target_usd - rem
    if filled < target_usd * 0.99 or shares <= 0:
        return None, round(filled, 2)
    vwap = notional / shares
    slip_c = ((mid - vwap) * 100.0) if side == "bid" else ((vwap - mid) * 100.0)
    return round(float(slip_c), 3), round(float(filled), 2)


def main() -> None:
    cl = pd.read_csv(os.path.join(ARCHIVE_DIR, "poly_clob_daily.csv"))
    latest_dt = cl["snapshot_date"].max()
    sub = cl[cl["snapshot_date"] == latest_dt].copy()

    rows = []
    snap_utc = datetime.now(timezone.utc).isoformat()
    for _, r in sub.iterrows():
        tok = str(r["token_id_yes"])
        try:
            bk = S.get("https://clob.polymarket.com/book", params={"token_id": tok}, timeout=12).json()
        except Exception:
            continue
        bids = sorted([(float(x["price"]), float(x["size"])) for x in bk.get("bids", []) if float(x["price"]) > 0], key=lambda x: -x[0])
        asks = sorted([(float(x["price"]), float(x["size"])) for x in bk.get("asks", []) if float(x["price"]) > 0], key=lambda x: x[0])
        if not bids or not asks:
            continue
        bb, ba = bids[0][0], asks[0][0]
        mid = 0.5 * (bb + ba)
        tot_bid_usd = sum(p * s for p, s in bids)
        tot_ask_usd = sum(p * s for p, s in asks)
        within_5c_usd = sum(p * s for p, s in bids if p >= mid - 0.05) + sum(p * s for p, s in asks if p <= mid + 0.05)
        rec = {
            "captured_utc": snap_utc,
            "kind": r["kind"],
            "event_title": r["event_title"],
            "strike": r["strike"],
            "token_id_yes": tok,
            "mid_price": round(mid, 4),
            "spread_cents": round((ba - bb) * 100.0, 3),
            "tob_usd": round(bb * bids[0][1] + ba * asks[0][1], 2),
            "within_5c_usd": round(within_5c_usd, 2),
            "total_book_usd": round(tot_bid_usd + tot_ask_usd, 2),
        }
        for usd in [50, 250, 1000, 5000]:
            sb, _ = sweep_levels(bids, float(usd), "bid", mid)
            sa, _ = sweep_levels(asks, float(usd), "ask", mid)
            rec[f"slip_{usd}_bid_c"] = sb
            rec[f"slip_{usd}_ask_c"] = sa
            if sb is not None and sa is not None:
                rec[f"slip_{usd}_mid_c"] = round(0.5 * (sb + sa), 3)
            else:
                rec[f"slip_{usd}_mid_c"] = None
        rows.append(rec)
        time.sleep(0.03)

    df_out = pd.DataFrame(rows)
    df_out.to_csv(os.path.join(RAW_DIR, "poly_l2_depth_levels.csv"), index=False)
    print(f"[OK] poly_l2_depth_levels.csv: {len(df_out)} full L2 books ({df_out['kind'].value_counts().to_dict()})")


if __name__ == "__main__":
    main()
