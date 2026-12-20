import json
import os
import numpy as np
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
PROC_DIR = os.path.join(ROOT, "data", "processed")
SETTLE_RAW_PATH = os.path.join(RAW_DIR, "dec19_realized_settlements.csv")

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})

poly_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
dec19 = poly_c[poly_c["event_title"].str.contains("December 19")].copy()
h1 = pd.read_csv(os.path.join(PROC_DIR, "crypto_digital_comparison.csv"))
dec19_h1 = h1[h1["event_title"].str.contains("December 19")].copy()

if os.path.exists(SETTLE_RAW_PATH):
    settle_df = pd.read_csv(SETTLE_RAW_PATH)
    settle_df["token_id_yes"] = settle_df["token_id_yes"].astype(str)
    outcomes_map = settle_df.set_index("token_id_yes").to_dict(orient="index")
else:
    outcomes_map = {}
    rows = []
    for slug in dec19["event_slug"].unique():
        r = S.get(f"https://gamma-api.polymarket.com/events/slug/{slug}", timeout=15)
        if r.status_code == 200:
            ev = r.json()
            for m in ev.get("markets", []):
                pxs = json.loads(m["outcomePrices"]) if isinstance(m.get("outcomePrices"), str) else m.get("outcomePrices", [])
                toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds", [])
                if toks and pxs:
                    rec = {
                        "token_id_yes": str(toks[0]),
                        "closed": m.get("closed"),
                        "settled_yes_price": float(pxs[0]),
                        "uma_status": m.get("umaResolutionStatus"),
                    }
                    outcomes_map[str(toks[0])] = rec
                    rows.append(rec)
    pd.DataFrame(rows).to_csv(SETTLE_RAW_PATH, index=False)

dec19_merged = pd.merge(
    dec19_h1,
    dec19[["event_title", "strike", "token_id_yes"]],
    on=["event_title", "strike"],
    how="left"
)
dec19_merged["token_id_yes"] = dec19_merged["token_id_yes"].astype(str)
dec19_merged["settled_yes_price"] = dec19_merged["token_id_yes"].map(lambda t: outcomes_map.get(t, {}).get("settled_yes_price"))
dec19_merged["market_closed"] = dec19_merged["token_id_yes"].map(lambda t: outcomes_map.get(t, {}).get("closed"))
dec19_merged["realized_y"] = np.where(dec19_merged["settled_yes_price"] >= 0.99, 1.0,
                             np.where(dec19_merged["settled_yes_price"] <= 0.01, 0.0, np.nan))
dec19_merged.to_csv(os.path.join(PROC_DIR, "dec19_settlement_audit.csv"), index=False)

valid = dec19_merged.dropna(subset=["realized_y"]).copy()
print(f"=== DEC 19 SETTLEMENT AUDIT (n={len(valid)}/{len(dec19_merged)} settled) ===")
if len(valid) > 0:
    eps = 1e-6
    y = valid["realized_y"].values
    for name, col in [("Polymarket Mid", "poly_mid"), ("Deribit BL (skew)", "deribit_bl"), ("Deribit Naive N(d2)", "deribit_nd2")]:
        p = np.clip(valid[col].values, eps, 1.0 - eps)
        brier = np.mean((p - y) ** 2)
        logloss = -np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p))
        print(f"  {name:20s}: Brier = {brier:.6f}, Log-Loss = {logloss:.6f}")
