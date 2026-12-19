import os
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
PROC_DIR = os.path.join(ROOT, "data", "processed")

h1 = pd.read_csv(os.path.join(PROC_DIR, "crypto_digital_comparison.csv"))
h2 = pd.read_csv(os.path.join(PROC_DIR, "intraday_leadlag.csv"))
h3 = pd.read_csv(os.path.join(PROC_DIR, "fomc_vs_zq_daily.csv"), index_col=0, parse_dates=True)
poly_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
poly_f = pd.read_csv(os.path.join(RAW_DIR, "poly_fed_snapshot.csv"))

print("=== 1. H1 EXTENDED DIAGNOSTICS (BL SKEW vs NAIVE N(d2) vs CALL SPREAD) ===")
mae_bl = h1["abs_diff_bl"].mean() * 100
mae_nd2 = h1["diff_nd2"].abs().mean() * 100
rmse_bl = np.sqrt((h1["diff_bl"] ** 2).mean()) * 100
rmse_nd2 = np.sqrt((h1["diff_nd2"] ** 2).mean()) * 100
print(f"MAE:  BL_skew={mae_bl:.3f}%, Naive_Nd2={mae_nd2:.3f}%")
print(f"RMSE: BL_skew={rmse_bl:.3f}%, Naive_Nd2={rmse_nd2:.3f}%")
cs_sub = h1.dropna(subset=["deribit_cs"]).copy()
cs_sub["diff_cs"] = cs_sub["poly_mid"] - cs_sub["deribit_cs"]
print(f"Call-spread matched (n={len(cs_sub)}): MAE |Poly - CS| = {cs_sub['diff_cs'].abs().mean()*100:.3f}%, mean_diff = {cs_sub['diff_cs'].mean()*100:+.3f}%")

# Strike-monotonicity audit across the 5 ladders
mono_violations = 0
total_pairs = 0
for ev_t, g in poly_c.sort_values("strike").groupby("event_title"):
    pxs = g["mid_price"].fillna(g["gamma_yes_price"]).values
    for idx in range(len(pxs) - 1):
        total_pairs += 1
        if pxs[idx] < pxs[idx + 1] - 1e-9:
            mono_violations += 1
            print(f"  Monotonicity violation in {ev_t}: K={g['strike'].iloc[idx]} ({pxs[idx]:.4f}) < K={g['strike'].iloc[idx+1]} ({pxs[idx+1]:.4f})")
print(f"Strike-monotonicity audit: {mono_violations}/{total_pairs} adjacent-strike violations")

print("\n=== 2. H2 AGGREGATE SUMMARY ===")
print(f"Contracts tested: {len(h2)}")
print(f"r0 (contemp delta corr): mean={h2['r0'].mean():.4f}, median={h2['r0'].median():.4f}, range=[{h2['r0'].min():.4f}, {h2['r0'].max():.4f}]")
print(f"Deribit->Poly Granger significant (p<0.05): {(h2['p_granger_der2poly']<0.05).sum()}/{len(h2)} (p<0.01: {(h2['p_granger_der2poly']<0.01).sum()}/{len(h2)})")
print(f"Poly->Deribit Granger significant (p<0.05): {(h2['p_granger_poly2der']<0.05).sum()}/{len(h2)}")
print(f"ECM lambda significant (p<0.05): {(h2['ecm_p']<0.05).sum()}/{len(h2)}")
print(f"Implied half-life (hours): mean={h2['half_life_h'].mean():.2f}h, median={h2['half_life_h'].median():.2f}h, range=[{h2['half_life_h'].min():.2f}h, {h2['half_life_h'].max():.2f}h]")

print("\n=== 3. H3 EXTENDED FOMC vs ZQ DIAGNOSTICS ===")
zq = pd.read_csv(os.path.join(RAW_DIR, "cme_zq_futures_1d.csv"))
zq["date"] = pd.to_datetime(zq["timestamp"], utc=True).dt.floor("D")
zq_piv = zq.pivot(index="date", columns="symbol", values="implied_rate_pct").dropna()
print("Latest ZQ implied rates (%):")
print(zq_piv.iloc[-1].round(4))

