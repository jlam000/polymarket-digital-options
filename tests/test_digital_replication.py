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
