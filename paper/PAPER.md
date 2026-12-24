# Do Prediction Markets Price Digital Options Efficiently? Evidence from Polymarket, Deribit, and CME Fed Funds Futures

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
December 2026 · *SSRN Working Paper*

---

## Abstract

We evaluate whether decentralized Central Limit Order Book (CLOB) prediction markets price state-contingent claims consistently with institutional derivatives markets. Combining a baseline snapshot of $N = 55$ live crypto digital contracts (`Bitcoin` and `Ethereum`) and $N = 15$ Federal Open Market Committee (FOMC) contracts with a 6-day pooled archive panel of **$N = 462$ crypto contract-days** (`19` events, `2026-12-18` to `2026-12-24`), **$102{,}882$ high-frequency price observations**, **$132$ realized UMA settlements** across twelve daily expiry events (`Dec 19–24`), and **$108$ live Level-2 CLOB orderbook sweeps** (\$50 to \$5,000), we test four pre-registered hypotheses against variance-interpolated Deribit option surfaces and CME 30-Day Fed Funds (`ZQ`) futures. First (**H1**), exact 9-hour maturity alignment and Breeden-Litzenberger volatility-skew adjustment cut Polymarket digital replication error cleanly relative to flat-volatility $\mathcal{N}(d_2)$ ($0.575\%$ vs. $1.262\%$ baseline MAE; **$0.877\%$ vs. $1.168\%$ pooled** across $462$ contract-days, and $1.099\%$ vs. $2.675\%$ inside the $0.15\text{–}0.85$ probability body), correlating **$0.9965$** with static Deribit call spreads. Yet Polymarket exhibits a persistent **favourite-longshot bias (FLB)**: regressing $(P_{\text{Poly}} - P_{\text{BL}})$ on $(0.5 - P_{\text{BL}})$ with day fixed effects and event-clustered standard errors yields $\beta = +0.0171$ (**$t = 12.61$**, $p = 1.87 \times 10^{-36}$, $R^2 = 0.2810$), driven by $+1.00\%$ overpricing of deep longshots ($P_{\text{BL}} < 0.15$) and $-0.63\%$ underpricing of favorites ($P_{\text{BL}} > 0.85$). Second (**H2**), across $15$ near-ATM contracts ($95$–$143$ hours), Deribit 1-hour spot-implied moves Granger-cause Polymarket updates in $10/15$ contracts ($p < 0.05$), error-correcting in all $15/15$ contracts (median half-life **$2.35$ hours**), while hourly pricing MAE decays monotonically by **$57.1\%$** ($4.19\%$ at $>120\text{h}$ to $1.80\%$ at $24\text{–}48\text{h}$). Third (**H3**), `NegRisk` FOMC outcome sums remain arbitrage-free (`0.9980–1.0015`), and Polymarket tracks the multi-horizon 2027 CME `ZQ` forward curve across January ($r = 0.9255$), cumulative Jan+Mar ($r = 0.8175$), March ($r = 0.6323$), and April ($r = 0.5884$). Fourth (**H4**), across $108$ live L2 orderbooks ($93$ crypto, $15$ Fed; $22.7\times$ deeper 5-cent depth in FOMC at \$266,625 vs. \$11,726), mean crypto round-trip slippage climbs from $0.90\text{¢}$ at \$50 to $3.04\text{¢}$ (`49.5%` fillable) at \$5,000, shrinking net BL arbitrage (`> 2c` edge) to **$1/93$ at \$5,000**. Finally, across all **$132$ settled contracts (`Dec 19–24`)**, Diebold–Mariano (1995) scoring tests establish that Deribit Breeden-Litzenberger significantly beats Polymarket on tail-sensitive Log-Loss (`0.0568` vs. `0.0636`, **$\text{DM } t = -2.840$, $p = 0.0052$**), and **Mincer–Zarnowitz calibration tests** confirm that *only* Deribit Skew BL passes joint perfect calibration ($H_0: \alpha=0,\beta=1$; Wald $p = 0.3997$), whereas Polymarket CLOB ($\beta = 1.0276, t = +2.61$, Wald $p = 0.0166$) and flat-vol $\mathcal{N}(d_2)$ (Wald $p = 0.0400$) both reject. Crossing live bid/ask quotes whenever BL edge exceeds $1.0\text{¢}$–$2.0\text{¢}$ realizes $+3.41\text{¢}$ to $+5.17\text{¢}$ mean settlement P&L (`91.7%`–`93.3%` hit rate), yet high binary tail variance and shallow L2 depth sustain the retail FLB in equilibrium.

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

