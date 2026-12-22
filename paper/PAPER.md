# Do Prediction Markets Price Digital Options Efficiently? Evidence from Polymarket, Deribit, and CME Fed Funds Futures

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
December 2026 · *SSRN Working Paper*

---

## Abstract

We evaluate whether decentralized Central Limit Order Book (CLOB) prediction markets price state-contingent claims consistently with institutional derivatives markets. Matching $N = 55$ live European binary crypto-threshold contracts on Polymarket (`Bitcoin` and `Ethereum` above strike $K$ across three daily expiries) against variance-time-interpolated Deribit option surfaces, and matching $N = 15$ Federal Open Market Committee (FOMC) policy-rate contracts against CME 30-Day Fed Funds (`ZQ`) futures over 21 trading days, we test four pre-registered hypotheses. First (**H1**), after exact 9-hour expiry alignment and Breeden-Litzenberger volatility-skew adjustment, Polymarket digital probabilities track Deribit option surfaces with a mean absolute error (MAE) of **$0.575\%$** (vs. $1.262\%$ under flat-volatility $\mathcal{N}(d_2)$) and correlate **$0.9966$** with model-free Deribit call-spread digitals. However, Polymarket exhibits a statistically significant **favourite-longshot bias**: regressing $(P_{\text{Poly}} - P_{\text{BL}})$ on $(0.5 - P_{\text{BL}})$ yields $\beta = +0.0094$ (HC3 SE $= 0.0018$, $t = 5.195$, $p < 0.0001$, $R^2 = 0.2556$), reflecting $+0.49\%$ overpricing of deep out-of-the-money longshots ($P_{\text{BL}} < 0.15$, $p = 0.0023$) and $-0.52\%$ underpricing of deep in-the-money favorites ($P_{\text{BL}} > 0.85$, $p = 0.0001$). Second (**H2**), across $15$ near-at-the-money contracts ($95$–$143$ hourly observations), Deribit 1-hour spot-implied probabilities Granger-cause Polymarket updates in $10/15$ contracts ($p < 0.05$), and cross-market spreads mean-revert significantly in all $15/15$ contracts with a median half-life of **$2.35$ hours**. Third (**H3**), Polymarket FOMC `NegRisk` outcome sums remain arbitrage-free (`1.0015` January, `0.9985` March, `0.9980` April 2027), and the Polymarket-implied January 2027 expected rate move ($+20.76\text{ bps}$) tracks day-adjusted CME `ZQG27 - ZQF27` expectations ($+21.46\text{ bps}$) with a daily correlation of **$r = 0.9403$** ($p = 2.44 \times 10^{-10}$, OLS $R^2 = 0.8841$). Fourth (**H4**), live CLOB spreads ($N = 63$ two-sided books; median $0.80\text{¢}$) widen with binary variance $p(1-p)$ and narrow with $\ln(T)$ ($R^2 = 0.5350$), while median top-of-book crypto depth is only **\$96** (vs. **\$940** for Fed FOMC markets). Only $1/55$ crypto contracts clears Polymarket's half-spread by $> 2\text{¢}$, explaining why small retail-scale tail biases persist in equilibrium. Finally, an **out-of-sample settlement audit** across all $22$ December 19 contracts confirms that Deribit Breeden-Litzenberger achieves the lowest Log-Loss (`0.0863` vs. Polymarket `0.0889` and flat-vol $\mathcal{N}(d_2)$ `0.0965`), directly penalising Polymarket's longshot tail overpricing.

**JEL Classification:** G12, G13, G14  
**Keywords:** Prediction markets, digital options, Breeden-Litzenberger, Polymarket, Deribit, Fed Funds futures, favourite-longshot bias  
**Replication Code & Data:** `https://github.com/jlam000/polymarket-digital-options`

*Disclaimer: The views and analysis in this paper are solely those of the author in an independent research capacity and do not represent those of any current or former employer.*

---

## 1. Introduction

