# Do Prediction Markets Price Digital Options Efficiently? Evidence from Polymarket, Deribit, and CME Fed Funds Futures

**Author:** Dr. Tsz Leung Lam (Independent Researcher, Hong Kong)  
**Working Paper:** [paper/PAPER.pdf](paper/PAPER.pdf) · [paper/PAPER.md](paper/PAPER.md)  
**JEL Classification:** G12, G13, G14

---

## Overview

This repository contains the data, econometric pipeline, unit tests, and manuscript source evaluating whether Polymarket's Central Limit Order Book (CLOB) binary prediction markets enforce no-arbitrage pricing parity against institutional derivatives markets:

1. **Crypto European Digitals ($N = 55$ baseline + $N = 385$ pooled contract-days across 18 events):** Polymarket `Bitcoin above K` and `Ethereum above K` matched against variance-time-interpolated, Breeden-Litzenberger skew-adjusted **Deribit** option surfaces (`BTC` and `ETH`) and 1-hour perpetual klines (`102,882` price-history rows, plus `88` realized settlements across `Dec 19–22`).
2. **Macro Policy-Rate Digitals ($N = 15$ contracts across Jan/Mar/Apr 2027 FOMC):** Polymarket `Fed Decision in Jan / Mar / Apr 2027` compared against the **CME 30-Day Fed Funds (`ZQ`)** forward strip (`ZQF27`–`ZQJ27`).

### Summary of Findings

| Hypothesis | Empirical Test & Sample | Headline Result |
|---|---|---|
| **H1 (Skew Replication & FLB)** | $N = 385$ pooled contract-days (`18` events, `Dec 18–23`) | Skew BL cuts MAE from $1.272\%$ to **$0.879\%$** ($1.134\%$ vs. $2.926\%$ inside $0.15\text{–}0.85$ body; $r = 0.9969$ vs. call spreads). Significant **FLB** with day FE & event-clustered SEs: $\beta = +0.0169$ (**$t = 10.69, p = 1.15 \times 10^{-26}$**), $+0.993\%$ longshot overpricing, $-0.588\%$ favorite underpricing. |
| **H2 (Intraday Lead-Lag & TTE)** | $15$ near-ATM contracts + $6{,}843$ contract-hours | Deribit Granger-causes Polymarket in $10/15$ contracts ($p < 0.05$); ECM spreads mean-revert in $15/15$ (**$2.35\text{h}$ median half-life**). Hourly MAE decays **$57.1\%$** ($4.19\% \to 1.80\%$). |
| **H3 (FOMC Strip vs. CME `ZQ`)** | Jan/Mar/Apr 2027 FOMC vs. `ZQF27–ZQJ27` | `NegRisk` sums remain arbitrage-free (`0.9980–1.0015`). Contemporaneous daily repricing tracks **January** ($r = 0.9255$), **Cum. Jan+Mar** ($r = 0.8175$), and **March** ($r = 0.6323$). |
| **H4 (L2 Capacity Frontier)** | $N = 108$ full L2 books (`93` crypto, `15` Fed; `$50`–`$5,000`) | 5-cent depth is **$22.7\times$ shallower in crypto** (\$11,726 vs. \$266,625). Mean crypto L2 slippage triples from $0.90\text{¢}$ (`\$50`) to $3.04\text{¢}$ (`\$5,000`, `49.5%` fillable), shrinking `Dec 23` net arb (`>2¢`) from $11/93$ to **$1/93$**. |
| **Out-of-Sample Settlement & DM** | $N = 88$ settled contracts (`Dec 19–22`, 8 events) | Murphy (1973) & Diebold–Mariano tests show **Deribit Skew BL** beats Polymarket on tail-sensitive Log-Loss (`0.0556` vs. `0.0624`, **$\text{DM } t = -2.074, p = 0.0411$**). |

> **Automated Daily Data Collector:** `.github/workflows/daily_archive.yml` runs daily at `01:30 UTC` (`09:30 HKT`) via `scripts/07_archive_daily.py` to accumulate Polymarket L2 CLOB books, realized settlements, Deribit BTC/ETH option chains, and CME `ZQ` futures in `data/archive/`.

---

## Key Figures

![Polymarket vs Deribit Skew-Adjusted Digitals and FLB](figures/fig1_h1_digital_flb.png)
![Jan 2027 FOMC Expected Move vs CME ZQ Futures](figures/fig3_h3_fomc_vs_zq.png)

---

## Quickstart & Replication

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest -v
python run_all.py
```

---

## Disclaimer
The views, code, and empirical analysis in this repository are solely those of the author in an independent research capacity and do not represent those of any current or former employer.
