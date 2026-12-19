import os
import time
import requests
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")

S = requests.Session()
S.headers.update({"User-Agent": "PolymarketDigitalResearch/1.0"})

df_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
df_f = pd.read_csv(os.path.join(RAW_DIR, "poly_fed_snapshot.csv"))

hist_rows = []

for _, r in df_c.iterrows():
    tok = str(r["token_id_yes"])
    resp = S.get("https://data-api.polymarket.com/v2/prices-history", params={"token_id": tok, "interval": "1w"}, timeout=15)
    if resp.status_code == 200:
        for pt in resp.json().get("data", []):
            hist_rows.append({
                "kind": "crypto",
                "event_title": r["event_title"],
                "question": r["question"],
                "asset": r["asset"],
                "strike": r["strike"],
                "end_date": r["end_date"],
                "token_id_yes": tok,
                "timestamp": pt["timestamp"],
                "price": pt["price"],
                "resolution_seconds": pt.get("resolution_seconds"),
            })
    time.sleep(0.04)

for _, r in df_f.iterrows():
    tok = str(r["token_id_yes"])
    resp = S.get("https://data-api.polymarket.com/v2/prices-history", params={"token_id": tok, "interval": "1m"}, timeout=15)
    if resp.status_code == 200:
        for pt in resp.json().get("data", []):
            hist_rows.append({
                "kind": "fed",
                "event_title": r["event_title"],
                "question": r["question"],
                "asset": "FED",
                "strike": None,
                "end_date": r["end_date"],
                "token_id_yes": tok,
                "timestamp": pt["timestamp"],
                "price": pt["price"],
                "resolution_seconds": pt.get("resolution_seconds"),
            })
    time.sleep(0.04)

df_h = pd.DataFrame(hist_rows)
df_h.to_csv(os.path.join(RAW_DIR, "poly_price_history.csv"), index=False)
print(f"Saved poly_price_history.csv: {len(df_h)} rows across {df_h['token_id_yes'].nunique()} tokens")
print(df_h.groupby("kind")["resolution_seconds"].value_counts())