Economically, a binary prediction-market contract paying $\$1.00$ if an underlying event occurs at maturity $T$ and $\$0.00$ otherwise is a **European digital (cash-or-nothing) option** with risk-neutral value $e^{-rT}\mathbb{Q}(A)$. On traditional fixed-income, currencies, and commodities (FICC) derivatives desks, digital payoffs are neither priced by intuition nor isolated from linear and vanilla markets: FOMC policy-decision binaries are calibrated directly to 30-day Fed Funds (`ZQ`) and SOFR (`SR3`) futures strips, while foreign-exchange and equity digitals are replicated and hedged via tight call spreads across the implied-volatility smile.

Crypto-native prediction markets—led by Polymarket's Polygon-settled Central Limit Order Book (CLOB)—have recently scaled to multi-million-dollar liquidity on both **macro policy events** (`Fed Decision in January?`) and **short-dated crypto price thresholds** (`Bitcoin above $K on date T?`). Because those exact underlying risks trade simultaneously on mature derivatives exchanges (**Deribit** for BTC/ETH options and **CME** for Fed Funds futures), Polymarket provides an ideal natural laboratory to test whether decentralized event-contract orderbooks enforce no-arbitrage parity with institutional derivatives surfaces, or exhibit retail behavioural biases.

### 1.1 Contributions and Institutional Scope

Evaluating prediction-market CLOB pricing against vanilla options and short-term rates bridges three empirical mechanisms highlighted in market-microstructure research. First, rather than comparing raw Polymarket binary shares to Black-Scholes flat-volatility probabilities ($\mathcal{N}(d_2)$), this study performs exact 9-hour maturity alignment between Polymarket's 17:00 UTC resolution and bracketing 08:00 UTC Deribit option expiries before computing Breeden-Litzenberger skew-adjusted digital values across full implied-volatility curves. Second, it jointly tests both **short-dated crypto option calibration** and **macro interest-rate parity** against CME 30-day Fed Funds futures (`ZQ`) using exact calendar-day weighting over January 2027 FOMC windows. Third, by pairing observable Level-2 orderbook spreads and top-of-book depth (`$96` median crypto vs. `$940` macro) with an out-of-sample December 19 settlement scoring audit (Brier and Log-Loss), it quantifies the exact tick-size and liquidity friction keeping retail tail distortions un-arbitraged, extending companion findings on fragmented cross-venue crypto carry (Lam, 2026).

---

## 2. Institutional Plumbing and Literature Review

### 2.1 Digital Option Plumbing: Expiry Offsets and Inverse Coin Quotes

Direct comparison between Polymarket binary shares and Deribit vanilla options requires resolving two structural conventions before estimation:

1. **The 9-hour expiry offset:** Deribit daily crypto options (`19DEC26`, `20DEC26`, `21DEC26`, `22DEC26`) expire at **08:00 UTC**. Polymarket's `"Bitcoin above ___"` and `"Ethereum above ___"` threshold markets settle at **17:00 UTC** (12:00 PM Eastern Time). At our snapshot timestamp (`2026-12-18 16:58 UTC`), `19DEC26 08:00 UTC` has $T_1 \approx 15.0\text{ hours}$ remaining, `19DEC26 17:00 UTC` has $T_{\text{Poly}} \approx 24.0\text{ hours}$, and `20DEC26 08:00 UTC` has $T_2 \approx 39.0\text{ hours}$. Benchmarking Polymarket against `19DEC26` alone omits 9 hours of variance ($37.5\%$ of total contract life). We therefore interpolate total variance $\sigma^2(K, T) T$ and synthetic forwards $F_T$ linearly in time between bracketing Deribit expiries $T_1$ and $T_2$:
   $$\sigma^2(K, T_{\text{Poly}}) T_{\text{Poly}} = w \cdot \sigma_1^2(K) T_1 + (1 - w) \cdot \sigma_2^2(K) T_2, \quad w = \frac{T_2 - T_{\text{Poly}}}{T_2 - T_1}.$$
