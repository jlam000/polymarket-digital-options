from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


def test_crypto_digital_replication_bounds():
    df = pd.read_csv(PROC / "crypto_digital_comparison.csv")
    assert len(df) == 55
    assert set(df["asset"]) == {"BTC", "ETH"}
    assert (df["deribit_bl"] >= 0.0).all() and (df["deribit_bl"] <= 1.0).all()
    assert (df["poly_mid"] >= 0.0).all() and (df["poly_mid"] <= 1.0).all()
    # Verify 9-hour expiry offset interpolation keeps T_hours strictly positive
    assert (df["T_hours"] > 10.0).all()
    # Skew-adjusted BL must outperform naive N(d2) in MAE
    assert df["abs_diff_bl"].mean() < df["diff_nd2"].abs().mean()


def test_fomc_negrisk_sum_to_one():
    fed = pd.read_csv(RAW / "poly_fed_snapshot.csv")
    for _, grp in fed.groupby("event_title"):
        s_mid = grp["mid_price"].sum()
        s_bid = grp["best_bid"].sum()
        s_ask = grp["best_ask"].sum()
        assert 0.99 < s_mid < 1.01
        assert s_bid < 1.0 < s_ask


def test_intraday_leadlag_coverage():
    h2 = pd.read_csv(PROC / "intraday_leadlag.csv")
    assert len(h2) == 15
    assert (h2["n_hours"] >= 24).all()
    assert (h2["ecm_lambda"] < 0).all()


def test_dec19_realized_settlement_audit():
    df = pd.read_csv(PROC / "dec19_settlement_audit.csv")
    assert len(df) == 22
    assert df["realized_y"].notna().all()
    eps = 1e-6
    y = df["realized_y"].values
    p_bl = np.clip(df["deribit_bl"].values, eps, 1.0 - eps)
    p_nd2 = np.clip(df["deribit_nd2"].values, eps, 1.0 - eps)
    ll_bl = -np.mean(y * np.log(p_bl) + (1.0 - y) * np.log(1.0 - p_bl))
    ll_nd2 = -np.mean(y * np.log(p_nd2) + (1.0 - y) * np.log(1.0 - p_nd2))
    assert ll_bl < ll_nd2


def test_multiday_settlement_audit_all_55():
    df = pd.read_csv(PROC / "multiday_settlement_audit.csv")
    assert len(df) == 55
    assert df["realized_y"].notna().all()
    scores = pd.read_csv(PROC / "multiday_settlement_scores.csv")
    pooled = scores[scores["cohort"].str.contains("All Pooled")]
    bl_ll = float(pooled[pooled["model"].str.contains("BL")]["logloss"].iloc[0])
    poly_ll = float(pooled[pooled["model"].str.contains("Polymarket")]["logloss"].iloc[0])
    nd2_ll = float(pooled[pooled["model"].str.contains("Naive")]["logloss"].iloc[0])
    assert bl_ll < poly_ll < nd2_ll


def test_pooled_archive_flb_and_corr():
    df = pd.read_csv(PROC / "table_pooled_flb.csv")
    row = df[df["sample"].str.contains("All Archive")].iloc[0]
    assert int(row["n_obs"]) >= 450
    assert float(row["mae_bl_pct"]) < float(row["mae_nd2_pct"])
    assert float(row["bl_vs_cs_corr"]) > 0.99
    assert float(row["flb_beta_fe"]) > 0.01 and float(row["flb_t_cluster"]) > 10.0


def test_settled_murphy_dm_and_fomc():
    m = pd.read_csv(PROC / "table_murphy_dm.csv")
    all_s = m[m["cohort"].str.contains("All ") & m["cohort"].str.contains("Settled")]
    assert int(all_s["n_obs"].iloc[0]) >= 132
    bl_ll = float(all_s[all_s["model"].str.contains("BL")]["logloss"].iloc[0])
    poly_ll = float(all_s[all_s["model"].str.contains("Polymarket")]["logloss"].iloc[0])
    assert bl_ll < poly_ll

    dm = pd.read_csv(PROC / "table_dm_pairwise.csv")
    dm_ll = dm[(dm["cohort"] == "All_Settled") & (dm["loss"] == "Log-Loss") & (dm["comparison"] == "BL minus Polymarket")].iloc[0]
    assert float(dm_ll["dm_t_stat"]) < -2.5 and float(dm_ll["dm_p_val"]) < 0.01

    fomc = pd.read_csv(PROC / "table_fomc_curve_granger.csv")
    assert len(fomc) == 4
    assert float(fomc.iloc[0]["corr_r"]) > 0.90
    assert float(fomc.iloc[2]["corr_r"]) > 0.80


def test_mincer_zarnowitz_and_settlement_arb():
    mz = pd.read_csv(PROC / "table_mincer_zarnowitz_calibration.csv")
    sub = mz[mz["cohort"].str.startswith("All Settled")]
    bl_p = float(sub[sub["model"] == "Deribit Skew BL"]["wald_p_h0"].iloc[0])
    poly_p = float(sub[sub["model"] == "Polymarket CLOB"]["wald_p_h0"].iloc[0])
    assert bl_p > 0.10, f"Deribit Skew BL should pass MZ calibration, got p={bl_p}"
    assert poly_p < 0.05, f"Polymarket CLOB should reject MZ calibration due to FLB, got p={poly_p}"

    arb = pd.read_csv(PROC / "table_settlement_arb_pnl.csv")
    ex1 = arb[(arb["execution_mode"].str.startswith("Executable")) & (arb["edge_threshold_c"] == 1.0)].iloc[0]
    assert int(ex1["n_trades"]) >= 20
    assert float(ex1["mean_realized_pnl_c"]) > 0.0


def test_clob_l2_capacity_monotone():
    cap = pd.read_csv(PROC / "table_clob_capacity.csv")
    cr = cap[cap["kind"] == "crypto"].sort_values("order_usd")
    assert list(cr["order_usd"]) == [50, 250, 1000, 5000]
    assert cr["mean_slippage_c"].is_monotonic_increasing
    assert cr["pct_fillable"].is_monotonic_decreasing