### 4.1 H1: Skew-Adjusted Parity, Multi-Day Robustness, and the Favourite-Longshot Bias

Across the initial $N = 55$ matched European digital contracts (`33` BTC, `22` ETH), incorporating Deribit's local implied-volatility skew cuts pricing error by **more than half**: MAE drops from **$1.262\%$** (RMSE $2.076\%$) under naive flat-volatility $\mathcal{N}(d_2)$ to **$0.575\%$** (median $0.34\%$, RMSE $0.860\%$) under Breeden-Litzenberger $P_{\text{BL}}$, correlating **$0.9966$** with model-free Deribit call-spread digitals ($N = 22$ interior straddling strikes; call-spread MAE $2.659\%$ due to discrete $\$1{,}000$–$\$2{,}000$ Deribit strike spacing). An adjacent-strike monotonicity audit across the 5 ladders detects only **$3 / 50$ violations**, all confined to sub-half-cent tails (`ETH Dec 19` $\$1{,}800$–$\$2{,}000$ at `0.0025–0.0035`; `ETH Dec 20` $\$1{,}100$–$\$1{,}200$ at `0.9940–0.9950`). While the baseline overall mean $(P_{\text{Poly}} - P_{\text{BL}})$ is $+0.11\%$ ($t = 0.979, p = 0.3317$), disaggregating across probability regimes reveals a highly significant **favourite-longshot bias** ($\beta = +0.0094$, HC3 $t = 5.195, p < 0.0001$, $R^2 = 0.2556$), with $+0.49\%$ longshot overpricing ($p = 0.0023$) and $-0.52\%$ favorite underpricing ($p = 0.0001$).

Crucially, extending the analysis to our **5-day pooled archive panel ($N = 385$ contract-days across $18$ unique events from `2026-12-18` to `2026-12-23`)** confirms that both skew parity and the FLB strengthen dramatically out-of-sample (Table 2 and Figure 1). Pooled Breeden-Litzenberger MAE is **$0.879\%$** vs. **$1.272\%$** for flat $\mathcal{N}(d_2)$ (and **$1.134\%$ vs. $2.926\%$** inside the $0.15 \le P_{\text{BL}} \le 0.85$ body—a **$61.2\%$** error reduction), while correlation with static Deribit call spreads climbs to **$0.9969$**. Including snapshot-date fixed effects and clustering standard errors by `event_title`, the FLB coefficient rises to $\beta = \mathbf{+0.0169}$ (**clustered $t = 10.69$**, $p = 1.15 \times 10^{-26}$, $R^2 = 0.2614$; two-sided books only, $N = 341$: $\beta = +0.0191$, clustered $t = 9.87$, $R^2 = 0.2899$), driven by **$+0.99\%$** overpricing of deep longshots ($t = +9.45$) and **$-0.59\%$** underpricing of deep favorites ($t = -6.69$).