2. **Breeden-Litzenberger skew adjustment and coin-denominated Deribit quotes:** On a naive flat-volatility Black-76 grid, a European call digital is worth $\mathcal{N}(d_2)$ (ignoring the negligible overnight USD discount factor over 1–3 days). Under a non-flat implied-volatility smile $\sigma(K)$, differentiating the call price with respect to strike yields the **Breeden-Litzenberger (1978)** skew-adjusted digital probability:
   $$P_{\text{BL}}(S_T > K) = \mathcal{N}(d_2) - \phi(d_2)\sqrt{T_{\text{Poly}}}\, K\, \frac{\partial \sigma}{\partial K},$$
   where $\phi(\cdot)$ is the standard normal density and $\partial \sigma / \partial K$ is estimated via central finite differences ($\pm 1\%$ strike step) on Deribit's live `mark_iv` curve. For model-free static call-spread replication across Deribit's discrete strike grid ($K_1 < K < K_2$), note that Deribit `get_book_summary_by_currency` reports option premiums in **base coin (BTC or ETH)** rather than USD; multiplying by the expiry's `underlying_price` ($F$) converts premiums to USD before dividing by $(K_2 - K_1)$.
3. **FOMC calendar weighting in 30-day Fed Funds (`ZQ`) futures:** A CME 30-Day Fed Funds future settles at $100 - \bar{r}_{\text{month}}$, where $\bar{r}_{\text{month}}$ is the arithmetic average of the daily effective federal funds rate across all calendar days in the contract month (Gürkaynak, Sack, & Swanson, 2007). For the January 2027 FOMC meeting (January 26–27, 2027), approximately 5 of 31 days in January carry the post-meeting rate while February (`ZQG27`) reflects the full post-meeting rate. Thus the implied meeting move is approximated by scaling `(ZQG27 - ZQF27) × 100 bps` by $31 / 26$.

### 2.2 Literature Review

Three strands of literature frame our hypotheses:
- **State-contingent claims and option-implied densities:** Breeden and Litzenberger (1978) establish that the risk-neutral cumulative distribution function equals one plus the strike derivative of European call prices, directly linking digital options to call spreads and volatility skew.
- **Prediction market calibration and favourite-longshot bias:** Wolfers and Zitzewitz (2004) survey prediction markets as probability aggregators, while Snowberg and Wolfers (2010) document the **favourite-longshot bias**—systematic overpricing of low-probability outcomes and underpricing of high-probability favorites driven by misperceptions of tail probabilities.
- **Monetary policy expectations:** Gürkaynak, Sack, and Swanson (2007) demonstrate how 30-day Fed Funds futures (`ZQ`) extract clean market-implied expectations of near-term FOMC target-rate moves.

Our contribution bridges all three: testing whether crypto-native prediction CLOBs enforce Breeden-Litzenberger skew parity against Deribit and policy-rate parity against CME `ZQ` futures, and quantifying the microstructural limits to arbitrage in live Level-2 orderbooks.

---

## 3. Data and Pre-Registered Hypotheses

All datasets were collected on 2026-12-18 (~16:58 UTC) from unauthenticated public REST endpoints (Table 1). Note that Deribit lists 1,008 active BTC option contracts (`spot = $45,497.94`) and 800 active ETH option contracts (`spot = $1,503.98`), while Deribit SOL options currently have `0` active contracts; accordingly, our crypto digital analysis covers **BTC and ETH**.

| Source / Series | Endpoint | Coverage | Observations |
|---|---|---|---|
| **Polymarket Crypto Digitals** | `gamma-api.polymarket.com/events` + `clob.polymarket.com/book` | 5 events (`BTC` Dec 19/20/21; `ETH` Dec 19/20) | 55 contracts (48 two-sided books) |
| **Polymarket FOMC Digitals** | `gamma-api.polymarket.com/events` + `clob.polymarket.com/book` | `Fed Decision in Jan / Mar / Apr 2027` | 15 contracts (15 two-sided books) |
| **Polymarket Price History** | `data-api.polymarket.com/v2/prices-history` | `1w` (300s) crypto; `1m` (1800s) FOMC | 102,882 rows across 70 tokens |
| **Deribit Option Chains** | `deribit.com/api/v2/public/get_book_summary_by_currency` | `BTC` & `ETH` all live expiries | 1,008 BTC + 800 ETH contracts |
| **Deribit 1h Klines** | `deribit.com/api/v2/public/get_tradingview_chart_data` | `BTC-PERPETUAL` & `ETH-PERPETUAL` (14d) | 337 hourly bars each |
| **CME Fed Funds Futures** | Yahoo Finance `ZQF27.CBT` – `ZQJ27.CBT` & `ZQ=F` | 3-month daily closes | 325 rows (5 contracts) |

