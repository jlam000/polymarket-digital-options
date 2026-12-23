import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
PROC_DIR = os.path.join(ROOT, "data", "processed")
FIG_DIR = os.path.join(ROOT, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "legend.fontsize": 8.5,
    "figure.dpi": 200,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# ==============================================================================
# Figure 1: H1 Digital Smile Alignment & Favourite-Longshot Bias
# ==============================================================================
h1 = pd.read_csv(os.path.join(PROC_DIR, "crypto_digital_comparison.csv"))
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))

btc = h1[h1["asset"] == "BTC"]
eth = h1[h1["asset"] == "ETH"]
ax1.scatter(btc["deribit_bl"] * 100, btc["poly_mid"] * 100, s=28, alpha=0.8, label="BTC Digitals (n=33)", color="#1f77b4")
ax1.scatter(eth["deribit_bl"] * 100, eth["poly_mid"] * 100, s=28, alpha=0.8, marker="^", label="ETH Digitals (n=22)", color="#ff7f0e")
ax1.plot([0, 100], [0, 100], "k--", lw=0.9, label="45° Parity (MAE = 0.57%)")
ax1.set_title("Panel A: Polymarket Mid vs. Deribit Skew-Adjusted Digital")
ax1.set_xlabel("Deribit Breeden-Litzenberger Prob (%)")
ax1.set_ylabel("Polymarket CLOB Midpoint (%)")
ax1.legend(frameon=False, loc="upper left")

x_flb = (0.5 - h1["deribit_bl"]) * 100
y_flb = h1["diff_bl"] * 100
ax2.scatter(h1["deribit_bl"] * 100, y_flb, s=26, alpha=0.75, color="#2ca02c")
# Fit line from OLS diff_bl ~ (0.5 - P_BL)
m, b = np.polyfit(h1["deribit_bl"] * 100, y_flb, 1)
xs = np.linspace(0, 100, 100)
ax2.plot(xs, m * xs + b, color="#d62728", lw=1.4, label=f"FLB Slope = {m:.4f} (p < 0.0001)")
ax2.axhline(0, color="black", lw=0.7, ls="--")
ax2.set_title("Panel B: Favourite-Longshot Bias (Poly - Deribit BL)")
ax2.set_xlabel("Deribit Breeden-Litzenberger Prob (%)")
ax2.set_ylabel("Pricing Gap: Poly - Deribit (% pts)")
ax2.legend(frameon=False, loc="upper right")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig1_h1_digital_flb.png"), bbox_inches="tight")
plt.close()

# ==============================================================================
# Figure 2: H2 Intraday Lead-Lag & ECM Half-Lives
# ==============================================================================
ph = pd.read_csv(os.path.join(RAW_DIR, "poly_price_history.csv"))
ph_c = ph[ph["kind"] == "crypto"].copy()
ph_c["dt"] = pd.to_datetime(ph_c["timestamp"], unit="s", utc=True).dt.floor("h")
ph_1h = ph_c.groupby(["event_title", "asset", "strike", "end_date", "dt"])["price"].last().reset_index()

kl_btc = pd.read_csv(os.path.join(RAW_DIR, "deribit_btc_klines_1h.csv"))
kl_btc["dt"] = pd.to_datetime(kl_btc["timestamp"], utc=True).dt.floor("h")

sub_ev = "Bitcoin above ___ on December 19?"
sub_p = ph_1h[(ph_1h["event_title"] == sub_ev) & (ph_1h["strike"] == 44000.0)]
m_btc = pd.merge(sub_p, kl_btc[["dt", "close"]], on="dt").sort_values("dt")
iv_44 = float(h1[(h1["event_title"] == sub_ev) & (h1["strike"] == 44000.0)]["iv_pct"].iloc[0]) / 100.0
end_dt = pd.to_datetime("2026-12-19T17:00:00Z", utc=True)
T_rem = np.maximum((end_dt - m_btc["dt"]).dt.total_seconds().values / (365 * 86400), 1.0 / (365 * 24))
m_btc["p_der"] = norm.cdf((np.log(m_btc["close"].values / 44000.0) - 0.5 * iv_44 ** 2 * T_rem) / (iv_44 * np.sqrt(T_rem)))

h2 = pd.read_csv(os.path.join(PROC_DIR, "intraday_leadlag.csv"))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1.35, 1]})
ax1.plot(m_btc["dt"], m_btc["price"] * 100, label="Polymarket (BTC > $44k Dec 19)", lw=1.2, color="#1f77b4")
ax1.plot(m_btc["dt"], m_btc["p_der"] * 100, label="Deribit 1h Spot-Implied N(d2)", lw=1.1, ls="--", color="#d62728")
ax1.set_title("Panel A: Intraday Probability Tracking (BTC > $44k)")
ax1.set_ylabel("Implied Probability (%)")
ax1.legend(frameon=False, loc="lower left")
ax1.xaxis.set_major_locator(mdates.DayLocator(interval=2))
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))