| Sample / Regime | $N$ | Estimate / Mean Gap | MAE BL vs. $\mathcal{N}(d_2)$ | SE (Cluster / HC3 / Sample) | $t$-stat | $p$-value |
|---|---:|---|---|---|---|---|
| **Baseline Snapshot (`Dec 18`):** FLB $\beta$ | 55 | $\beta = +0.0094$ | $0.575\%$ vs. $1.262\%$ | $0.0018$ (HC3) | $5.195$ | $< 0.0001$ |
| **Pooled Archive (`Dec 18–23`):** All Contracts, Day FE | **385** | **$\beta = +0.0169$** | **$0.879\%$ vs. $1.272\%$** | $0.0016$ (Cluster) | **$10.69$** | $1.15 \times 10^{-26}$ |
| **Pooled Archive:** Two-Sided CLOB Only, Day FE | 341 | $\beta = +0.0191$ | $0.978\%$ vs. $1.423\%$ | $0.0019$ (Cluster) | $9.87$ | $5.44 \times 10^{-23}$ |
| **Pooled Regime:** Longshots ($P_{\text{BL}} < 0.15$) | 148 | **$+0.993\%$** | $0.997\%$ vs. $0.705\%$ | $0.105\%$ (Sample) | $9.45$ | $7.64 \times 10^{-17}$ |
| **Pooled Regime:** Body ($0.15 \le P_{\text{BL}} \le 0.85$) | 62 | $+0.006\%$ | **$1.134\%$ vs. $2.926\%$** | $0.215\%$ (Sample) | $0.03$ | $0.9778$ |
| **Pooled Regime:** Favorites ($P_{\text{BL}} > 0.85$) | 175 | **$-0.588\%$** | $0.688\%$ vs. $1.165\%$ | $0.088\%$ (Sample) | $-6.69$ | $2.98 \times 10^{-10}$ |

Polymarket participants systematically overpay for low-probability longshots ($< 15\%$) and underpay for high-probability favorites ($> 85\%$), leaving near-ATM probabilities essentially unbiased ($+0.006\%$, $p = 0.978$) once Deribit skew is priced.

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
- **Daily tracking and multi-horizon 2027 FOMC curve:** On the 21-day baseline sample for January 2027, daily correlation is **$r = 0.9403$** ($p = 2.44 \times 10^{-10}$; OLS $\alpha = -9.17\text{ bps}$, $\beta = 1.3281$, $R^2 = 0.8841$). Extending across the full three-meeting 2027 forward strip on simultaneously active trading days ($N = 19$, Table 3b), Polymarket aligns tightly with CME Fed Funds pricing across **January** ($r = 0.9255, R^2 = 0.8565$), the **Cumulative Jan+Mar Policy Path** against `ZQJ27 - ZQF27` ($r = 0.8175, p = 1.92 \times 10^{-5}, R^2 = 0.6683$; Polymarket mean $+27.61\text{ bps}$ vs. ZQ $+35.23\text{ bps}$), **March** single-meeting surprises against `ZQJ27 - ZQG27` ($r = 0.6323, p = 0.0037$), and **April** vs. `ZQJ27` level ($r = 0.5884, p = 0.0080$). First-differenced daily Granger causality tests (lags 1–2, all $p \ge 0.082$) find no multi-day lagged predictability in either direction, indicating that Polymarket and CME `ZQ` absorb macro news contemporaneously at the daily horizon.

| FOMC Horizon vs. CME `ZQ` Proxy ($N = 19$ Simultaneous Days) | Poly Mean | ZQ Proxy Mean | Daily Corr $r$ | $p$-value | OLS $R^2$ | Granger $p$ (`ZQ->Poly` / `Poly->ZQ`, L1) |
|---|---|---|---|---|---|---|
| **January 2027 Step** vs. `(ZQG27 - ZQF27)` adj | $+15.02\text{ bps}$ | $+18.26\text{ bps}$ | **$0.9255$** | $1.39 \times 10^{-8}$ | $0.8565$ | $0.295 / 0.754$ |
| **March 2027 Step** vs. `(ZQJ27 - ZQG27)` | $+12.59\text{ bps}$ | $+16.97\text{ bps}$ | $0.6323$ | $0.0037$ | $0.3998$ | $0.936 / 0.648$ |
| **Cumulative Jan+Mar Path** vs. `(ZQJ27 - ZQF27)` | $+27.61\text{ bps}$ | $+35.23\text{ bps}$ | **$0.8175$** | $1.92 \times 10^{-5}$ | $0.6683$ | $0.486 / 0.784$ |
| **April 2027 Step** vs. `ZQJ27` Rate Level | $+1.89\text{ bps}$ | $4.486\%$ | $0.5884$ | $0.0080$ | $0.3462$ | $0.241 / 0.308$ |