# OLS of Poly_Jan_bps on ZQ_adj_Jan_bps with HAC SEs
res_h3 = sm.OLS(h3["poly_jan_bps"], sm.add_constant(h3["zq_adj_jan_bps"])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
print(f"\nOLS Poly_Jan_bps ~ ZQ_adj_Jan_bps (n={len(h3)} days):")
print(f"  alpha = {res_h3.params['const']:+.2f} bps (SE={res_h3.bse['const']:.2f}, p={res_h3.pvalues['const']:.4f})")
print(f"  beta  = {res_h3.params['zq_adj_jan_bps']:.4f} (SE={res_h3.bse['zq_adj_jan_bps']:.4f}, t={res_h3.tvalues['zq_adj_jan_bps']:.2f}, p={res_h3.pvalues['zq_adj_jan_bps']:.4e}), R2={res_h3.rsquared:.4f}")
h3["diff_bps"] = h3["poly_jan_bps"] - h3["zq_adj_jan_bps"]
print(f"  Mean tracking gap (Poly - ZQ_adj): {h3['diff_bps'].mean():+.2f} bps (std={h3['diff_bps'].std():.2f} bps)")

# Also check March 2027 FOMC vs (ZQH27 - ZQG27) + (ZQJ27 - ZQH27)
# March 2027 meeting is Mar 16-17 -> ~15/31 days in Mar at new rate, Apr full month -> ZQJ27 - ZQG27 captures Mar hike!
ph = pd.read_csv(os.path.join(RAW_DIR, "poly_price_history.csv"))
def map_bps(q):
    ql = q.lower()
    if "no change" in ql: return 0.0
    if "decrease" in ql and "50+" in ql: return -50.0
    if "decrease" in ql and "25" in ql: return -25.0
    if "increase" in ql and "50+" in ql: return 50.0
    if "increase" in ql and "25" in ql: return 25.0
    return np.nan

ph_f = ph[ph["kind"] == "fed"].copy()
ph_f["bps"] = ph_f["question"].apply(map_bps)
ph_f["date"] = pd.to_datetime(ph_f["timestamp"], unit="s", utc=True).dt.floor("D")
mar_f = ph_f[ph_f["event_title"].str.contains("March")].groupby(["date", "bps"])["price"].last().unstack()
mar_f["sum_p"] = mar_f.sum(axis=1)
mar_f["poly_mar_bps"] = sum(mar_f[c] / mar_f["sum_p"] * c for c in mar_f.columns if isinstance(c, (int, float)))
# Expected cumulative hike by April (Jan + Mar) vs (ZQJ27 - ZQF27)
jan_f = ph_f[ph_f["event_title"].str.contains("January")].groupby(["date", "bps"])["price"].last().unstack()
jan_f["sum_p"] = jan_f.sum(axis=1)
jan_f["poly_jan_bps"] = sum(jan_f[c] / jan_f["sum_p"] * c for c in jan_f.columns if isinstance(c, (int, float)))

cum_df = pd.DataFrame({
    "poly_cum_jan_mar_bps": jan_f["poly_jan_bps"] + mar_f["poly_mar_bps"],
    "zq_apr_minus_jan_bps": (zq_piv["ZQJ27.CBT"] - zq_piv["ZQF27.CBT"]) * 100.0,
}).dropna()
if len(cum_df) >= 5:
    r_c, p_c = stats.pearsonr(cum_df["poly_cum_jan_mar_bps"], cum_df["zq_apr_minus_jan_bps"])
    print(f"Cumulative Jan+Mar FOMC vs (ZQJ27 - ZQF27) (n={len(cum_df)} days): latest Poly={cum_df['poly_cum_jan_mar_bps'].iloc[-1]:+.2f} bps vs ZQ={cum_df['zq_apr_minus_jan_bps'].iloc[-1]:+.2f} bps, r={r_c:.4f} (p={p_c:.4e})")

print("\n=== 4. H4 BOOK AUDIT (70 TOTAL CONTRACTS) ===")
all_b = pd.concat([
    poly_c[["event_title", "mid_price", "spread", "bid_size", "ask_size", "best_bid", "best_ask", "liquidity"]].assign(kind="crypto"),
    poly_f[["event_title", "mid_price", "spread", "bid_size", "ask_size", "best_bid", "best_ask", "liquidity"]].assign(kind="fed"),
], ignore_index=True)
print(f"Total contracts={len(all_b)}, two-sided quotes={all_b['spread'].notna().sum()}, one-sided/empty={(all_b['spread'].isna()).sum()}")
two_sided = all_b.dropna(subset=["spread"]).copy()
two_sided["tob_usd"] = (two_sided["bid_size"] + two_sided["ask_size"]) * two_sided["mid_price"]
for k, g in two_sided.groupby("kind"):
    print(f"  {k:8s}: n={len(g):2d}, mean_spread={g['spread'].mean()*100:.2f}c, med_spread={g['spread'].median()*100:.2f}c, med_tob=${g['tob_usd'].median():,.0f}, p25_tob=${g['tob_usd'].quantile(0.25):,.0f}, p75_tob=${g['tob_usd'].quantile(0.75):,.0f}")