labels = [f"{r['asset']} {int(r['strike']/1000) if r['asset']=='BTC' else int(r['strike'])}{'k' if r['asset']=='BTC' else ''}" for _, r in h2.iterrows()]
y_pos = np.arange(len(h2))
colors = ["#1f77b4" if p < 0.05 else "#999999" for p in h2["p_granger_der2poly"]]
ax2.barh(y_pos, h2["half_life_h"], color=colors, height=0.65)
ax2.set_yticks(y_pos)
ax2.set_yticklabels(labels, fontsize=7.5)
ax2.axvline(h2["half_life_h"].median(), color="#d62728", ls="--", lw=0.9, label=f"Median HL = {h2['half_life_h'].median():.2f}h")
ax2.set_title("Panel B: ECM Half-Lives (Blue = Deribit Granger p<0.05)")
ax2.set_xlabel("Error-Correction Half-Life (Hours)")
ax2.legend(frameon=False, loc="lower right")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig2_h2_intraday_leadlag.png"), bbox_inches="tight")
plt.close()

# ==============================================================================
# Figure 3: H3 FOMC Macro Digital vs CME 30-Day Fed Funds Futures (ZQ)
# ==============================================================================
h3 = pd.read_csv(os.path.join(PROC_DIR, "fomc_vs_zq_daily.csv"), index_col=0, parse_dates=True)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1.35, 1]})

ax1.plot(h3.index, h3["poly_jan_bps"], marker="o", ms=3.5, lw=1.3, label="Polymarket Jan 2027 FOMC E[Δr]", color="#1f77b4")
ax1.plot(h3.index, h3["zq_adj_jan_bps"], marker="s", ms=3.5, lw=1.2, ls="--", label="CME ZQ Day-Adjusted (ZQG27 - ZQF27)", color="#ff7f0e")
ax1.set_title("Panel A: Jan 2027 FOMC Expected Policy Move (21 Days)")
ax1.set_ylabel("Expected Rate Change (bps)")
ax1.legend(frameon=False, loc="lower right")
ax1.xaxis.set_major_locator(mdates.DayLocator(interval=7))
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))

ax2.scatter(h3["zq_adj_jan_bps"], h3["poly_jan_bps"], s=32, alpha=0.85, color="#2ca02c")
mn = min(h3["zq_adj_jan_bps"].min(), h3["poly_jan_bps"].min()) - 1
mx = max(h3["zq_adj_jan_bps"].max(), h3["poly_jan_bps"].max()) + 1
ax2.plot([mn, mx], [mn, mx], "k--", lw=0.9, label="45° Parity")
ax2.set_title(f"Panel B: Daily Calibration (r = 0.9403, R² = 0.884)")
ax2.set_xlabel("CME ZQ Day-Adjusted E[Δr] (bps)")
ax2.set_ylabel("Polymarket E[Δr] (bps)")
ax2.legend(frameon=False, loc="upper left")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig3_h3_fomc_vs_zq.png"), bbox_inches="tight")
plt.close()

# ==============================================================================
# Figure 4: H4 CLOB Spreads & Top-of-Book Depth Microstructure
# ==============================================================================
poly_c = pd.read_csv(os.path.join(RAW_DIR, "poly_crypto_snapshot.csv"))
poly_f = pd.read_csv(os.path.join(RAW_DIR, "poly_fed_snapshot.csv"))
all_b = pd.concat([
    poly_c[["mid_price", "spread", "bid_size", "ask_size"]].assign(kind="Crypto"),
    poly_f[["mid_price", "spread", "bid_size", "ask_size"]].assign(kind="Fed FOMC"),
], ignore_index=True).dropna(subset=["mid_price", "spread"])
all_b["p_var"] = all_b["mid_price"] * (1.0 - all_b["mid_price"])
all_b["tob_usd"] = np.maximum((all_b["bid_size"] + all_b["ask_size"]) * all_b["mid_price"], 1.0)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8))
for lbl, col, mk in [("Crypto", "#1f77b4", "o"), ("Fed FOMC", "#d62728", "s")]:
    s = all_b[all_b["kind"] == lbl]
    ax1.scatter(s["p_var"], s["spread"] * 100, s=28, alpha=0.8, color=col, marker=mk, label=lbl)
    ax2.scatter(s["p_var"], s["tob_usd"], s=28, alpha=0.8, color=col, marker=mk, label=lbl)

m_sp, b_sp = np.polyfit(all_b["p_var"], all_b["spread"] * 100, 1)
xs_v = np.linspace(0, 0.25, 100)
ax1.plot(xs_v, m_sp * xs_v + b_sp, "k--", lw=1.0, label="OLS Trend")
ax1.set_title("Panel A: CLOB Spread vs. Binary Variance p(1-p)")
ax1.set_xlabel("Binary Variance p(1-p)")
ax1.set_ylabel("Bid-Ask Spread (cents)")
ax1.legend(frameon=False, loc="upper left")

