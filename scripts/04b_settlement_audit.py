import json
import os
import numpy as np
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
ARCHIVE_DIR = os.path.join(ROOT, "data", "archive")
PROC_DIR = os.path.join(ROOT, "data", "processed")
SETTLE_RAW_PATH = os.path.join(RAW_DIR, "dec19_realized_settlements.csv")
ARCHIVE_SETTLE_PATH = os.path.join(ARCHIVE_DIR, "poly_settlements.csv")

poly_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
h1 = pd.read_csv(os.path.join(PROC_DIR, "crypto_digital_comparison.csv"))

# Load combined multi-day settlement archive (Dec 19, Dec 20, Dec 21 = 66 settled outcomes)
outcomes_map: dict[str, dict] = {}
if os.path.exists(SETTLE_RAW_PATH):
    sdf = pd.read_csv(SETTLE_RAW_PATH)
    sdf["token_id_yes"] = sdf["token_id_yes"].astype(str)
    for tok, row in sdf.set_index("token_id_yes").iterrows():
        outcomes_map[tok] = row.to_dict()

if os.path.exists(ARCHIVE_SETTLE_PATH):
    adf = pd.read_csv(ARCHIVE_SETTLE_PATH)
    adf["token_id_yes"] = adf["token_id_yes"].astype(str)
    for tok, row in adf.set_index("token_id_yes").iterrows():
        outcomes_map[tok] = {
            "settled_yes_price": row["settled_yes_price"],
            "closed": True,
            "uma_status": row.get("uma_status"),
        }

# 1. Preserve Dec 19 cohort (N=22, exact 24h expiry audit)
dec19 = poly_c[poly_c["event_title"].str.contains("December 19")].copy()
dec19_h1 = h1[h1["event_title"].str.contains("December 19")].copy()
dec19_merged = pd.merge(dec19_h1, dec19[["event_title", "strike", "token_id_yes"]], on=["event_title", "strike"], how="left")
dec19_merged["token_id_yes"] = dec19_merged["token_id_yes"].astype(str)
dec19_merged["settled_yes_price"] = dec19_merged["token_id_yes"].map(lambda t: outcomes_map.get(t, {}).get("settled_yes_price"))
dec19_merged["market_closed"] = dec19_merged["token_id_yes"].map(lambda t: outcomes_map.get(t, {}).get("closed"))
dec19_merged["realized_y"] = np.where(dec19_merged["settled_yes_price"] >= 0.99, 1.0,
                             np.where(dec19_merged["settled_yes_price"] <= 0.01, 0.0, np.nan))
dec19_merged.to_csv(os.path.join(PROC_DIR, "dec19_settlement_audit.csv"), index=False)

# 2. Full Multi-Day Settled Cohort (Dec 19 + Dec 20 + Dec 21 = 55/55 contracts from Dec 18 16:58 UTC pre-expiry surface!)
all_merged = pd.merge(h1, poly_c[["event_title", "strike", "token_id_yes"]], on=["event_title", "strike"], how="left")
all_merged["token_id_yes"] = all_merged["token_id_yes"].astype(str)
all_merged["settled_yes_price"] = all_merged["token_id_yes"].map(lambda t: outcomes_map.get(t, {}).get("settled_yes_price"))
all_merged["realized_y"] = np.where(all_merged["settled_yes_price"] >= 0.99, 1.0,
                           np.where(all_merged["settled_yes_price"] <= 0.01, 0.0, np.nan))
all_merged.to_csv(os.path.join(PROC_DIR, "multiday_settlement_audit.csv"), index=False)

valid19 = dec19_merged.dropna(subset=["realized_y"]).copy()
valid_all = all_merged.dropna(subset=["realized_y"]).copy()

eps = 1e-6
def score_df(df_sub: pd.DataFrame, label: str) -> list[dict]:
    out = []
    y = df_sub["realized_y"].values
    for name, col in [("Polymarket Mid", "poly_mid"), ("Deribit BL (skew)", "deribit_bl"), ("Deribit Naive N(d2)", "deribit_nd2")]:
        p = np.clip(df_sub[col].values, eps, 1.0 - eps)
        brier = float(np.mean((p - y) ** 2))
        logloss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
        out.append({"cohort": label, "n_contracts": len(df_sub), "model": name, "brier": round(brier, 6), "logloss": round(logloss, 6)})
    return out

rows = score_df(valid19, "Dec 19 (24h, N=22)")
for dt_lbl in ["December 19", "December 20", "December 21"]:
    sub = valid_all[valid_all["event_title"].str.contains(dt_lbl)]
    if len(sub):
        rows.extend(score_df(sub, f"{dt_lbl} (N={len(sub)})"))
rows.extend(score_df(valid_all, f"All Pooled Dec 19-21 (N={len(valid_all)})"))
t_audit = pd.DataFrame(rows)
t_audit.to_csv(os.path.join(PROC_DIR, "multiday_settlement_scores.csv"), index=False)
print("=== MULTI-DAY REALIZED SETTLEMENT AUDIT (DEC 19-21) ===")
print(t_audit.to_string(index=False))