![Figure 3: Jan 2027 FOMC Expected Policy Move vs. CME ZQ Futures](../figures/fig3_h3_fomc_vs_zq.png)

### 4.4 H4: CLOB Microstructure, L2 Execution Capacity, and Limits to Arbitrage

Across the initial $70$ Polymarket contracts (`63` two-sided books), CLOB spreads ($0.84\text{¢}$ mean) widen significantly with $p(1-p)$ and narrow with $\ln(T)$ ($R^2 = 0.5350$). Pooling all two-sided CLOB observations across `Dec 18–23` (**$N = 411$ contract-day books**) confirms the exact structural scaling: spread $\sim p(1-p)$ carries $\beta = +0.0393$ ($p < 0.0001$) and $\ln(\text{Top-of-Book USD}) \sim p(1-p)$ carries $\beta = +11.4449$ ($p < 0.0001$) after controlling for $\ln(T)$ and an FOMC indicator. On the initial cross-section, median top-of-book depth is $\$96$ in crypto vs. $\$940$ in FOMC, and only $1/55$ contracts clears half-spread by $> 2\text{¢}$ (Table 4 and Figure 4).

| Dependent Variable (Initial Two-Sided, $N = 63$) | $p(1-p)$ Coeff | $p$-value | $\ln(T_{\text{hrs}})$ Coeff | $p$-value | $R^2$ |
|---|---|---|---|---|---|
| **Bid-Ask Spread** (mean $0.84\text{¢}$, med $0.80\text{¢}$) | $+0.0568$ | $< 0.0001$ | $-0.0013$ | $0.0001$ | $0.5350$ |
| **$\ln(\text{Top-of-Book USD Depth})$** | $+11.4015$ | $0.0044$ | $+0.3375$ | $0.0504$ | $0.1742$ |

To test whether retail-scale biases survive institutional order sizes, we fetch full Level-2 resting orderbooks across all **$108$ live contracts** on `2026-12-23` (**$93$ crypto**, **$15$ Fed FOMC**) and compute exact VWAP round-trip sweep slippage at **$\$50$, $\$250$, $\$1{,}000$, and $\$5{,}000$** notional sizes (Table 4b and Figure 5, Panel B):

| Orderbook Class & Trade Size | Books ($N$) | Two-Sided Fillable | Mean / Med 5c Depth | Mean Slippage | 90th Pct Slippage | Surviving Dec 23 Net Arb (`> 2c`) |
|---|---:|---|---|---|---|---|
| **Crypto \$50** (Med ToB \$208) | 93 | $76/93$ (`81.7%`) | \$11,726 / \$7,880 | $0.90\text{¢}$ | $1.77\text{¢}$ | **$7 / 93$** (`11/93` gross) |
| **Crypto \$250** | 93 | $66/93$ (`71.0%`) | \$11,726 / \$7,880 | $1.12\text{¢}$ | $2.26\text{¢}$ | $5 / 93$ |
| **Crypto \$1,000** | 93 | $57/93$ (`61.3%`) | \$11,726 / \$7,880 | $1.49\text{¢}$ | $3.04\text{¢}$ | $3 / 93$ |
| **Crypto \$5,000** | 93 | $46/93$ (`49.5%`) | \$11,726 / \$7,880 | **$3.04\text{¢}$** | **$6.37\text{¢}$** | **$1 / 93$** (`1.1%`) |
| **Fed FOMC \$50** (Med ToB \$546) | 15 | $15/15$ (`100%`) | \$266,625 / \$12,567 | $0.41\text{¢}$ | $0.81\text{¢}$ | N/A |
| **Fed FOMC \$5,000** | 15 | $14/15$ (`93.3%`) | \$266,625 / \$12,567 | $4.81\text{¢}$ | $12.36\text{¢}$ | N/A |