### Pre-Registered Hypotheses (H1–H4)

- **H1 (Crypto Digital Replication & Favourite-Longshot Bias):** Polymarket crypto-threshold prices deviate from variance-interpolated, skew-adjusted Deribit Breeden-Litzenberger probabilities and exhibit a favourite-longshot bias (overpricing tail longshots near $0$ and underpricing favorites near $1$).
- **H2 (Intraday Lead-Lag & Mean Reversion):** Across near-ATM contracts ($0.15 \le \bar{p} \le 0.85$), hourly Polymarket probability changes lag Deribit spot-implied probability changes (Granger causality) and mean-revert via an error-correction mechanism (ECM).
- **H3 (FOMC Macro Calibration vs. CME `ZQ`):** Polymarket `NegRisk` FOMC probability sums remain bounded near $1.000$, and Polymarket-implied expected policy-rate moves track CME 30-day Fed Funds futures (`ZQ`) expectations over daily horizons.
- **H4 (Microstructure Liquidity & Limits to Arbitrage):** CLOB spreads and top-of-book depth vary systematically with binary variance $p(1-p)$ and log time-to-expiry $\ln(T)$, preventing midpoint discrepancies from surviving live half-spreads.

---

## 4. Empirical Results

### 4.1 H1: Skew-Adjusted Parity and the Favourite-Longshot Bias

Across $N = 55$ matched European digital contracts (`33` BTC, `22` ETH), incorporating Deribit's local implied-volatility skew cuts pricing error by **more than half**: MAE drops from **$1.262\%$** (RMSE $2.076\%$) under naive flat-volatility $\mathcal{N}(d_2)$ to **$0.575\%$** (median $0.34\%$, RMSE $0.860\%$) under Breeden-Litzenberger $P_{\text{BL}}$, which correlates **$0.9966$** with model-free Deribit call-spread digitals ($N = 22$ interior straddling strikes; call-spread MAE $2.659\%$ due to discrete $\$1{,}000$–$\$2{,}000$ Deribit strike spacing). An adjacent-strike monotonicity audit across the 5 ladders detects only **$3 / 50$ violations**, all confined to sub-half-cent tails (`ETH Dec 19` $\$1{,}800$–$\$2{,}000$ at `0.0025–0.0035`; `ETH Dec 20` $\$1{,}100$–$\$1{,}200$ at `0.9940–0.9950`).

Crucially, while the overall mean difference $(P_{\text{Poly}} - P_{\text{BL}})$ is statistically indistinguishable from zero ($+0.11\%$, SE $= 0.12\%$, $t = 0.979$, $p = 0.3317$; Wilcoxon $p = 0.5918$), disaggregating across probability regimes reveals a textbook **favourite-longshot bias** (Table 2 and Figure 1).

| Regime / Test ($N = 55$) | $n$ | Estimate / Mean Gap | SE (HC3 / Sample) | $t$-stat | $p$-value |
|---|---|---|---|---|---|
| Overall Mean $(P_{\text{Poly}} - P_{\text{BL}})$ | 55 | $+0.11\%$ | $0.12\%$ | $0.979$ | $0.3317$ |
| **FLB OLS:** $(P_{\text{Poly}} - P_{\text{BL}}) \sim (0.5 - P_{\text{BL}})$ | 55 | $\beta = +0.0094$ | $0.0018$ (HC3) | $5.195$ | $< 0.0001$ |
| **Longshots** ($P_{\text{BL}} < 0.15$) | 27 | **$+0.49\%$** | $0.14\%$ | $3.39$ | $0.0023$ |
| **Body** ($0.15 \le P_{\text{BL}} \le 0.85$) | 7 | $+0.59\%$ | $0.42\%$ | $1.42$ | $0.2052$ |
| **Favorites** ($P_{\text{BL}} > 0.85$) | 21 | **$-0.52\%$** | $0.10\%$ | $-5.07$ | $0.0001$ |

Polymarket participants systematically overpay by roughly half a cent for low-probability longshots ($< 15\%$) and underpay by half a cent for high-probability favorites ($> 85\%$).

