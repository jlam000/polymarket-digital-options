# Do Prediction Markets Price Digital Options Efficiently? Evidence from Polymarket, Deribit, and CME Fed Funds Futures

**Author:** Dr. Tsz Leung Lam (Independent Researcher, Hong Kong)  
**Working Paper:** [paper/PAPER.pdf](paper/PAPER.pdf) · [paper/PAPER.md](paper/PAPER.md)  
**JEL Classification:** G12, G13, G14

---

## Overview

This repository contains the data, econometric pipeline, unit tests, and manuscript source evaluating whether Polymarket's Central Limit Order Book (CLOB) binary prediction markets enforce no-arbitrage pricing parity against institutional derivatives markets:

1. **Crypto European Digitals ($N = 55$ contracts):** Polymarket `Bitcoin above K` and `Ethereum above K` matched against variance-time-interpolated, Breeden-Litzenberger skew-adjusted **Deribit** option surfaces (`BTC` and `ETH`) and 1-hour perpetual klines (`102,882` price-history rows).
2. **Macro Policy-Rate Digitals ($N = 15$ contracts, $21$ trading days):** Polymarket `Fed Decision in Jan / Mar / Apr 2027` compared against **CME 30-Day Fed Funds futures** (`ZQF27`–`ZQJ27`).

### Summary of Findings

| Hypothesis | Empirical Test & Sample | Headline Result |
|---|---|---|
| **H1 (Skew Replication & FLB)** | $N = 55$ BTC/ETH digitals (`poly_mid` vs. Deribit $P_{\text{BL}}$) | Skew adjustment cuts MAE from $1.262\%$ to **$0.575\%$** ($r = 0.9966$ vs. call spreads). Significant **favourite-longshot bias**: $\beta = +0.0094$ ($p < 0.0001$), $+0.49\%$ longshot overpricing ($p = 0.0023$), $-0.52\%$ favorite underpricing ($p = 0.0001$). |
| **H2 (Intraday Lead-Lag & ECM)** | $15$ near-ATM contracts ($95$–$143$ hourly obs) | Deribit Granger-causes Polymarket in $10/15$ contracts ($p < 0.05$); spreads mean-revert in $15/15$ contracts with **$2.35\text{h}$ median half-life**. |
| **H3 (FOMC vs. CME `ZQ`)** | Jan/Mar/Apr 2027 FOMC + $21$-day daily `ZQ` panel | `NegRisk` sums are arbitrage-free (`0.9980`–`1.0015`). Jan 2027 expected move ($+20.76\text{ bps}$) tracks day-adjusted `ZQG27 - ZQF27` ($+21.46\text{ bps}$) at **$r = 0.9403$** ($R^2 = 0.8841$). |
| **H4 (CLOB Microstructure)** | $N = 63$ two-sided CLOB books | Spreads widen with $p(1-p)$ and narrow with $\ln(T)$ ($R^2 = 0.5350$). Median crypto ToB depth is **\$96** vs. **\$940** for Fed FOMC; only $1/55$ crypto contracts clears half-spread by $> 2\text{¢}$. |
| **Out-of-Sample Settlement** | $N = 22$ Dec 19 contracts (`BTC` $\$46{,}815.5$, `ETH` $\$1{,}543.35$) | All $22/22$ settled cleanly. Deribit $P_{\text{BL}}$ achieves lowest Log-Loss (**`0.0863`** vs. Polymarket `0.0889` and flat-vol `0.0965`), penalising Polymarket's longshot tail overpricing. |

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