ax2.set_yscale("log")
ax2.set_title("Panel B: Top-of-Book Depth (USD) vs. p(1-p)")
ax2.set_xlabel("Binary Variance p(1-p)")
ax2.set_ylabel("Top-of-Book Depth (USD, log scale)")
ax2.legend(frameon=False, loc="lower right")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig4_h4_clob_microstructure.png"), bbox_inches="tight")
plt.close()

# ==============================================================================
# Figure 5: TTE Convergence & Full L2 CLOB Execution Capacity Frontier
# ==============================================================================
tte_tbl_path = os.path.join(PROC_DIR, "table_tte_convergence.csv")
cap_tbl_path = os.path.join(PROC_DIR, "table_clob_capacity.csv")
if os.path.exists(tte_tbl_path) and os.path.exists(cap_tbl_path):
    tte_df = pd.read_csv(tte_tbl_path)
    cap_df = pd.read_csv(cap_tbl_path)
    spot_tte = tte_df[tte_df["source"] == "1h Spot-Implied Panel"].copy()
    bl_tte = tte_df[tte_df["source"] == "Pooled BL Archive"].copy()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))

    # Panel A: TTE convergence across hourly spot-implied + pooled BL MAE
    x_spot = np.arange(len(spot_tte))
    ax1.plot(x_spot, spot_tte["mae_pct"], marker="o", ms=5.5, lw=1.6, color="#1f77b4", label="1h Spot-Implied MAE (N=6,843)")
    ax1.plot(x_spot, spot_tte["rmse_pct"], marker="s", ms=4.8, lw=1.2, ls="--", color="#ff7f0e", label="1h Spot-Implied RMSE")
    for xi, yi in zip(x_spot, spot_tte["mae_pct"]):
        ax1.annotate(f"{yi:.2f}%", (xi, yi), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8, color="#1f77b4")
    ax1.set_xticks(x_spot)
    ax1.set_xticklabels(spot_tte["tte_bucket"].tolist())
    ax1.set_ylim(0, 7.5)
    ax1.set_title("Panel A: Digital Pricing Convergence vs. Time-to-Expiry")
    ax1.set_xlabel("Time-to-Expiry Horizon")
    ax1.set_ylabel("Pricing Discrepancy (% pts)")
    ax1.legend(frameon=False, loc="upper left")

    # Inset in clean bottom-right white space for Pooled Skew BL MAE across TTE
    bl_note = "Pooled Skew BL MAE (N=385):\n" + "\n".join(
        f"  {r['tte_bucket']}: {r['mae_pct']:.2f}% (beta={r['flb_beta_bl']:.3f})"
        for _, r in bl_tte.iterrows()
    )
    ax1.text(0.46, 0.06, bl_note, transform=ax1.transAxes, fontsize=7.6,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8f9fa", edgecolor="#cccccc"))

    # Panel B: Multi-size L2 sweep slippage (Crypto vs Fed FOMC)
    sizes = [50, 250, 1000, 5000]
    cr_c = cap_df[cap_df["kind"] == "crypto"].set_index("order_usd").loc[sizes]
    fd_c = cap_df[cap_df["kind"] == "fed"].set_index("order_usd").loc[sizes]
    x_sz = np.arange(len(sizes))
    w = 0.36
    b1 = ax2.bar(x_sz - w / 2, cr_c["mean_slippage_c"], width=w, color="#1f77b4", alpha=0.88, label="Crypto Digitals (N=93 books)")
    b2 = ax2.bar(x_sz + w / 2, fd_c["mean_slippage_c"], width=w, color="#d62728", alpha=0.85, label="Fed FOMC Digitals (N=15 books)")
    for rect, pct in zip(b1, cr_c["pct_fillable"]):
        h = rect.get_height()
        ax2.annotate(f"{h:.2f}c\n({pct:.0f}%)", (rect.get_x() + rect.get_width() / 2 - 0.03, h),
                     textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.4, color="#1f77b4")
    for rect, pct in zip(b2, fd_c["pct_fillable"]):
        h = rect.get_height()
        ax2.annotate(f"{h:.2f}c\n({pct:.0f}%)", (rect.get_x() + rect.get_width() / 2 + 0.03, h),
                     textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.4, color="#d62728")
    ax2.set_xticks(x_sz)
    ax2.set_xticklabels([f"${s:,}" for s in sizes])
    ax2.set_ylim(0, 6.2)
    ax2.set_title("Panel B: L2 Execution Slippage & Fillable Share (% of Books)")
    ax2.set_xlabel("Market Order Notional (USD)")
    ax2.set_ylabel("Mean Round-Trip L2 Sweep Cost (cents)")
    ax2.legend(frameon=False, loc="upper left")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig5_deepened_murphy_fomc_capacity.png"), bbox_inches="tight")
    plt.close()
    print("Saved 5 figures to", FIG_DIR)
else:
    print("Saved 4 figures to", FIG_DIR)