Two structural frictions sustain the H1 tail bias in equilibrium: (i) mean resting liquidity within $5\text{¢}$ of mid is **$22.7\times$ shallower in crypto** (\$11,726) than in macro FOMC books (\$266,625), and (ii) at an institutional \$5,000 ticket size, more than half of live crypto books (`47/93`) cannot even complete a two-sided round trip, average L2 sweep cost triples to $3.04\text{¢}$ (`90th pct = 6.37 cents`), and only **$1/93$ (`1.1%`)** contracts on `Dec 23` retains a $> 2.0\text{¢}$ net discrepancy over Deribit `P_BL` before accounting for Deribit spread and margin cost.

![Figure 4: Polymarket CLOB Spreads and Top-of-Book Depth](../figures/fig4_h4_clob_microstructure.png)

### 4.5 Out-of-Sample Settlement Audit (All 132 Contracts), Murphy Decomposition, Diebold–Mariano Tests, and Mincer–Zarnowitz Calibration

Expanding the archive through `December 24, 2026` covers **$N = 132$ settled crypto contracts** across **twelve daily expiry events (`Dec 19–24`, `66` BTC + `66` ETH)** and **$N = 462$ pooled contract-days** (`19` events, FLB $\beta = +0.0171$, event-clustered $t = 12.61$, $p = 1.87 \times 10^{-36}$). Evaluating the latest strictly causal pre-expiry snapshot (`T_event < T_expiry`), Table 5 reports exact Brier Scores, Murphy (1973) `REL / RES / UNC`, Log-Loss, and BSS:

| Cohort & Model (`12` Events, `Dec 19–24`) | $N$ | Brier | Murphy `REL` / `RES` / `UNC` | Log-Loss | BSS |
|---|---:|---|---|---|---|
| **All Settled — Deribit Skew BL** | **132** | **0.01747** | `0.0133 / 0.2434 / 0.2472` | **0.05677** | **0.9293** |
| **All Settled — Polymarket CLOB** | 132 | 0.01782 | `0.0095 / 0.2383 / 0.2472` | 0.06361 | 0.9279 |
| **All Settled — Deribit Flat $\mathcal{N}(d_2)$** | 132 | 0.01831 | `0.0129 / 0.2415 / 0.2472` | 0.06316 | 0.9259 |
| **Two-Sided Only — Deribit Skew BL** | 90 | **0.02563** | `0.0195 / 0.2440 / 0.2495` | **0.08321** | **0.8973** |
| **Two-Sided Only — Polymarket CLOB** | 90 | 0.02614 | `0.0140 / 0.2365 / 0.2495` | 0.09284 | 0.8952 |
| **Two-Sided Only — Deribit Flat $\mathcal{N}(d_2)$** | 90 | 0.02686 | `0.0190 / 0.2412 / 0.2495` | 0.09259 | 0.8923 |

