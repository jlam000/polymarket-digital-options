"""
Paper #2 Deepening Module (Dec 25, 2026 Refresh):
09_calibration_mz_and_settlement_pnl.py

Extends the expanded 132-contract settled archive (Dec 19-24, 12 events) with:
  1. Mincer-Zarnowitz Calibration Regressions (Y_i = a + b * P_hat_i + e_i,
     joint Wald test H0: a=0, b=1) for Deribit Skew BL, Polymarket CLOB, and
     Deribit Flat N(d2).
  2. Strictly Causal Out-of-Sample Realized Settlement Arbitrage P&L Audit:
     Executable crossing of live pre-expiry Polymarket best bid/ask against
     contemporaneous Deribit Skew BL across edge thresholds tau in {0.0, 0.5, 1.0, 2.0}c.
  3. Publication-grade 300-DPI Figure 7 (figures/fig7_settled_calibration_and_arb.png
     and paper/arxiv/figures/fig7_settled_calibration_and_arb.png).
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
ARX = ROOT / "paper" / "arxiv" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
ARX.mkdir(parents=True, exist_ok=True)


def run_mincer_zarnowitz(audit: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cname, sub in [
        (f"All Settled (N={len(audit)})", audit),
        (f"Two-Sided CLOB (N={int(audit['two_sided'].sum())})", audit[audit["two_sided"]]),
        (f"BTC Settled (N={int((audit['asset']=='BTC').sum())})", audit[audit["asset"] == "BTC"]),
        (f"ETH Settled (N={int((audit['asset']=='ETH').sum())})", audit[audit["asset"] == "ETH"]),
    ]:
        y = sub["y"].to_numpy(dtype=float)
        for col, mname in [
            ("deribit_bl", "Deribit Skew BL"),
            ("poly_price", "Polymarket CLOB"),
            ("deribit_nd2", "Deribit Flat N(d2)"),
        ]:
            p = sub[col].to_numpy(dtype=float)
            X = sm.add_constant(p)
            mod = sm.OLS(y, X).fit(cov_type="HC3")
            a, b = float(mod.params[0]), float(mod.params[1])
            se_a, se_b = float(mod.bse[0]), float(mod.bse[1])
            # Joint Wald test H0: a = 0, b = 1
            R = np.eye(2)
            q = np.array([0.0, 1.0])
            wt = mod.wald_test((R, q), scalar=True)
            rows.append(
                {
                    "cohort": cname,
                    "model": mname,
                    "n_obs": len(sub),
                    "alpha": round(a, 4),
                    "se_alpha": round(se_a, 4),
                    "beta": round(b, 4),
                    "se_beta": round(se_b, 4),
                    "t_beta_ne_1": round((b - 1.0) / se_b, 2) if se_b > 0 else np.nan,
                    "r2": round(float(mod.rsquared), 4),
                    "wald_stat_h0": round(float(wt.statistic), 3),
                    "wald_p_h0": round(float(wt.pvalue), 4),
                }
            )
    mz = pd.DataFrame(rows)
    mz.to_csv(PROC / "table_mincer_zarnowitz_calibration.csv", index=False)
    return mz


def run_settlement_arb_pnl(audit: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Strictly executable trades on two-sided live books with real poly_bid & poly_ask!
    ts = audit[audit["two_sided"] & audit["poly_bid"].notna() & audit["poly_ask"].notna()].copy()
    ts = ts.sort_values(["end_date", "asset", "strike"]).reset_index(drop=True)

    # Edge to buy YES at ask: BL - ask; edge to buy NO (sell YES at bid): bid - BL
    ts["edge_buy_yes"] = ts["deribit_bl"] - ts["poly_ask"]
    ts["edge_sell_yes"] = ts["poly_bid"] - ts["deribit_bl"]
    ts["best_exec_edge_c"] = np.maximum(ts["edge_buy_yes"], ts["edge_sell_yes"]) * 100.0

    # Also evaluate mid-price theoretical edge (zero spread crossing benchmark)
    rows = []
    trade_log_best = pd.DataFrame()
    for mode, label in [("executable_bidask", "Executable (Cross Live Bid/Ask)"), ("mid_frictionless", "Frictionless Mid-Price Benchmark")]:
        for tau_c in [0.0, 0.5, 1.0, 2.0]:
            tau = tau_c / 100.0
            pnls = []
            caps = []
            edges = []
            sides = []
            dts = []
            for _, r in ts.iterrows():
                y = float(r["y"])
                bl = float(r["deribit_bl"])
                if mode == "executable_bidask":
                    ask = float(r["poly_ask"])
                    bid = float(r["poly_bid"])
                    e_buy = bl - ask
                    e_sell = bid - bl
                    if e_buy >= e_sell and e_buy > tau and 0.0 < ask < 1.0:
                        # Buy 1 YES at ask -> payoff y - ask, capital = ask
                        pnls.append(y - ask)
                        caps.append(ask)
                        edges.append(e_buy * 100.0)
                        sides.append("BUY_YES")
                        dts.append(r["end_date"])
                    elif e_sell > e_buy and e_sell > tau and 0.0 < bid < 1.0:
                        # Sell 1 YES at bid (Buy 1 NO at 1-bid) -> payoff bid - y, capital = 1 - bid
                        pnls.append(bid - y)
                        caps.append(1.0 - bid)
                        edges.append(e_sell * 100.0)
                        sides.append("BUY_NO")
                        dts.append(r["end_date"])
                else:
                    mid = float(r["poly_price"])
                    diff = bl - mid
                    if abs(diff) > tau and 0.0 < mid < 1.0:
                        if diff > 0:
                            pnls.append(y - mid)
                            caps.append(mid)
                            edges.append(diff * 100.0)
                            sides.append("BUY_YES")
                        else:
                            pnls.append(mid - y)
                            caps.append(1.0 - mid)
                            edges.append(-diff * 100.0)
                            sides.append("BUY_NO")
                        dts.append(r["end_date"])

            n_tr = len(pnls)
            if n_tr > 0:
                p_arr = np.array(pnls)
                tot_pnl = float(p_arr.sum())
                tot_cap = float(np.sum(caps))
                roi_pct = (tot_pnl / tot_cap * 100.0) if tot_cap > 0 else np.nan
                mean_c = float(p_arr.mean() * 100.0)
                hit = float((p_arr > 0).mean() * 100.0)
                t_st, p_vl = stats.ttest_1samp(p_arr, 0.0) if n_tr >= 3 else (np.nan, np.nan)
                if mode == "executable_bidask" and tau_c == 0.5:
                    trade_log_best = pd.DataFrame({"end_date": dts, "side": sides, "edge_c": edges, "pnl_usd": pnls, "cap_usd": caps})
            else:
                tot_pnl, tot_cap, roi_pct, mean_c, hit, t_st, p_vl = 0.0, 0.0, np.nan, np.nan, np.nan, np.nan, np.nan

            rows.append(
                {
                    "execution_mode": label,
                    "edge_threshold_c": tau_c,
                    "n_trades": n_tr,
                    "pct_books_traded": round(100.0 * n_tr / len(ts), 1),
                    "mean_ex_ante_edge_c": round(float(np.mean(edges)), 2) if n_tr else np.nan,
                    "mean_realized_pnl_c": round(mean_c, 2) if n_tr else np.nan,
                    "total_pnl_per_1usd": round(tot_pnl, 3),
                    "roi_on_capital_pct": round(roi_pct, 2) if not np.isnan(roi_pct) else np.nan,
                    "hit_rate_pct": round(hit, 1) if n_tr else np.nan,
                    "t_stat": round(float(t_st), 2) if not np.isnan(t_st) else np.nan,
                    "p_val": round(float(p_vl), 4) if not np.isnan(p_vl) else np.nan,
                }
            )

    res = pd.DataFrame(rows)
    res.to_csv(PROC / "table_settlement_arb_pnl.csv", index=False)
    return res, trade_log_best


def make_fig7(audit: pd.DataFrame, arb_tbl: pd.DataFrame, dm_tbl: pd.DataFrame) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.2,
            "axes.titlesize": 10.4,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.9))

    # Left: Reliability / Calibration diagram (6 equal-width bins) for Deribit Skew BL vs Polymarket CLOB
    bins = np.linspace(0.0, 1.0, 7)
    y = audit["y"].values
    for col, lbl, c, mk in [
        ("deribit_bl", f"Deribit Skew BL (N={len(audit)})", "#2563eb", "o"),
        ("poly_price", f"Polymarket CLOB (N={len(audit)})", "#dc2626", "s"),
        ("deribit_nd2", "Deribit Flat N(d2)", "#64748b", "^"),
    ]:
        p = audit[col].values
        idx = np.clip(np.digitize(p, bins, right=True) - 1, 0, len(bins) - 2)
        xs, ys = [], []
        for k in range(len(bins) - 1):
            m = idx == k
            if m.sum() >= 2:
                xs.append(p[m].mean())
                ys.append(y[m].mean())
        ax1.plot(xs, ys, marker=mk, lw=1.9, ms=6.5, color=c, label=lbl)
    ax1.plot([0, 1], [0, 1], color="#0f172a", lw=1.2, ls="--", label="45-deg Perfect Calibration")
    dm_ll = dm_tbl[(dm_tbl["cohort"] == "All_Settled") & (dm_tbl["loss"] == "Log-Loss") & (dm_tbl["comparison"] == "BL minus Polymarket")].iloc[0]
    ax1.text(
        0.04,
        0.78,
        f"Diebold-Mariano Log-Loss:\nBL vs Poly: {dm_ll['mean_diff']:+.4f}\nt = {dm_ll['dm_t_stat']:.2f}, p = {dm_ll['dm_p_val']:.4f}",
        fontsize=8.3,
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#2563eb", alpha=0.94),
    )
    ax1.set_title(f"Panel A: Out-of-Sample Calibration Curve ({len(audit)} Settled Contracts)")
    ax1.set_xlabel("Ex-Ante Forecast Probability")
    ax1.set_ylabel("Realized Empirical Settlement Frequency")
    ax1.set_xlim(-0.02, 1.02)
    ax1.set_ylim(-0.02, 1.02)
    ax1.legend(loc="lower right", fontsize=8.0, framealpha=0.94)

    # Right: Executable Bid/Ask vs Frictionless Mid-Price Settlement Arbitrage Edge Survival
    ex = arb_tbl[arb_tbl["execution_mode"].str.startswith("Executable")].sort_values("edge_threshold_c")
    md = arb_tbl[arb_tbl["execution_mode"].str.startswith("Frictionless")].sort_values("edge_threshold_c")
    x = np.arange(len(ex))
    w = 0.36
    b1 = ax2.bar(x - w / 2, md["mean_realized_pnl_c"].fillna(0), width=w, color="#93c5fd", edgecolor="#2563eb", label="Frictionless Mid-Price (c / $1)")
    b2 = ax2.bar(x + w / 2, ex["mean_realized_pnl_c"].fillna(0), width=w, color="#fca5a5", edgecolor="#dc2626", label="Executable Crossing Live Bid/Ask (c / $1)")
    ax2.axhline(0.0, color="#0f172a", lw=0.9)
    for bar, ntr in zip(b1, md["n_trades"]):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + (0.25 if h >= 0 else -0.55), f"n={ntr}", ha="center", va="bottom" if h >= 0 else "top", fontsize=7.6, color="#1e3a8a")
    for bar, ntr in zip(b2, ex["n_trades"]):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + (0.25 if h >= 0 else -0.55), f"n={ntr}", ha="center", va="bottom" if h >= 0 else "top", fontsize=7.6, color="#991b1b")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f">{t:.1f}c" for t in ex["edge_threshold_c"]])
    ax2.set_xlabel("Minimum Ex-Ante BL-vs.-Polymarket Edge Threshold")
    ax2.set_ylabel("Mean Realized Settlement P&L (Cents per $1 Notional)")
    ax2.set_ylim(0.0, 6.2)
    ax2.set_title("Panel B: Out-of-Sample Settlement P&L vs. Bid-Ask Friction")
    ax2.legend(loc="upper left", fontsize=8.0, framealpha=0.94)

    fig.tight_layout()
    fig.savefig(FIG / "fig7_settled_calibration_and_arb.png", dpi=300, bbox_inches="tight")
    fig.savefig(ARX / "fig7_settled_calibration_and_arb.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("  Saved fig7_settled_calibration_and_arb.png")


def main() -> None:
    audit = pd.read_csv(PROC / "settled_88_audit.csv")
    dm_tbl = pd.read_csv(PROC / "table_dm_pairwise.csv")
    mz = run_mincer_zarnowitz(audit)
    print("\n=== MINCER-ZARNOWITZ CALIBRATION REGRESSIONS ===")
    print(mz.to_string(index=False))

    arb_tbl, _ = run_settlement_arb_pnl(audit)
    print("\n=== OUT-OF-SAMPLE SETTLEMENT ARBITRAGE P&L AUDIT ===")
    print(arb_tbl.to_string(index=False))

    make_fig7(audit, arb_tbl, dm_tbl)


if __name__ == "__main__":
    main()
