import os
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.stats import norm
from statsmodels.tsa.stattools import grangercausalitytests

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
PROC_DIR = os.path.join(ROOT, "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)

# ==============================================================================
# H1: CRYPTO DIGITAL REPLICATION (POLYMARKET vs DERIBIT SKEW-ADJUSTED DIGITAL)
# ==============================================================================
print("=== H1: POLYMARKET vs DERIBIT DIGITAL OPTION PRICING ===")
poly_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
poly_c["end_dt"] = pd.to_datetime(poly_c["end_date"], utc=True)

EXPIRY_MAP_UTC = {
    "19DEC26": pd.Timestamp("2026-12-19 08:00:00", tz="UTC"),
    "20DEC26": pd.Timestamp("2026-12-20 08:00:00", tz="UTC"),
    "21DEC26": pd.Timestamp("2026-12-21 08:00:00", tz="UTC"),
    "22DEC26": pd.Timestamp("2026-12-22 08:00:00", tz="UTC"),
    "25DEC26": pd.Timestamp("2026-12-25 08:00:00", tz="UTC"),
}

deribit_dfs = {}
for ccy in ["BTC", "ETH"]:
    df = pd.read_csv(os.path.join(RAW_DIR, f"deribit_{ccy.lower()}_options.csv"))
    df["fetch_dt"] = pd.to_datetime(df["fetch_utc"], utc=True)
    df["exp_dt"] = df["expiry_str"].map(EXPIRY_MAP_UTC)
    deribit_dfs[ccy] = df


def get_smile_iv_and_slope(opt_df: pd.DataFrame, expiry_str: str, K: float):
    sub = opt_df[(opt_df["expiry_str"] == expiry_str) & (opt_df["opt_type"] == "C")].sort_values("strike")
    sub = sub.dropna(subset=["mark_iv", "underlying_price"])
    strikes = sub["strike"].values
    ivs = sub["mark_iv"].values / 100.0
    F = float(sub["underlying_price"].median())
    iv_k = float(np.interp(K, strikes, ivs))
    # Central finite difference for d(sigma)/dK using +/- 1% strike step
    dk = max(K * 0.01, 1.0)
    iv_hi = float(np.interp(K + dk, strikes, ivs))
    iv_lo = float(np.interp(K - dk, strikes, ivs))
    dsigma_dk = (iv_hi - iv_lo) / (2.0 * dk)
    return iv_k, dsigma_dk, F, sub


def call_spread_digital(sub_calls: pd.DataFrame, K: float):
    """Model-free static call-spread replication using nearest straddling call strikes."""
    strikes = np.sort(sub_calls["strike"].unique())
    if K <= strikes[0] or K >= strikes[-1]:
        return np.nan, np.nan, np.nan
    idx = np.searchsorted(strikes, K)
    k1, k2 = strikes[idx - 1], strikes[idx]
    if k1 == K and idx < len(strikes) - 1:
        k2 = strikes[idx + 1]
    c1 = sub_calls[sub_calls["strike"] == k1].iloc[0]
    c2 = sub_calls[sub_calls["strike"] == k2].iloc[0]
    F = float(c1["underlying_price"])
    dk = k2 - k1
    # Deribit prices are in coin; convert to USD by multiplying by F
    mid1 = float(c1["mark_price"]) * F
    mid2 = float(c2["mark_price"]) * F
    p_mid = np.clip((mid1 - mid2) / dk, 0.0, 1.0)

    # Bid/ask replication bounds if both bid and ask exist
    p_lo, p_hi = np.nan, np.nan
    if pd.notna(c1["bid_price"]) and pd.notna(c2["ask_price"]) and c1["bid_price"] > 0 and c2["ask_price"] > 0:
        p_lo = np.clip((float(c1["bid_price"]) * F - float(c2["ask_price"]) * F) / dk, 0.0, 1.0)
    if pd.notna(c1["ask_price"]) and pd.notna(c2["bid_price"]) and c1["ask_price"] > 0 and c2["bid_price"] > 0:
        p_hi = np.clip((float(c1["ask_price"]) * F - float(c2["bid_price"]) * F) / dk, 0.0, 1.0)
    return p_mid, p_lo, p_hi


h1_rows = []
for _, r in poly_c.iterrows():
    ccy = r["asset"]
    K = float(r["strike"])
    t_poly_dt = r["end_dt"]
    opt_df = deribit_dfs[ccy]
    t0_dt = opt_df["fetch_dt"].iloc[0]

    # Map Polymarket end date (Dec 19/20/21 17:00 UTC) to bracketing Deribit expiries (08:00 UTC)
    day = t_poly_dt.day
    e1 = f"{day}DEC26"
    e2 = f"{day+1}DEC26"
    t1_dt = EXPIRY_MAP_UTC[e1]
    t2_dt = EXPIRY_MAP_UTC[e2]

    T1 = (t1_dt - t0_dt).total_seconds() / (365.0 * 86400.0)
    T2 = (t2_dt - t0_dt).total_seconds() / (365.0 * 86400.0)
    T_poly = (t_poly_dt - t0_dt).total_seconds() / (365.0 * 86400.0)
    w = (T2 - T_poly) / (T2 - T1)

    iv1, slope1, F1, sub1 = get_smile_iv_and_slope(opt_df, e1, K)
    iv2, slope2, F2, sub2 = get_smile_iv_and_slope(opt_df, e2, K)

    var_poly = w * (iv1 ** 2 * T1) + (1.0 - w) * (iv2 ** 2 * T2)
    iv_poly = np.sqrt(var_poly / T_poly)
    F_poly = w * F1 + (1.0 - w) * F2
    slope_poly = w * slope1 + (1.0 - w) * slope2

    d2 = (np.log(F_poly / K) - 0.5 * (iv_poly ** 2) * T_poly) / (iv_poly * np.sqrt(T_poly))
    p_bs_flat = float(norm.cdf(d2))
    # Breeden-Litzenberger skew correction: N(d2) - phi(d2) * sqrt(T) * K * d(sigma)/dK
    p_bl = float(np.clip(p_bs_flat - norm.pdf(d2) * np.sqrt(T_poly) * K * slope_poly, 0.0, 1.0))

    cs1_mid, cs1_lo, cs1_hi = call_spread_digital(sub1, K)
    cs2_mid, cs2_lo, cs2_hi = call_spread_digital(sub2, K)
    p_cs = w * cs1_mid + (1.0 - w) * cs2_mid if (pd.notna(cs1_mid) and pd.notna(cs2_mid)) else np.nan

    p_poly = float(r["mid_price"]) if pd.notna(r["mid_price"]) else float(r["gamma_yes_price"])
    h1_rows.append({
        "event_title": r["event_title"],
        "asset": ccy,
        "strike": K,
        "T_hours": T_poly * 365 * 24,
        "forward": F_poly,
        "moneyness_pct": (K / F_poly - 1.0) * 100.0,
        "iv_pct": iv_poly * 100.0,
        "poly_bid": r["best_bid"],
        "poly_ask": r["best_ask"],
        "poly_mid": p_poly,
        "poly_spread": r["spread"],
        "bid_size": r["bid_size"],
        "ask_size": r["ask_size"],
        "deribit_nd2": p_bs_flat,
        "deribit_bl": p_bl,
        "deribit_cs": p_cs,
        "diff_bl": p_poly - p_bl,
        "diff_nd2": p_poly - p_bs_flat,
        "abs_diff_bl": abs(p_poly - p_bl),
    })

h1_df = pd.DataFrame(h1_rows)
h1_df.to_csv(os.path.join(PROC_DIR, "crypto_digital_comparison.csv"), index=False)

t_bl, p_val_bl = stats.ttest_1samp(h1_df["diff_bl"], 0.0)
w_bl, pw_bl = stats.wilcoxon(h1_df["diff_bl"])
print(f"Matched contracts: N={len(h1_df)} (BTC={len(h1_df[h1_df['asset']=='BTC'])}, ETH={len(h1_df[h1_df['asset']=='ETH'])})")
print(f"Mean (Poly - Deribit_BL): {h1_df['diff_bl'].mean()*100:+.2f}% (SE={h1_df['diff_bl'].sem()*100:.2f}%, t={t_bl:.3f}, p={p_val_bl:.4f}, Wilcoxon p={pw_bl:.4f})")
print(f"MAE |Poly - Deribit_BL|:  {h1_df['abs_diff_bl'].mean()*100:.2f}% (median={h1_df['abs_diff_bl'].median()*100:.2f}%, max={h1_df['abs_diff_bl'].max()*100:.2f}%)")
print(f"Corr(Deribit_BL, Deribit_CS): {h1_df[['deribit_bl','deribit_cs']].dropna().corr().iloc[0,1]:.4f}")

# Favourite-longshot bias test:
# 1) Regress (Poly - Deribit_BL) on (0.5 - Deribit_BL) [positive beta => overprices low-prob longshots & underprices high-prob favorites]
h1_df["longshot_dev"] = 0.5 - h1_df["deribit_bl"]
res_flb = sm.OLS(h1_df["diff_bl"], sm.add_constant(h1_df["longshot_dev"])).fit(cov_type="HC3")
print(f"FLB regression (diff_bl ~ 0.5 - P_BL): beta={res_flb.params['longshot_dev']:.4f} (HC3 SE={res_flb.bse['longshot_dev']:.4f}, t={res_flb.tvalues['longshot_dev']:.3f}, p={res_flb.pvalues['longshot_dev']:.4f}), R2={res_flb.rsquared:.4f}")

# Tail split: Deep OTM longshots (P_BL < 0.15), Mid (0.15 <= P_BL <= 0.85), Deep ITM favorites (P_BL > 0.85)
for lbl, cond in [
    ("Longshots (P_BL < 0.15)", h1_df["deribit_bl"] < 0.15),
    ("Body (0.15 <= P_BL <= 0.85)", (h1_df["deribit_bl"] >= 0.15) & (h1_df["deribit_bl"] <= 0.85)),
    ("Favorites (P_BL > 0.85)", h1_df["deribit_bl"] > 0.85),
]:
    sub = h1_df[cond]
    if len(sub) > 1:
        t_s, p_s = stats.ttest_1samp(sub["diff_bl"], 0.0)
        print(f"  {lbl:28s}: n={len(sub):2d}, mean_diff={sub['diff_bl'].mean()*100:+.2f}%, SE={sub['diff_bl'].sem()*100:.2f}%, t={t_s:.2f}, p={p_s:.4f}")

# ==============================================================================
# H2: INTRADAY LEAD-LAG & ECM (POLYMARKET 1H vs DERIBIT 1H IMPLIED DIGITAL)
# ==============================================================================
print("\n=== H2: INTRADAY LEAD-LAG & ECM (POLYMARKET vs DERIBIT 1H SPOT-IMPLIED) ===")
ph = pd.read_csv(os.path.join(RAW_DIR, "poly_price_history.csv"))
ph_c = ph[ph["kind"] == "crypto"].copy()
ph_c["dt"] = pd.to_datetime(ph_c["timestamp"], unit="s", utc=True).dt.floor("h")
ph_1h = ph_c.groupby(["event_title", "asset", "strike", "end_date", "dt"])["price"].last().reset_index()

kl_btc = pd.read_csv(os.path.join(RAW_DIR, "deribit_btc_klines_1h.csv"))
kl_btc["dt"] = pd.to_datetime(kl_btc["timestamp"], utc=True).dt.floor("h")
kl_eth = pd.read_csv(os.path.join(RAW_DIR, "deribit_eth_klines_1h.csv"))
kl_eth["dt"] = pd.to_datetime(kl_eth["timestamp"], utc=True).dt.floor("h")

# Pick near-ATM contracts (mean price between 0.15 and 0.85 and >= 24 hourly obs)
h2_results = []
for (ev_t, asset, K, end_d), grp in ph_1h.groupby(["event_title", "asset", "strike", "end_date"]):
    if len(grp) < 24 or not (0.15 <= grp["price"].mean() <= 0.85):
        continue
    kl = kl_btc if asset == "BTC" else kl_eth
    m = pd.merge(grp, kl[["dt", "close"]], on="dt").sort_values("dt")
    # Match snapshot IV from h1_df
    match = h1_df[(h1_df["event_title"] == ev_t) & (h1_df["strike"] == K)]
    if match.empty or len(m) < 24:
        continue
    sigma = float(match["iv_pct"].iloc[0]) / 100.0
    end_dt = pd.to_datetime(end_d, utc=True)
    T_rem = np.maximum((end_dt - m["dt"]).dt.total_seconds().values / (365 * 86400), 1.0 / (365 * 24))
    d2 = (np.log(m["close"].values / K) - 0.5 * sigma ** 2 * T_rem) / (sigma * np.sqrt(T_rem))
    m["p_deribit_1h"] = norm.cdf(d2)
    m["dp_poly"] = m["price"].diff()
    m["dp_der"] = m["p_deribit_1h"].diff()
    m["spread"] = m["price"] - m["p_deribit_1h"]
    m["d_spread"] = m["spread"].diff()
    m["lag_spread"] = m["spread"].shift(1)
    m = m.dropna()
    if len(m) < 20:
        continue

    r0 = m["dp_der"].corr(m["dp_poly"])
    r_p1 = m["dp_der"].corr(m["dp_poly"].shift(-1))  # Deribit leads Poly by 1h
    r_m1 = m["dp_der"].corr(m["dp_poly"].shift(1))   # Poly leads Deribit by 1h
    gc_d2p = grangercausalitytests(m[["dp_poly", "dp_der"]], maxlag=2)[1][0]["ssr_ftest"][1]
    gc_p2d = grangercausalitytests(m[["dp_der", "dp_poly"]], maxlag=2)[1][0]["ssr_ftest"][1]
    ecm = sm.OLS(m["d_spread"], sm.add_constant(m["lag_spread"])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    lam = ecm.params["lag_spread"]
    hl = -np.log(2) / np.log(1 + lam) if (-1 < lam < 0) else np.nan
    h2_results.append({
        "event": ev_t,
        "asset": asset,
        "strike": K,
        "n_hours": len(m),
        "r0": r0,
        "r_der_lead1h": r_p1,
        "r_poly_lead1h": r_m1,
        "p_granger_der2poly": gc_d2p,
        "p_granger_poly2der": gc_p2d,
        "ecm_lambda": lam,
        "ecm_se": ecm.bse["lag_spread"],
        "ecm_p": ecm.pvalues["lag_spread"],
        "half_life_h": hl,
    })

h2_df = pd.DataFrame(h2_results)
h2_df.to_csv(os.path.join(PROC_DIR, "intraday_leadlag.csv"), index=False)
print(f"Near-ATM contracts tested (n_hours >= 24): {len(h2_df)}")
if not h2_df.empty:
    print(h2_df[["asset", "strike", "n_hours", "r0", "r_der_lead1h", "p_granger_der2poly", "ecm_lambda", "ecm_p", "half_life_h"]].to_string(index=False))

# ==============================================================================
# H3: FOMC MACRO DIGITAL CALIBRATION vs CME 30-DAY FED FUNDS FUTURES (ZQ)
# ==============================================================================
print("\n=== H3: POLYMARKET FOMC vs CME FED FUNDS FUTURES (ZQ) ===")
poly_f = pd.read_csv(os.path.join(RAW_DIR, "poly_fed_snapshot.csv"))

def map_bps(q: str) -> float:
    ql = q.lower()
    if "no change" in ql:
        return 0.0
    if "decrease" in ql and "50+" in ql:
        return -50.0
    if "decrease" in ql and "25" in ql:
        return -25.0
    if "increase" in ql and "50+" in ql:
        return 50.0
    if "increase" in ql and "25" in ql:
        return 25.0
    return np.nan

poly_f["bps"] = poly_f["question"].apply(map_bps)
for ev_t, g in poly_f.groupby("event_title"):
    sum_mid = g["mid_price"].sum()
    sum_bid = g["best_bid"].sum()
    sum_ask = g["best_ask"].sum()
    exp_bps = (g["mid_price"] / sum_mid * g["bps"]).sum()
    print(f"{ev_t:28s}: sum_mid={sum_mid:.4f}, sum_bid={sum_bid:.4f}, sum_ask={sum_ask:.4f}, E[d_r]_Poly={exp_bps:+.2f} bps")

# Time-series comparison for January 2027 FOMC vs (ZQG27 - ZQF27)
# Note: Jan 2027 FOMC meeting is Jan 26-27, 2027 -> ZQF27 reflects ~26 days pre-FOMC + 5 days post-FOMC (or ZQG27 is full Feb post-FOMC).
# Let's align daily ZQF27, ZQG27, ZQH27, ZQJ27 with daily Polymarket Jan FOMC implied expected bps!
zq = pd.read_csv(os.path.join(RAW_DIR, "cme_zq_futures_1d.csv"))
zq["date"] = pd.to_datetime(zq["timestamp"], utc=True).dt.floor("D")
zq_piv = zq.pivot(index="date", columns="symbol", values="implied_rate_pct").dropna()
# ZQG27 - ZQF27 measures the implied rate jump between Jan average and Feb average (in bps)
zq_piv["zq_jan_feb_bps"] = (zq_piv["ZQG27.CBT"] - zq_piv["ZQF27.CBT"]) * 100.0
# Adjust for Jan meeting timing (if meeting is Jan 27, 5/31 days in Jan carry the hike -> factor 31/26 = 1.1923)
zq_piv["zq_adj_jan_bps"] = zq_piv["zq_jan_feb_bps"] * (31.0 / 26.0)

ph_f = ph[ph["kind"] == "fed"].copy()
ph_f["bps"] = ph_f["question"].apply(map_bps)
ph_f["date"] = pd.to_datetime(ph_f["timestamp"], unit="s", utc=True).dt.floor("D")
jan_f = ph_f[ph_f["event_title"].str.contains("January")].groupby(["date", "bps"])["price"].last().unstack()
jan_f["sum_p"] = jan_f.sum(axis=1)
jan_f["poly_jan_bps"] = sum(jan_f[c] / jan_f["sum_p"] * c for c in jan_f.columns if isinstance(c, (int, float)))
h3_m = pd.merge(jan_f[["poly_jan_bps", "sum_p"]], zq_piv[["zq_jan_feb_bps", "zq_adj_jan_bps"]], left_index=True, right_index=True).dropna()
h3_m.to_csv(os.path.join(PROC_DIR, "fomc_vs_zq_daily.csv"))
if len(h3_m) >= 5:
    corr_h3, p_h3 = stats.pearsonr(h3_m["poly_jan_bps"], h3_m["zq_adj_jan_bps"])
    print(f"\nJan 2027 FOMC Daily Series (n={len(h3_m)} days):")
    print(f"  Latest: Poly={h3_m['poly_jan_bps'].iloc[-1]:+.2f} bps vs ZQ(raw)={h3_m['zq_jan_feb_bps'].iloc[-1]:+.2f} bps, ZQ(day-adj)={h3_m['zq_adj_jan_bps'].iloc[-1]:+.2f} bps")
    print(f"  Mean Poly={h3_m['poly_jan_bps'].mean():+.2f} bps vs Mean ZQ(day-adj)={h3_m['zq_adj_jan_bps'].mean():+.2f} bps")
    print(f"  Daily Correlation r={corr_h3:.4f} (p={p_h3:.4e})")

# ==============================================================================
# H4: MICROSTRUCTURE LIQUIDITY, SPREADS & NET-OF-SPREAD ARBITRAGE AUDIT
# ==============================================================================
print("\n=== H4: CLOB MICROSTRUCTURE LIQUIDITY & ARBITRAGE AUDIT ===")
all_books = pd.concat([
    poly_c[["event_title", "end_date", "mid_price", "spread", "bid_size", "ask_size", "liquidity", "volume24hr"]].assign(kind="crypto"),
    poly_f[["event_title", "end_date", "mid_price", "spread", "bid_size", "ask_size", "liquidity", "volume24hr"]].assign(kind="fed"),
], ignore_index=True)

t0_ref = deribit_dfs["BTC"]["fetch_dt"].iloc[0]
all_books["T_hours"] = (pd.to_datetime(all_books["end_date"], utc=True) - t0_ref).dt.total_seconds() / 3600.0
all_books = all_books.dropna(subset=["mid_price", "spread"]).copy()
all_books["p_var"] = all_books["mid_price"] * (1.0 - all_books["mid_price"])
all_books["ln_T"] = np.log(np.maximum(all_books["T_hours"], 1.0))
all_books["tob_usd"] = (all_books["bid_size"] + all_books["ask_size"]) * all_books["mid_price"]
all_books["ln_tob"] = np.log(np.maximum(all_books["tob_usd"], 1.0))

res_sp = sm.OLS(all_books["spread"], sm.add_constant(all_books[["p_var", "ln_T"]])).fit(cov_type="HC3")
res_dp = sm.OLS(all_books["ln_tob"], sm.add_constant(all_books[["p_var", "ln_T"]])).fit(cov_type="HC3")
print(f"CLOB Books audited: N={len(all_books)}, mean spread={all_books['spread'].mean()*100:.2f}c, median={all_books['spread'].median()*100:.2f}c")
print(f"Spread ~ p(1-p) + ln(T): beta_pvar={res_sp.params['p_var']:.4f} (p={res_sp.pvalues['p_var']:.4f}), beta_lnT={res_sp.params['ln_T']:.4f} (p={res_sp.pvalues['ln_T']:.4f}), R2={res_sp.rsquared:.4f}")
print(f"ln(ToB USD) ~ p(1-p) + ln(T): beta_pvar={res_dp.params['p_var']:.4f} (p={res_dp.pvalues['p_var']:.4f}), beta_lnT={res_dp.params['ln_T']:.4f} (p={res_dp.pvalues['ln_T']:.4f}), R2={res_dp.rsquared:.4f}")

# Net-of-spread arbitrage audit on H1 crypto contracts:
# How many contracts have |Poly_mid - Deribit_BL| > 0.02, vs how many survive half-spread?
gross_edge = (h1_df["abs_diff_bl"] > 0.02).sum()
net_edge = ((h1_df["abs_diff_bl"] - 0.5 * h1_df["poly_spread"].fillna(0.01)) > 0.02).sum()
# Also check exact actionable bound violations: Poly_ask < Deribit_BL - 0.02 OR Poly_bid > Deribit_BL + 0.02
act_buy = (h1_df["poly_ask"] < h1_df["deribit_bl"] - 0.02).sum()
act_sell = (h1_df["poly_bid"] > h1_df["deribit_bl"] + 0.02).sum()
print(f"Crypto contracts with |Mid - BL| > 2c: {gross_edge}/{len(h1_df)}")
print(f"Surviving Polymarket half-spread (>2c): {net_edge}/{len(h1_df)} (actionable buy={act_buy}, actionable sell={act_sell})")