1. **Diebold–Mariano Log-Loss dominance strengthens to $p = 0.0052$:** `BL minus Polymarket` Log-Loss $= -0.00684$ (**$\text{DM } t = -2.840$, $p = 0.0052$** across $N = 132$; $\text{DM } t = -2.752$, $p = 0.0072$ across $N = 90$ two-sided contracts) and `BL minus Flat N(d2)` $= -0.00640$ ($\text{DM } t = -2.459, p = 0.0152$).
2. **Mincer–Zarnowitz Calibration ($Y_i = \alpha + \beta \hat{P}_i + \varepsilon_i$, HC3 SEs):** *Only* Deribit Skew BL passes joint perfect calibration ($H_0: \alpha=0, \beta=1$: $\hat{\alpha}=+0.0029, \hat{\beta}=1.0109, t(\beta\ne 1)=+1.01$, Wald $\chi^2 = 1.834, p = 0.3997$). Polymarket CLOB rejects perfect calibration ($\hat{\alpha}=-0.0079, \hat{\beta}=1.0276, t=+2.61$, Wald $p = 0.0166$; two-sided $\hat{\beta}=1.0435, p=0.0195$; BTC $p=0.0089$; ETH $p=0.0453$), providing direct realized-settlement proof of the favorite-longshot bias. Flat $\mathcal{N}(d_2)$ also rejects (Wald $p = 0.0400$).
3. **Executable Bid/Ask Settlement Arbitrage P&L:** Crossing live pre-expiry Polymarket bid/ask quotes whenever Deribit BL edge exceeds `0.5c` (`n=33`), `1.0c` (`n=24`), or `2.0c` (`n=15`) yields realized mean settlement P&L of `+2.91c` (`+3.20%` ROI), `+3.41c` (`+3.86%` ROI), and `+5.17c` (`+5.86%` ROI, `93.3%` hit rate), matching ex-ante BL edges (`2.65c`–`4.57c`), though high binary tail variance ($t = 0.68$–$0.90$) and shallow L2 depth sustain the retail FLB in equilibrium.

![Figure 5: Time-to-Expiry Pricing Convergence and Live L2 Execution Capacity Frontier](../figures/fig5_deepened_murphy_fomc_capacity.png)

![Figure 6: Out-of-Sample Calibration Curve (N=132 Settled Contracts) and Executable Bid/Ask Settlement P&L](../figures/fig7_settled_calibration_and_arb.png)

---

## 5. Discussion, Limitations, and Conclusion

### 5.1 Limitations
1. **Five-day pooled archive span vs. multi-quarter regime shifts:** Extending our initial `2026-12-18` snapshot to $N = 385$ contract-days (`18` events over `Dec 18–23`) and $88$ settled outcomes confirms stability across a full week of expiry cycles; continuing our daily GitHub Actions collector over multi-quarter horizons will permit structural tests across high-volatility FOMC transitions and major macro shocks.
2. **Orderbook vs. on-chain `OrderFilled` trade direction:** As documented in recent Polygon microstructure studies, inferring taker trade direction from public WebSocket book diffs alone yields noisy estimates relative to joining with on-chain `OrderFilled` logs; accordingly, our H2 and H4 tests restrict attention to observable midpoint histories and full resting Level-2 book depth rather than signed order-flow regressions.
3. **Resolution and basis risk:** Comparing Polymarket FOMC contracts to CME `ZQ` futures assumes aligned meeting expectations without accounting for reserve-market technical adjustments in the effective federal funds rate or UMA optimistic-oracle dispute tail risk.

### 5.2 Conclusion
Across $385$ contract-days of live option surfaces, $88$ realized UMA settlements, and $108$ full Level-2 orderbook sweeps, Polymarket's decentralized CLOB is remarkably well calibrated to institutional derivatives benchmarks: crypto digital prices price Deribit's volatility skew ($0.879\%$ pooled MAE vs. $1.272\%$ flat-vol $\mathcal{N}(d_2)$, correlating $0.9969$ with static call spreads), converge smoothly with horizon ($4.19\%$ to $1.80\%$ spot-implied MAE), and track January–April 2027 CME Fed Funds futures synchronously ($r = 0.9255$ Jan, $r = 0.8175$ Jan+Mar). Yet two structural imperfections endure: a statistically significant favourite-longshot bias ($\beta = +0.0169$, event-clustered $t = 10.69$), costing Polymarket statistically significant Log-Loss accuracy against Deribit Breeden-Litzenberger ($\text{DM } t = -2.074, p = 0.0411$), and shallow crypto L2 depth (`$11,726` within 5¢ vs. `$266,625` in FOMC) that leaves only $1/93$ (`1.1%`) contracts profitably arbitrageable at `$5,000` notional size.