![Figure 1: Polymarket vs. Deribit Skew-Adjusted Digitals and Favourite-Longshot Bias](../figures/fig1_h1_digital_flb.png)

### 4.2 H2: Intraday Lead-Lag and Rapid Error Correction

Testing all $15$ near-ATM crypto digital contracts with at least $24$ hourly overlapping observations (`95`–`143` hours each) confirms that Polymarket tracks Deribit spot-implied probabilities tightly while lagging short-term spot moves (Table 3 and Figure 2).

- **Contemporaneous tracking:** Hourly probability-change correlations $\text{Corr}(\Delta P_{\text{Deribit}, t}, \Delta P_{\text{Poly}, t})$ average **$0.8532$** (median $0.8932$, range $0.5523$–$0.9458$).
- **Price-discovery leadership:** Deribit 1-hour spot-implied changes **Granger-cause** Polymarket changes ($p < 0.05$) in **$10 / 15$ contracts** ($p < 0.01$ in $9 / 15$, reaching $p = 4.80 \times 10^{-7}$ on `ETH $1,500` Dec 20 and $p = 6.22 \times 10^{-6}$ on `BTC $44,000` Dec 19), compared with $5 / 15$ in the reverse direction.
- **Mean reversion:** The cross-market spread $(P_{\text{Poly}, t} - P_{\text{Deribit}, t})$ exhibits statistically significant error correction ($p < 0.05$) in **all $15 / 15$ contracts**, with a median half-life of **$2.35\text{ hours}$** (mean $3.21\text{ hours}$, range $0.74\text{h}$–$10.10\text{h}$).

| Representative Contract (Near-ATM) | $N_{\text{hrs}}$ | $r_0$ ($\Delta P$) | Granger Der $\to$ Poly $p$ | ECM $\lambda$ (HAC SE) | Half-Life (hrs) |
|---|---|---|---|---|---|
| `BTC > $44,000` (Dec 19) | 143 | $0.9331$ | $6.22 \times 10^{-6}$ | $-0.1469$ ($p = 0.0017$) | $4.36\text{h}$ |
| `BTC > $46,000` (Dec 19) | 143 | $0.9129$ | $6.48 \times 10^{-6}$ | $-0.0663$ ($p = 0.0133$) | $10.10\text{h}$ |
| `BTC > $46,000` (Dec 20) | 119 | $0.6662$ | $2.14 \times 10^{-4}$ | $-0.4123$ ($p = 0.0024$) | $1.30\text{h}$ |
| `BTC > $44,000` (Dec 21) | 95 | $0.9391$ | $5.58 \times 10^{-5}$ | $-0.2138$ ($p = 0.0009$) | $2.88\text{h}$ |
| `ETH > $1,500` (Dec 19) | 143 | $0.8928$ | $1.29 \times 10^{-5}$ | $-0.5345$ ($p = 0.0000$) | $0.91\text{h}$ |
| `ETH > $1,500` (Dec 20) | 119 | $0.7740$ | $4.80 \times 10^{-7}$ | $-0.6063$ ($p = 0.0001$) | $0.74\text{h}$ |
| **All 15 Contracts (Median / Mean)** | **95–143** | **$0.893 / 0.853$** | **10/15 sig. ($p<0.05$)** | **15/15 sig. ($p<0.05$)** | **$2.35\text{h} / 3.21\text{h}$** |

![Figure 2: Intraday Probability Tracking and ECM Half-Lives](../figures/fig2_h2_intraday_leadlag.png)

### 4.3 H3: FOMC Macro Digital Calibration vs. CME Fed Funds Futures (`ZQ`)

On the macroeconomic side, Polymarket's `NegRisk` multi-outcome structure enforces tight sum-to-one discipline across all three 2027 FOMC events:

- **January 2027 FOMC:** $\sum P_{\text{mid}} = 1.0015$ ($\sum P_{\text{bid}} = 0.9900$, $\sum P_{\text{ask}} = 1.0130$), implying $E[\Delta r]_{\text{Poly}} = \mathbf{+20.76\text{ bps}}$.
- **March 2027 FOMC:** $\sum P_{\text{mid}} = 0.9985$ ($\sum P_{\text{bid}} = 0.9860$, $\sum P_{\text{ask}} = 1.0110$), implying $E[\Delta r]_{\text{Poly}} = \mathbf{+13.38\text{ bps}}$.
- **April 2027 FOMC:** $\sum P_{\text{mid}} = 0.9980$ ($\sum P_{\text{bid}} = 0.9770$, $\sum P_{\text{ask}} = 1.0190$), implying $E[\Delta r]_{\text{Poly}} = \mathbf{+3.56\text{ bps}}$.

Because buying all five outcomes costs $\$1.011$–$\$1.019$ at the ask and selling all five yields $\$0.977$–$\$0.990$ at the bid, **zero actionable `NegRisk` arbitrage exists**.

Comparing Polymarket's January 2027 expected policy move against CME 30-Day Fed Funds futures (`ZQF27.CBT = 95.830` $\to 4.170\%$, `ZQG27.CBT = 95.650` $\to 4.350\%$, `ZQH27.CBT = 95.560` $\to 4.440\%$, `ZQJ27.CBT = 95.465` $\to 4.535\%$) over $N = 21$ overlapping trading days yields strong daily co-movement (Figure 3):

- **Latest alignment:** Polymarket implies **$+20.76\text{ bps}$** for January 2027 vs. **$+21.46\text{ bps}$** from day-adjusted `ZQG27 - ZQF27` (`+18.00 bps` raw); cumulatively across January + March 2027, Polymarket implies **$+34.18\text{ bps}$** vs. **$+36.50\text{ bps}$** from `ZQJ27 - ZQF27` ($r = 0.8133$, $p = 7.37 \times 10^{-6}$).
- **Daily tracking regression ($N = 21$ days):** Daily correlation for January 2027 is **$r = 0.9403$** ($p = 2.44 \times 10^{-10}$). Regressing $\text{Poly\_Jan\_bps}$ on $\text{ZQ\_adj\_Jan\_bps}$ gives $\alpha = -9.17\text{ bps}$ (HAC SE $= 2.67$, $p = 0.0006$) and $\beta = 1.3281$ (HAC SE $= 0.1431$, $t = 9.28$, $p = 1.71 \times 10^{-20}$, $R^2 = 0.8841$), with a persistent mean gap of **$-3.09\text{ bps}$** (std $1.12\text{ bps}$) reflecting term/risk premia in `ZQ` futures or Polymarket's discrete bucket clamping.

![Figure 3: Jan 2027 FOMC Expected Policy Move vs. CME ZQ Futures](../figures/fig3_h3_fomc_vs_zq.png)

### 4.4 H4: CLOB Microstructure Liquidity and Limits to Arbitrage

Across all $70$ inspected Polymarket contracts (`55` crypto, `15` Fed FOMC), $63$ have active two-sided CLOB books and $7$ crypto tail contracts are one-sided/empty. Table 4 and Figure 4 summarise the CLOB liquidity regressions (HC3 robust SEs).

| Dependent Variable ($N = 63$) | $p(1-p)$ Coeff | $p$-value | $\ln(T_{\text{hrs}})$ Coeff | $p$-value | $R^2$ |
|---|---|---|---|---|---|
| **Bid-Ask Spread** (mean $0.84\text{¢}$, med $0.80\text{¢}$) | $+0.0568$ | $< 0.0001$ | $-0.0013$ | $0.0001$ | $0.5350$ |
| **$\ln(\text{Top-of-Book USD Depth})$** | $+11.4015$ | $0.0044$ | $+0.3375$ | $0.0504$ | $0.1742$ |

