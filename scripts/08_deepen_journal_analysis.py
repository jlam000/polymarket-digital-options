"""Journal-grade deepening module for Paper #2 (Polymarket Digital Options).

Generates offline-reproducible tables in data/processed/ covering:
  1. Multi-day pooled CLOB vs. Deribit BL parity & clustered FLB regressions (Dec 18-23)
  2. Full 88-contract out-of-sample settlement audit (Dec 19-22) with Murphy (1973)
     Brier decomposition, Diebold-Mariano (1995) scoring tests, and TTE convergence
  3. Multi-horizon 2027 FOMC curve (Jan, Mar, Apr) vs. CME ZQ futures & Granger causality
  4. Full L2 orderbook capacity & multi-size slippage frontier ($50 to $5,000)
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.stats import norm
from statsmodels.tsa.stattools import grangercausalitytests

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
ARCH_DIR = ROOT / "data" / "archive"
PROC_DIR = ROOT / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)


def parse_deribit_exp_dt(exp_str: str) -> pd.Timestamp:
    return pd.to_datetime(exp_str, format="%d%b%y", utc=True) + pd.Timedelta(hours=8)


def get_smile_iv_and_slope_sub(sub_calls: pd.DataFrame, K: float) -> tuple[float, float, float]:
    sub = sub_calls.dropna(subset=["mark_iv", "underlying_price"]).sort_values("strike")
    strikes = sub["strike"].to_numpy(dtype=float)
    ivs = sub["mark_iv"].to_numpy(dtype=float) / 100.0
    F = float(sub["underlying_price"].median())
    iv_k = float(np.interp(K, strikes, ivs))
    dk = max(K * 0.01, 1.0)
    iv_hi = float(np.interp(K + dk, strikes, ivs))
    iv_lo = float(np.interp(K - dk, strikes, ivs))
    dsigma_dk = (iv_hi - iv_lo) / (2.0 * dk)
    return iv_k, dsigma_dk, F


def call_spread_digital_sub(sub_calls: pd.DataFrame, K: float) -> float:
    sub = sub_calls.dropna(subset=["mark_price", "underlying_price"]).sort_values("strike")
    strikes = sub["strike"].unique()
    if len(strikes) < 2 or K <= strikes[0] or K >= strikes[-1]:
        return np.nan
    idx = int(np.searchsorted(strikes, K))
    k1, k2 = strikes[idx - 1], strikes[idx]
    if k1 == K and idx < len(strikes) - 1:
        k2 = strikes[idx + 1]
    c1 = sub[sub["strike"] == k1].iloc[0]
    c2 = sub[sub["strike"] == k2].iloc[0]
    F = float(c1["underlying_price"])
    dk = float(k2 - k1)
    if dk <= 0:
        return np.nan
    p_mid = (float(c1["mark_price"]) * F - float(c2["mark_price"]) * F) / dk
    return float(np.clip(p_mid, 0.0, 1.0))


def price_contract_bl(opt_day_ccy: pd.DataFrame, t0_dt: pd.Timestamp, end_dt: pd.Timestamp, K: float) -> dict | None:
    calls = opt_day_ccy[opt_day_ccy["opt_type"] == "C"].copy()
    if calls.empty:
        return None
    if "exp_dt" not in calls.columns:
        calls["exp_dt"] = calls["expiry_str"].map(parse_deribit_exp_dt)
    exps = sorted(t for t in pd.DatetimeIndex(calls["exp_dt"].unique()) if t > t0_dt)
    if len(exps) == 0:
        return None

    le = [e for e in exps if e <= end_dt]
    ge = [e for e in exps if e >= end_dt]
    if le and ge:
        exp1, exp2 = le[-1], ge[0]
    elif le:
        exp1 = exp2 = le[-1]
    else:
        exp1 = exp2 = ge[0]

    sub1 = calls[calls["exp_dt"] == exp1]
    sub2 = calls[calls["exp_dt"] == exp2]
    iv1, sl1, F1 = get_smile_iv_and_slope_sub(sub1, K)
    iv2, sl2, F2 = get_smile_iv_and_slope_sub(sub2, K)
    cs1 = call_spread_digital_sub(sub1, K)
    cs2 = call_spread_digital_sub(sub2, K)

    T1 = max((exp1 - t0_dt).total_seconds() / (365.0 * 86400.0), 1e-6)
    T2 = max((exp2 - t0_dt).total_seconds() / (365.0 * 86400.0), 1e-6)
    T_poly = max((end_dt - t0_dt).total_seconds() / (365.0 * 86400.0), 1e-6)

    if exp1 == exp2 or abs(T2 - T1) < 1e-9:
        w = 1.0
        var_poly = (iv1 ** 2) * T_poly
        F_poly = F1
        slope_poly = sl1
        p_cs = cs1
    else:
        w = float(np.clip((T2 - T_poly) / (T2 - T1), 0.0, 1.0))
        var_poly = max(w * (iv1 ** 2 * T1) + (1.0 - w) * (iv2 ** 2 * T2), 1e-10)
        F_poly = w * F1 + (1.0 - w) * F2
        slope_poly = w * sl1 + (1.0 - w) * sl2
        p_cs = (w * cs1 + (1.0 - w) * cs2) if (pd.notna(cs1) and pd.notna(cs2)) else np.nan

    iv_poly = float(np.sqrt(var_poly / T_poly))
    d2 = (np.log(F_poly / K) - 0.5 * (iv_poly ** 2) * T_poly) / (iv_poly * np.sqrt(T_poly))
    p_nd2 = float(norm.cdf(d2))
    p_bl = float(np.clip(p_nd2 - norm.pdf(d2) * np.sqrt(T_poly) * K * slope_poly, 0.0, 1.0))
    return {
        "T_hours": T_poly * 365.0 * 24.0,
        "forward": F_poly,
        "iv_pct": iv_poly * 100.0,
        "deribit_nd2": p_nd2,
        "deribit_bl": p_bl,
        "deribit_cs": p_cs,
    }


def infer_asset(event_title: str) -> str:
    return "BTC" if "bitcoin" in event_title.lower() else "ETH"


def build_pooled_archive_panel() -> pd.DataFrame:
    print("=== [1] MULTI-DAY POOLED ARCHIVE PANEL & CLUSTERED FLB (DEC 18-23) ===")
    rows = []

    # 1a) Dec 18 initial snapshot
    p18 = pd.read_csv(RAW_DIR / "poly_crypto_snapshot.csv")
    d18_btc = pd.read_csv(RAW_DIR / "deribit_btc_options.csv")
    d18_eth = pd.read_csv(RAW_DIR / "deribit_eth_options.csv")
    for df in (d18_btc, d18_eth):
        df["exp_dt"] = df["expiry_str"].map(parse_deribit_exp_dt)
        df["fetch_dt"] = pd.to_datetime(df["fetch_utc"], utc=True)

    for _, r in p18.iterrows():
        ccy = str(r["asset"])
        opt_df = d18_btc if ccy == "BTC" else d18_eth
        t0_dt = opt_df["fetch_dt"].iloc[0]
        end_dt = pd.to_datetime(r["end_date"], utc=True)
        K = float(r["strike"])
        res = price_contract_bl(opt_df, t0_dt, end_dt, K)
        if res is None:
            continue
        two_sided = bool(pd.notna(r["mid_price"]) and pd.notna(r["spread"]))
        p_poly = float(r["mid_price"]) if two_sided else float(r["gamma_yes_price"])
        rows.append({
            "snapshot_date": "2026-12-18",
            "snapshot_utc": str(t0_dt),
            "event_title": r["event_title"],
            "asset": ccy,
            "strike": K,
            "end_date": r["end_date"],
            "token_id_yes": str(r["token_id_yes"]),
            "two_sided": two_sided,
            "poly_bid": r["best_bid"],
            "poly_ask": r["best_ask"],
            "poly_price": p_poly,
            "gamma_yes_price": float(r["gamma_yes_price"]),
            "spread": r["spread"],
            "bid_size": r["bid_size"],
            "ask_size": r["ask_size"],
            "liquidity": r["liquidity"],
            "volume24hr": r["volume24hr"],
            **res,
        })

    # 1b) Archive Dec 20..23 snapshots
    clob_arch = pd.read_csv(ARCH_DIR / "poly_clob_daily.csv")
    opt_arch = pd.read_csv(ARCH_DIR / "deribit_options_daily.csv")
    opt_arch["exp_dt"] = opt_arch["expiry_str"].map(parse_deribit_exp_dt)
    opt_arch["snap_dt"] = pd.to_datetime(opt_arch["snapshot_utc"], utc=True)

    c_arch = clob_arch[clob_arch["kind"] == "crypto"].copy()
    c_arch["asset"] = c_arch["event_title"].map(infer_asset)
    c_arch["end_dt"] = pd.to_datetime(c_arch["end_date"], utc=True)

    for (sdate, ccy), grp in c_arch.groupby(["snapshot_date", "asset"]):
        opt_sub = opt_arch[(opt_arch["snapshot_date"] == sdate) & (opt_arch["currency"] == ccy)]
        if opt_sub.empty:
            continue
        t0_dt = opt_sub["snap_dt"].iloc[0]
        for _, r in grp.iterrows():
            end_dt = r["end_dt"]
            if end_dt <= t0_dt:
                continue
            K = float(r["strike"])
            res = price_contract_bl(opt_sub, t0_dt, end_dt, K)
            if res is None:
                continue
            two_sided = bool(pd.notna(r["mid_price"]) and pd.notna(r["spread"]))
            p_poly = float(r["mid_price"]) if two_sided else float(r["gamma_yes_price"])
            rows.append({
                "snapshot_date": sdate,
                "snapshot_utc": str(r["snapshot_utc"]),
                "event_title": r["event_title"],
                "asset": ccy,
                "strike": K,
                "end_date": r["end_date"],
                "token_id_yes": str(r["token_id_yes"]),
                "two_sided": two_sided,
                "poly_bid": r["best_bid"],
                "poly_ask": r["best_ask"],
                "poly_price": p_poly,
                "gamma_yes_price": float(r["gamma_yes_price"]),
                "spread": r["spread"],
                "bid_size": r["bid_size"],
                "ask_size": r["ask_size"],
                "liquidity": r["liquidity"],
                "volume24hr": r["volume24hr"],
                **res,
            })

    panel = pd.DataFrame(rows)
    panel["diff_bl"] = panel["poly_price"] - panel["deribit_bl"]
    panel["diff_nd2"] = panel["poly_price"] - panel["deribit_nd2"]
    panel["abs_diff_bl"] = panel["diff_bl"].abs()
    panel["abs_diff_nd2"] = panel["diff_nd2"].abs()
    panel["longshot_dev"] = 0.5 - panel["deribit_bl"]
    panel.to_csv(PROC_DIR / "pooled_archive_digital_panel.csv", index=False)

    # Pooled summary & event-clustered regressions
    d_min = str(panel["snapshot_date"].min())[5:]
    d_max = str(panel["snapshot_date"].max())[5:]
    flb_rows = []
    for sample_name, sub in [
        (f"All Archive Contracts ({d_min} to {d_max})", panel),
        ("Two-Sided CLOB Books Only", panel[panel["two_sided"]].copy()),
    ]:
        fe = pd.get_dummies(sub["snapshot_date"], drop_first=True, dtype=float)
        X = sm.add_constant(pd.concat([sub[["longshot_dev"]], fe], axis=1))
        m_cl = sm.OLS(sub["diff_bl"], X).fit(
            cov_type="cluster", cov_kwds={"groups": sub["event_title"]}
        )
        m_hc = sm.OLS(sub["diff_bl"], X).fit(cov_type="HC3")
        cs_sub = sub[["deribit_bl", "deribit_cs"]].dropna()
        cs_corr = float(cs_sub.corr().iloc[0, 1]) if len(cs_sub) > 5 else np.nan
        flb_rows.append({
            "sample": sample_name,
            "n_obs": len(sub),
            "n_events": sub["event_title"].nunique(),
            "n_days": sub["snapshot_date"].nunique(),
            "mean_diff_bl_pct": sub["diff_bl"].mean() * 100.0,
            "mae_bl_pct": sub["abs_diff_bl"].mean() * 100.0,
            "mae_nd2_pct": sub["abs_diff_nd2"].mean() * 100.0,
            "bl_vs_cs_corr": cs_corr,
            "flb_beta_fe": float(m_cl.params["longshot_dev"]),
            "flb_se_cluster": float(m_cl.bse["longshot_dev"]),
            "flb_t_cluster": float(m_cl.tvalues["longshot_dev"]),
            "flb_p_cluster": float(m_cl.pvalues["longshot_dev"]),
            "flb_t_hc3": float(m_hc.tvalues["longshot_dev"]),
            "flb_r2": float(m_cl.rsquared),
        })

    # Regime breakdown on pooled all-contracts
    for rname, mask in [
        ("Regime: Longshots (P_BL < 0.15)", panel["deribit_bl"] < 0.15),
        ("Regime: Body (0.15 <= P_BL <= 0.85)", (panel["deribit_bl"] >= 0.15) & (panel["deribit_bl"] <= 0.85)),
        ("Regime: Favorites (P_BL > 0.85)", panel["deribit_bl"] > 0.85),
    ]:
        s = panel[mask]
        t_val, p_val = stats.ttest_1samp(s["diff_bl"], 0.0)
        flb_rows.append({
            "sample": rname,
            "n_obs": len(s),
            "n_events": s["event_title"].nunique(),
            "n_days": s["snapshot_date"].nunique(),
            "mean_diff_bl_pct": s["diff_bl"].mean() * 100.0,
            "mae_bl_pct": s["abs_diff_bl"].mean() * 100.0,
            "mae_nd2_pct": s["abs_diff_nd2"].mean() * 100.0,
            "bl_vs_cs_corr": np.nan,
            "flb_beta_fe": np.nan,
            "flb_se_cluster": s["diff_bl"].sem() * 100.0,
            "flb_t_cluster": float(t_val),
            "flb_p_cluster": float(p_val),
            "flb_t_hc3": np.nan,
            "flb_r2": np.nan,
        })

    # Pooled H4 regression across all two-sided CLOB books (crypto + fed across Dec 18..23)
    f18 = pd.read_csv(RAW_DIR / "poly_fed_snapshot.csv")
    t0_18 = d18_btc["fetch_dt"].iloc[0]
    f18["T_hours"] = (pd.to_datetime(f18["end_date"], utc=True) - t0_18).dt.total_seconds() / 3600.0
    f18["snapshot_date"] = "2026-12-18"
    f18["kind"] = "fed"
    f_arch = clob_arch[clob_arch["kind"] == "fed"].copy()
    f_arch["T_hours"] = (pd.to_datetime(f_arch["end_date"], utc=True) - pd.to_datetime(f_arch["snapshot_utc"], utc=True)).dt.total_seconds() / 3600.0
    c_two = panel[panel["two_sided"]][["snapshot_date", "event_title", "poly_price", "spread", "bid_size", "ask_size", "T_hours"]].rename(columns={"poly_price": "mid_price"})
    c_two["kind"] = "crypto"
    f_two_18 = f18.dropna(subset=["mid_price", "spread"])[["snapshot_date", "event_title", "mid_price", "spread", "bid_size", "ask_size", "T_hours", "kind"]]
    f_two_ar = f_arch.dropna(subset=["mid_price", "spread"])[["snapshot_date", "event_title", "mid_price", "spread", "bid_size", "ask_size", "T_hours", "kind"]]
    all_two = pd.concat([c_two, f_two_18, f_two_ar], ignore_index=True)
    all_two["p_var"] = all_two["mid_price"] * (1.0 - all_two["mid_price"])
    all_two["ln_T"] = np.log(np.maximum(all_two["T_hours"], 1.0))
    all_two["tob_usd"] = (all_two["bid_size"] + all_two["ask_size"]) * all_two["mid_price"]
    all_two["ln_tob"] = np.log(np.maximum(all_two["tob_usd"], 1.0))
    all_two["is_fed"] = (all_two["kind"] == "fed").astype(float)
    r_sp = sm.OLS(all_two["spread"], sm.add_constant(all_two[["p_var", "ln_T", "is_fed"]])).fit(cov_type="HC3")
    r_dp = sm.OLS(all_two["ln_tob"], sm.add_constant(all_two[["p_var", "ln_T", "is_fed"]])).fit(cov_type="HC3")
    print(f"Pooled CLOB two-sided books N={len(all_two)}: spread~p(1-p)+lnT+Fed -> beta_pvar={r_sp.params['p_var']:.4f} (p={r_sp.pvalues['p_var']:.4f}), ln_tob beta_pvar={r_dp.params['p_var']:.4f} (p={r_dp.pvalues['p_var']:.4f})")

    flb_df = pd.DataFrame(flb_rows)
    flb_df.to_csv(PROC_DIR / "table_pooled_flb.csv", index=False)
    print(flb_df.to_string(index=False))
    return panel


def murphy_decomposition(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> dict:
    """Exact Murphy (1973) Brier decomposition: BS = REL - RES + UNC."""
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    N = len(y)
    y_bar = float(np.mean(y))
    unc = y_bar * (1.0 - y_bar)
    bs = float(np.mean((p - y) ** 2))

    # Assign quantile/uniform decile bins on [0, 1] and use bin-mean forecast f_k so REL - RES + UNC == BS on binned p
    # Exact Murphy algebraic identity holds when forecasts take discrete values f_k; we evaluate exact decile-grouped Murphy
    # and report raw Brier alongside grouped REL/RES. Even cleaner: equal-width 10 bins with bin centroid f_k = mean(p_k).
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bin_idx = np.clip(np.digitize(p, edges, right=True) - 1, 0, n_bins - 1)
    rel, res = 0.0, 0.0
    p_binned = np.empty_like(p)
    for k in range(n_bins):
        mask = bin_idx == k
        nk = int(mask.sum())
        if nk == 0:
            continue
        fk = float(np.mean(p[mask]))
        ok = float(np.mean(y[mask]))
        p_binned[mask] = fk
        rel += (nk / N) * ((fk - ok) ** 2)
        res += (nk / N) * ((ok - y_bar) ** 2)
    bs_binned = float(np.mean((p_binned - y) ** 2))
    bss = 1.0 - (bs / unc) if unc > 0 else np.nan
    return {
        "brier": bs,
        "brier_binned": bs_binned,
        "reliability": rel,
        "resolution": res,
        "uncertainty": unc,
        "brier_skill_score": bss,
    }


def diebold_mariano(l1: np.ndarray, l2: np.ndarray) -> tuple[float, float, float]:
    """Two-sided Diebold-Mariano (1995) test with small-sample HLN adjustment."""
    d = np.asarray(l1, dtype=float) - np.asarray(l2, dtype=float)
    n = len(d)
    dbar = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 0:
        return dbar, 0.0, 1.0
    dm_stat = dbar / np.sqrt(var_d / n)
    # Harvey-Leybourne-Newbold (h=1) matches t_{n-1}
    pval = float(2.0 * stats.t.sf(abs(dm_stat), df=n - 1))
    return dbar, float(dm_stat), pval


def build_settled_88_and_tte(panel: pd.DataFrame) -> None:
    print("\n=== [2] FULL 88-CONTRACT SETTLEMENT AUDIT, MURPHY (1973), DM TESTS & TTE ===")
    stl = pd.read_csv(ARCH_DIR / "poly_settlements.csv")
    stl["token_id_yes"] = stl["token_id_yes"].astype(str)
    panel = panel.copy()
    panel["token_id_yes"] = panel["token_id_yes"].astype(str)

    # For each settled token across Dec 19, 20, 21, 22 (N=88), select latest strictly pre-expiry observation
    panel_s = pd.merge(
        stl[["event_title", "strike", "end_date", "token_id_yes", "settled_yes_price"]],
        panel,
        on=["token_id_yes", "event_title", "strike", "end_date"],
        how="inner",
    )
    panel_s["snap_dt"] = pd.to_datetime(panel_s["snapshot_utc"], format="ISO8601", utc=True)
    panel_s["end_dt"] = pd.to_datetime(panel_s["end_date"], utc=True)
    panel_s = panel_s[panel_s["snap_dt"] < panel_s["end_dt"]].sort_values("snap_dt")
    audit = panel_s.groupby("token_id_yes", as_index=False).last()
    audit["y"] = audit["settled_yes_price"].astype(float)

    eps = 1e-4
    for col, tag in [("deribit_bl", "bl"), ("poly_price", "poly"), ("deribit_nd2", "nd2")]:
        p = np.clip(audit[col].to_numpy(dtype=float), eps, 1.0 - eps)
        y = audit["y"].to_numpy(dtype=float)
        audit[f"bs_{tag}"] = (p - y) ** 2
        audit[f"ll_{tag}"] = -(y * np.log(p) + (1.0 - y) * np.log(1.0 - p))

    audit.to_csv(PROC_DIR / "settled_88_audit.csv", index=False)

    n_tot = len(audit)
    n_ev = audit["event_title"].nunique()
    n_btc = int((audit["asset"] == "BTC").sum())
    n_eth = int((audit["asset"] == "ETH").sum())
    s_min = str(pd.to_datetime(audit["end_date"], utc=True).min())[:10][5:]
    s_max = str(pd.to_datetime(audit["end_date"], utc=True).max())[:10][5:]

    murphy_rows = []
    for cohort_name, sub in [
        (f"All {n_tot} Settled ({s_min} to {s_max}, {n_ev} Events)", audit),
        (f"BTC {n_btc} Settled ({s_min} to {s_max})", audit[audit["asset"] == "BTC"]),
        (f"ETH {n_eth} Settled ({s_min} to {s_max})", audit[audit["asset"] == "ETH"]),
        (f"Two-Sided Only ({s_min} to {s_max})", audit[audit["two_sided"]]),
    ]:
        y = sub["y"].to_numpy(dtype=float)
        for col, mname in [("deribit_bl", "Deribit Skew BL"), ("poly_price", "Polymarket CLOB"), ("deribit_nd2", "Deribit Flat N(d2)")]:
            p = np.clip(sub[col].to_numpy(dtype=float), eps, 1.0 - eps)
            m = murphy_decomposition(y, p)
            ll = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
            murphy_rows.append({
                "cohort": cohort_name,
                "model": mname,
                "n_obs": len(sub),
                "mean_tte_h": float(sub["T_hours"].mean()),
                "logloss": ll,
                **m,
            })

    # Diebold-Mariano pairwise tests on All Settled and Two-Sided
    dm_rows = []
    for cname, sub in [("All_Settled", audit), ("Two_Sided", audit[audit["two_sided"]])]:
        for loss_type, c1, c2, lbl in [
            ("Log-Loss", "ll_bl", "ll_poly", "BL minus Polymarket"),
            ("Log-Loss", "ll_bl", "ll_nd2", "BL minus Flat N(d2)"),
            ("Log-Loss", "ll_poly", "ll_nd2", "Polymarket minus Flat N(d2)"),
            ("Brier", "bs_bl", "bs_poly", "BL minus Polymarket"),
            ("Brier", "bs_bl", "bs_nd2", "BL minus Flat N(d2)"),
            ("Brier", "bs_poly", "bs_nd2", "Polymarket minus Flat N(d2)"),
        ]:
            dbar, dm_t, dm_p = diebold_mariano(sub[c1].values, sub[c2].values)
            dm_rows.append({
                "cohort": cname,
                "loss": loss_type,
                "comparison": lbl,
                "n_obs": len(sub),
                "mean_diff": dbar,
                "dm_t_stat": dm_t,
                "dm_p_val": dm_p,
            })

    murphy_df = pd.DataFrame(murphy_rows)
    dm_df = pd.DataFrame(dm_rows)
    murphy_df.to_csv(PROC_DIR / "table_murphy_dm.csv", index=False)
    dm_df.to_csv(PROC_DIR / "table_dm_pairwise.csv", index=False)
    print(f"Settled Audit Matched N={len(audit)} across {audit['event_title'].nunique()} events.")
    print(murphy_df[["cohort", "model", "n_obs", "brier", "reliability", "resolution", "uncertainty", "logloss", "brier_skill_score"]].to_string(index=False))
    print("\nDiebold-Mariano Pairwise Tests (negative mean_diff favors first model):")
    print(dm_df.to_string(index=False))

    # TTE Convergence using Dec 18 hourly history + Deribit 1h spot
    ph = pd.read_csv(RAW_DIR / "poly_price_history.csv")
    ph_c = ph[ph["kind"] == "crypto"].copy()
    ph_c["dt"] = pd.to_datetime(ph_c["timestamp"], unit="s", utc=True).dt.floor("h")
    ph_1h = ph_c.groupby(["event_title", "asset", "strike", "end_date", "dt"])["price"].last().reset_index()

    kl_btc = pd.read_csv(RAW_DIR / "deribit_btc_klines_1h.csv")
    kl_btc["dt"] = pd.to_datetime(kl_btc["timestamp"], utc=True).dt.floor("h")
    kl_eth = pd.read_csv(RAW_DIR / "deribit_eth_klines_1h.csv")
    kl_eth["dt"] = pd.to_datetime(kl_eth["timestamp"], utc=True).dt.floor("h")
    kl_all = pd.concat([kl_btc.assign(asset="BTC"), kl_eth.assign(asset="ETH")], ignore_index=True)

    iv_ref = panel[panel["snapshot_date"] == "2026-12-18"][["event_title", "strike", "iv_pct"]].drop_duplicates()
    tte_df = pd.merge(ph_1h, kl_all[["asset", "dt", "close"]], on=["asset", "dt"])
    tte_df = pd.merge(tte_df, iv_ref, on=["event_title", "strike"])
    tte_df["end_dt"] = pd.to_datetime(tte_df["end_date"], utc=True)
    tte_df["tte_h"] = (tte_df["end_dt"] - tte_df["dt"]).dt.total_seconds() / 3600.0
    tte_df = tte_df[tte_df["tte_h"] > 0.5].copy()
    T_arr = tte_df["tte_h"].values / (365.0 * 24.0)
    sig_arr = tte_df["iv_pct"].values / 100.0
    d2_arr = (np.log(tte_df["close"].values / tte_df["strike"].values) - 0.5 * (sig_arr ** 2) * T_arr) / (sig_arr * np.sqrt(T_arr))
    tte_df["p_spot_implied"] = norm.cdf(d2_arr)
    tte_df["diff"] = tte_df["price"] - tte_df["p_spot_implied"]
    tte_df["abs_diff"] = tte_df["diff"].abs()
    tte_df["longshot_dev"] = 0.5 - tte_df["p_spot_implied"]

    bins = [(0, 24, "0-24h"), (24, 48, "24-48h"), (48, 72, "48-72h"), (72, 120, "72-120h"), (120, 200, ">120h")]
    tte_rows = []
    for lo, hi, lbl in bins:
        sub = tte_df[(tte_df["tte_h"] >= lo) & (tte_df["tte_h"] < hi)]
        if len(sub) < 20:
            continue
        tte_rows.append({
            "source": "1h Spot-Implied Panel",
            "tte_bucket": lbl,
            "n_obs": len(sub),
            "mae_pct": float(sub["abs_diff"].mean() * 100.0),
            "rmse_pct": float(np.sqrt(np.mean(sub["diff"] ** 2)) * 100.0),
            "flb_beta_bl": np.nan,
            "flb_t_bl": np.nan,
            "flb_p_bl": np.nan,
        })
    for lo, hi, lbl in [(0, 24, "0-24h"), (24, 72, "24-72h"), (72, 200, ">72h")]:
        sub_p = panel[(panel["T_hours"] >= lo) & (panel["T_hours"] < hi)]
        if len(sub_p) < 10:
            continue
        reg_p = sm.OLS(sub_p["diff_bl"], sm.add_constant(sub_p["longshot_dev"])).fit(
            cov_type="cluster", cov_kwds={"groups": sub_p["event_title"]}
        )
        tte_rows.append({
            "source": "Pooled BL Archive",
            "tte_bucket": lbl,
            "n_obs": len(sub_p),
            "mae_pct": float(sub_p["abs_diff_bl"].mean() * 100.0),
            "rmse_pct": float(np.sqrt(np.mean(sub_p["diff_bl"] ** 2)) * 100.0),
            "flb_beta_bl": float(reg_p.params["longshot_dev"]),
            "flb_t_bl": float(reg_p.tvalues["longshot_dev"]),
            "flb_p_bl": float(reg_p.pvalues["longshot_dev"]),
        })
    tte_res = pd.DataFrame(tte_rows)
    tte_res.to_csv(PROC_DIR / "table_tte_convergence.csv", index=False)
    print("\nTTE Convergence Table (Hourly Spot-Implied + Pooled Skew BL):")
    print(tte_res.to_string(index=False))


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


def build_fomc_curve_granger() -> None:
    print("\n=== [3] MULTI-HORIZON 2027 FOMC CURVE (JAN, MAR, APR) vs CME ZQ & GRANGER ===")
    ph = pd.read_csv(RAW_DIR / "poly_price_history.csv")
    ph_f = ph[ph["kind"] == "fed"].copy()
    ph_f["bps"] = ph_f["question"].apply(map_bps)
    ph_f["date"] = pd.to_datetime(ph_f["timestamp"], unit="s", utc=True).dt.floor("D")

    poly_daily = {}
    for mtg in ["January", "March", "April"]:
        piv = ph_f[ph_f["event_title"].str.contains(mtg)].groupby(["date", "bps"])["price"].last().unstack()
        piv["sum_p"] = piv.sum(axis=1)
        poly_daily[mtg] = sum(piv[c] / piv["sum_p"] * c for c in piv.columns if isinstance(c, (int, float)))
    poly_df = pd.DataFrame(poly_daily).dropna()
    poly_df["cum_jan_mar_bps"] = poly_df["January"] + poly_df["March"]
    poly_df["cum_jan_mar_apr_bps"] = poly_df["January"] + poly_df["March"] + poly_df["April"]

    zq = pd.read_csv(RAW_DIR / "cme_zq_futures_1d.csv")
    zq["date"] = pd.to_datetime(zq["timestamp"], utc=True).dt.floor("D")
    zq_piv = zq.pivot(index="date", columns="symbol", values="implied_rate_pct").dropna()
    # ZQG27 (Feb) - ZQF27 (Jan): captures Jan 27 FOMC jump (5/31 post-FOMC days in Jan -> 31/26 scale)
    zq_piv["zq_jan_step_bps"] = (zq_piv["ZQG27.CBT"] - zq_piv["ZQF27.CBT"]) * 100.0 * (31.0 / 26.0)
    # ZQJ27 (Apr, 27/30 pre-Apr FOMC) - ZQG27 (Feb): clean Mar 17 FOMC step jump
    zq_piv["zq_mar_step_bps"] = (zq_piv["ZQJ27.CBT"] - zq_piv["ZQG27.CBT"]) * 100.0
    # Cumulative path by Apr (post-Mar, pre-Apr): ZQJ27 - ZQF27_pre_effr_proxy -> ZQJ27 - (ZQF27 - (5/31)*zq_jan_step_bps)
    zq_piv["zq_cum_jan_mar_bps"] = (zq_piv["ZQJ27.CBT"] - zq_piv["ZQF27.CBT"]) * 100.0 + (5.0 / 31.0) * zq_piv["zq_jan_step_bps"]
    # Also test ZQJ27 level vs ZQF27 level
    zq_piv["zq_apr_level_pct"] = zq_piv["ZQJ27.CBT"]

    m = pd.merge(poly_df, zq_piv, left_index=True, right_index=True).dropna()
    m.to_csv(PROC_DIR / "fomc_multimeeting_vs_zq.csv")

    fomc_rows = []
    pairs = [
        ("January 2027 Single-Meeting Step (vs ZQG27-ZQF27 adj)", "January", "zq_jan_step_bps"),
        ("March 2027 Single-Meeting Step (vs ZQJ27-ZQG27)", "March", "zq_mar_step_bps"),
        ("Cumulative Jan+Mar Path (vs ZQJ27-ZQF27 path)", "cum_jan_mar_bps", "zq_cum_jan_mar_bps"),
        ("April 2027 Step vs ZQJ27 Rate Level", "April", "zq_apr_level_pct"),
    ]
    for label, pcol, zcol in pairs:
        s = m[[pcol, zcol]].dropna()
        r, pr = stats.pearsonr(s[pcol], s[zcol])
        ols = sm.OLS(s[pcol], sm.add_constant(s[zcol])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
        # First-difference Granger causality (lag 1 & lag 2)
        ds = s.diff().dropna()
        gc_a = grangercausalitytests(ds[[pcol, zcol]], maxlag=2)
        gc_b = grangercausalitytests(ds[[zcol, pcol]], maxlag=2)
        p_zq2p_1 = float(gc_a[1][0]["ssr_ftest"][1])
        p_p2zq_1 = float(gc_b[1][0]["ssr_ftest"][1])
        p_zq2p_2 = float(gc_a[2][0]["ssr_ftest"][1])
        p_p2zq_2 = float(gc_b[2][0]["ssr_ftest"][1])
        fomc_rows.append({
            "horizon": label,
            "n_days": len(s),
            "poly_mean_bps": float(s[pcol].mean()),
            "zq_mean": float(s[zcol].mean()),
            "corr_r": float(r),
            "corr_p": float(pr),
            "ols_r2": float(ols.rsquared),
            "granger_zq_to_poly_l1_p": p_zq2p_1,
            "granger_poly_to_zq_l1_p": p_p2zq_1,
            "granger_zq_to_poly_l2_p": p_zq2p_2,
            "granger_poly_to_zq_l2_p": p_p2zq_2,
        })

    fomc_df = pd.DataFrame(fomc_rows)
    fomc_df.to_csv(PROC_DIR / "table_fomc_curve_granger.csv", index=False)
    print(fomc_df.to_string(index=False))


def build_clob_capacity(panel: pd.DataFrame) -> None:
    print("\n=== [4] FULL L2 CLOB DEPTH & MULTI-SIZE SLIPPAGE CAPACITY FRONTIER ===")
    l2 = pd.read_csv(RAW_DIR / "poly_l2_depth_levels.csv")

    cap_rows = []
    for kind in ["crypto", "fed"]:
        sub = l2[l2["kind"] == kind]
        for sz in [50, 250, 1000, 5000]:
            col = f"slip_{sz}_mid_c"
            fillable = sub[col].dropna()
            cap_rows.append({
                "kind": kind,
                "order_usd": sz,
                "n_total_books": len(sub),
                "n_fillable_two_sided": len(fillable),
                "pct_fillable": 100.0 * len(fillable) / len(sub),
                "mean_spread_c": float(sub["spread_cents"].mean()),
                "median_tob_usd": float(sub["tob_usd"].median()),
                "median_5c_usd": float(sub["within_5c_usd"].median()),
                "mean_5c_usd": float(sub["within_5c_usd"].mean()),
                "mean_slippage_c": float(fillable.mean()),
                "median_slippage_c": float(fillable.median()),
                "p90_slippage_c": float(fillable.quantile(0.90)) if len(fillable) > 0 else np.nan,
            })

    cap_df = pd.DataFrame(cap_rows)
    cap_df.to_csv(PROC_DIR / "table_clob_capacity.csv", index=False)
    print(cap_df.to_string(index=False))

    # Match latest snapshot (Dec 23) BL mispricing against actual L2 fill slippage on Dec 23 contracts
    dec23 = panel[panel["snapshot_date"] == "2026-12-23"].copy()
    m23 = pd.merge(dec23, l2[l2["kind"] == "crypto"], on=["event_title", "strike"], how="inner")
    if not m23.empty:
        print(f"\nDec 23 Live Arbitrage Survival vs Real L2 Sweep (N={len(m23)} contracts):")
        gross_2c = int((m23["abs_diff_bl"] > 0.02).sum())
        print(f"  Gross |Mid - BL| > 2.0c: {gross_2c}/{len(m23)}")
        for sz in [50, 250, 1000, 5000]:
            slip_p = m23[f"slip_{sz}_mid_c"] / 100.0
            surv = int(((m23["abs_diff_bl"] - slip_p) > 0.02).fillna(False).sum())
            print(f"  Net |Mid - BL| - L2_slip(${sz}) > 2.0c: {surv}/{len(m23)}")


def main() -> None:
    panel = build_pooled_archive_panel()
    build_settled_88_and_tte(panel)
    build_fomc_curve_granger()
    build_clob_capacity(panel)
    print("\n[OK] All 4 Paper #2 deepened journal tables saved cleanly to data/processed/.")


if __name__ == "__main__":
    main()