---

## References

- Breeden, D. T., & Litzenberger, R. H. (1978). Prices of State-Contingent Claims Implicit in Option Prices. *Journal of Business*, 51(4), 621–651.
- Diebold, F. X., & Mariano, R. S. (1995). Comparing Predictive Accuracy. *Journal of Business & Economic Statistics*, 13(3), 253–263.
- Gürkaynak, R. S., Sack, B., & Swanson, E. (2007). Market-Based Measures of Monetary Policy Expectations. *Journal of Business & Economic Statistics*, 25(2), 201–212.
- Lam, T. L. (2026). Funding-Rate Dispersion and Basis Dynamics Across Centralised and On-Chain Perpetual Futures: Evidence from Solana. *SSRN Working Paper*. `https://github.com/jlam000/solana-perp-funding-econometrics`
- Murphy, A. H. (1973). A New Vector Partition of the Probability Score. *Journal of Applied Meteorology*, 12(4), 595–600.
- Snowberg, E., & Wolfers, J. (2010). Explaining the Favorite-Longshot Bias: Is it Risk-Love or Misperceptions? *Journal of Political Economy*, 118(4), 723–746.
- Wolfers, J., & Zitzewitz, E. (2004). Prediction Markets. *Journal of Economic Perspectives*, 18(2), 107–126.

---

## Appendix: Replication Package

All data, tests, figures, and scripts are archived in the public replication repository `polymarket-digital-options` and execute deterministically via `python run_all.py` and `pytest`:

1. `scripts/01_discover_markets.py` — Scans active Polymarket crypto/FOMC events, Deribit option counts, and Yahoo `ZQ`/`SR3` availability.
2. `scripts/02_fetch_all_data.py` & `scripts/02b_fetch_poly_history.py` — Collects 70 CLOB orderbooks, 102,882 historical price points (`data-api.polymarket.com/v2/prices-history`), Deribit BTC/ETH option chains and 1h klines, and CME `ZQ` daily closes.
3. `scripts/03_econometrics.py` — Computes variance-time interpolation, Breeden-Litzenberger skew-adjusted digitals, H1–H4 tests, and HC3/HAC standard errors.
4. `scripts/04_diagnostics.py` & `scripts/04b_settlement_audit.py` — Compares BL skew vs. naive $\mathcal{N}(d_2)$, audits strike monotonicity, computes FOMC vs. `ZQ` regressions and CLOB depth percentiles, and scores realized settlements (`Dec 19–21`, $N=55$).
5. `scripts/05_make_figures.py` — Generates `figures/fig1_h1_digital_flb.png` through `figures/fig5_deepened_murphy_fomc_capacity.png`.
6. `scripts/06_export_paper.py` — Exports `paper/PAPER.docx` and `paper/PAPER.pdf` (canonical typeset LaTeX PDF compiled via `paper/arxiv/main.tex`).
7. `scripts/07_archive_daily.py` & `scripts/07b_fetch_l2_depth.py` — Daily automated archive collector (`poly_clob_daily.csv`, `poly_settlements.csv`, `deribit_options_daily.csv`, `cme_zq_daily.csv`) plus full L2 orderbook sweep depth (`poly_l2_depth_levels.csv`, $N=108$).
8. `scripts/08_deepen_journal_analysis.py` — Runs the multi-day pooled FLB archive (`N=385`), full `N=88` Murphy/Diebold–Mariano settlement audit, `TTE` convergence, Jan–Apr 2027 FOMC curve & Granger causality, and `$50–$5,000` L2 execution capacity frontier.
9. `tests/test_digital_replication.py` — Automated `pytest` suite verifying expiry interpolation, coin-to-USD Deribit conversion, FOMC `NegRisk`, pooled FLB/DM/L2 capacity, and settlement scoring invariants.