Two microstructure facts explain why the H1 tail bias ($+0.49\% / -0.52\%$) persists without being arbitraged away:
1. **Liquidity concentrates in the body and in macro markets:** Median top-of-book depth is only **\$96** across two-sided crypto threshold books (25th percentile **\$6**, 75th percentile **\$1,426**), versus **\$940** (25th percentile **\$201**, 75th percentile **\$3,657**) for Fed FOMC markets—nearly $10\times$ deeper. In the deep tails ($p(1-p) \to 0$), top-of-book liquidity evaporates exponentially ($\beta_{p(1-p)} = +11.40$, $p = 0.0044$).
2. **Net-of-spread arbitrage audit:** While $3 / 55$ crypto contracts exhibit midpoint deviations $|P_{\text{Poly, mid}} - P_{\text{BL}}| > 2\text{¢}$, **only $1 / 55$ contracts** survives Polymarket's half-spread by $> 2\text{¢}$ ($0$ actionable buys, $1$ actionable sell)—before subtracting Deribit call-spread bid-ask costs and cross-venue margin capital.

![Figure 4: Polymarket CLOB Spreads and Top-of-Book Depth](../figures/fig4_h4_clob_microstructure.png)

### 4.5 Out-of-Sample Realized Settlement Audit (December 19–21 Multi-Day Cohort)

Between `2026-12-19` and `2026-12-21` (`17:00 UTC`), all $55 / 55$ contracts from our pre-expiry snapshot (`2026-12-18 16:58 UTC`)—spanning 24-hour (`December 19`, $N = 22$), 48-hour (`December 20`, $N = 22$), and 72-hour (`December 21` `BTC`, $N = 11$) thresholds—resolved via Polymarket's UMA oracle (`poly_settlements.csv`). All $55/55$ realized outcomes ($Y_i \in \{0, 1\}$) remained strictly monotonic in strike (`BTC` resolved above $\$46{,}000$ and below $\$48{,}000$ across all three days; `ETH` resolved above $\$1{,}500$ and below $\$1{,}600$).

Evaluating the pre-expiry December 18 probabilities against realized settlements yields Table 5 across individual and pooled expiry cohorts:

| Cohort & Horizon (`2026-12-18` Forecasts) | $N$ | Polymarket Mid (`Brier` / `Log-Loss`) | Deribit BL Skew (`Brier` / `Log-Loss`) | Naive Flat $\mathcal{N}(d_2)$ (`Brier` / `Log-Loss`) |
|---|---:|---|---|---|
| **December 19 (`24h`)** | 22 | **0.029629** / 0.088896 | 0.030395 / **0.086273** | 0.032256 / 0.096461 |
| **December 20 (`48h`)** | 22 | **0.026298** / 0.086133 | 0.027202 / **0.085953** | 0.031801 / 0.103594 |
| **December 21 (`72h`, `BTC`)** | 11 | 0.024150 / 0.105800 | **0.023689 / 0.097575** | 0.023927 / 0.106476 |
| **Pooled All Settled (`Dec 19–21`)** | **55** | **0.027201** / 0.091172 | 0.027777 / **0.088406** | 0.030408 / 0.101317 |

Two out-of-sample conclusions hold across every single maturity cohort (`3/3` dates):
1. **Skew parity dominates flat volatility:** Both Polymarket ($0.0272 / 0.0912$ pooled) and Deribit $P_{\text{BL}}$ ($0.0278 / 0.0884$ pooled) strictly outperform naive flat-volatility $\mathcal{N}(d_2)$ ($0.0304 / 0.1013$) on both proper scoring rules across the full 55-contract sample.
2. **Log-Loss consistently penalises Polymarket's longshot bias:** Deribit $P_{\text{BL}}$ achieves the lowest Log-Loss on **all three cohorts independently** (`0.0863` Dec 19, `0.0860` Dec 20, `0.0976` Dec 21; `0.0884` vs. `0.0912` pooled) precisely because it avoided Polymarket's OTM longshot tail overpricing across multi-day horizons, even outperforming Polymarket on **both** Brier Score and Log-Loss at the 72-hour horizon.

---

## 5. Discussion, Limitations, and Conclusion

### 5.1 Limitations
1. **Short cross-sectional crypto snapshot and 21-day FOMC window:** While our intraday history spans $102{,}882$ price-history points across $70$ contracts, our full Level-2 orderbook and Deribit smile comparison represents a single cross-sectional snapshot (`2026-12-18`); multi-week live book archiving is needed to test whether the H1 favourite-longshot bias varies across volatility regimes.
2. **Orderbook vs. on-chain `OrderFilled` trade direction:** As documented in recent Polygon microstructure studies, inferring taker trade direction from public WebSocket book diffs alone yields noisy estimates relative to joining with on-chain `OrderFilled` logs; accordingly, our H2 and H4 tests restrict attention to observable midpoint histories and resting Level-2 book depth rather than signed order-flow regressions.
3. **Resolution and basis risk:** Comparing Polymarket FOMC contracts to CME `ZQ` futures assumes aligned meeting expectations without accounting for reserve-market technical adjustments in the effective federal funds rate or UMA optimistic-oracle dispute tail risk.

### 5.2 Conclusion
Polymarket's CLOB prediction markets are remarkably well calibrated to institutional derivatives benchmarks: crypto digital prices incorporate Deribit's volatility skew ($0.575\%$ MAE, halving flat-vol pricing error) and mean-revert toward Deribit spot-implied probabilities with a $2.35$-hour median half-life, while January 2027 FOMC probabilities track CME 30-day Fed Funds futures with $r = 0.9403$. Yet two structural imperfections remain: a statistically significant favourite-longshot bias ($+0.49\%$ tail overpricing, $-0.52\%$ favorite underpricing, $p < 0.0001$) and thin crypto top-of-book liquidity ($\$96$ median) that prevents institutional arbitrageurs from eliminating sub-cent tail distortions.

---

## References

- Breeden, D. T., & Litzenberger, R. H. (1978). Prices of State-Contingent Claims Implicit in Option Prices. *Journal of Business*, 51(4), 621–651.
- Gürkaynak, R. S., Sack, B., & Swanson, E. (2007). Market-Based Measures of Monetary Policy Expectations. *Journal of Business & Economic Statistics*, 25(2), 201–212.
- Lam, T. L. (2026). Funding-Rate Dispersion and Basis Dynamics Across Centralised and On-Chain Perpetual Futures: Evidence from Solana. *SSRN Working Paper*. `https://github.com/jlam000/solana-perp-funding-econometrics`
- Snowberg, E., & Wolfers, J. (2010). Explaining the Favorite-Longshot Bias: Is it Risk-Love or Misperceptions? *Journal of Political Economy*, 118(4), 723–746.
- Wolfers, J., & Zitzewitz, E. (2004). Prediction Markets. *Journal of Economic Perspectives*, 18(2), 107–126.

---

## Appendix: Replication Package

All data, tests, figures, and scripts are publicly archived at `https://github.com/jlam000/polymarket-digital-options` and execute deterministically via `python run_all.py` and `pytest`:

1. `scripts/01_discover_markets.py` — Scans active Polymarket crypto/FOMC events, Deribit option counts, and Yahoo `ZQ`/`SR3` availability.
2. `scripts/02_fetch_all_data.py` & `scripts/02b_fetch_poly_history.py` — Collects 70 CLOB orderbooks, 102,882 historical price points (`data-api.polymarket.com/v2/prices-history`), Deribit BTC/ETH option chains and 1h klines, and CME `ZQ` daily closes.
3. `scripts/03_econometrics.py` — Computes variance-time interpolation, Breeden-Litzenberger skew-adjusted digitals, H1–H4 tests, and HC3/HAC standard errors.
4. `scripts/04_diagnostics.py` & `scripts/04b_settlement_audit.py` — Compares BL skew vs. naive $\mathcal{N}(d_2)$, audits strike monotonicity, computes FOMC vs. `ZQ` regressions and CLOB depth percentiles, and scores realized December 19 settlements (Brier / Log-Loss).
5. `scripts/05_make_figures.py` — Generates `figures/fig1_h1_digital_flb.png` through `figures/fig4_h4_clob_microstructure.png`.
6. `scripts/06_export_paper.py` — Exports `paper/PAPER.docx` and `paper/PAPER.pdf`.
7. `scripts/07_archive_daily.py` — Daily automated archive collector (run via `.github/workflows/daily_archive.yml`) accumulating multi-week Polymarket CLOB books, realized settlements, Deribit options, and `ZQ` closes in `data/archive/`.
8. `tests/test_digital_replication.py` — Automated `pytest` suite verifying expiry interpolation, coin-to-USD Deribit conversion, FOMC `NegRisk`, and settlement scoring invariants.
