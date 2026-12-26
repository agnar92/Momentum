# Trend-following and momentum rules for individual stocks and equity indices

Method note: ~12 web calls. Search returned mostly abstracts and secondary summaries. Several primary pages (SSRN, Alpha Architect, Ritholtz) returned 403. Exact parameters I recall from training but could NOT verify in this session are listed under "Gaps" and marked UNVERIFIED. Treat them as hypotheses to check against the papers before coding.

## Q1. Which rules are documented, with exact formulas and parameters?

### Takeaway
Core rule families found: Faber 10-month SMA, Brock et al. MA/trading-range break, absolute/dual momentum (Antonacci), time-series momentum (Moskowitz-Ooi-Pedersen; Hurst-Ooi-Pedersen), cross-sectional momentum (Jegadeesh-Titman), 52-week-high (George-Hwang), Zakamulin MA variants. Only some parameters could be confirmed from sources in this session; the rest are in Gaps as UNVERIFIED.

### Cited Findings
- Faber (2007, J. Wealth Management): a 10-month moving-average timing rule gives equity-like returns with bond-like volatility and drawdowns across asset classes. Robust to 6-, 8- and 12-month lookbacks per one summary; more asset classes raised return from ~9.8% to ~11.3% with small volatility rise (context of figures not confirmed). Original data through 2005, extended through 2008; 2018 JPM update exists — [Alpha Architect / Swedroe summaries via search](https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/); [etf.com Swedroe](https://www.etf.com/sections/index-investor-corner/swedroe-why-financial-trends-persist); paper on [SSRN 962461 (unofficial copy)](https://www.scribd.com/doc/116881446/SSRN-id962461)
- Brock, Lakonishok, LeBaron (1992): moving-average and trading-range-break rules on Dow Jones Index 1897–1986. Practitioner summary: best rule 50-day MA; a 1% band improved rules across the board (200-day result and exact band details not confirmed) — [Alpha Architect summary](https://alphaarchitect.com/2014/08/old-school-academics-on-moving-average-rules-remarkable/); [paper record](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:5:p:1731-64)
- Antonacci absolute momentum: asset must beat cash over the lookback (6, 10 or 12 months); usual hurdle = 3-month T-bill return over the same window, 0% as alternative; checked monthly. Combining absolute and relative momentum gives best results; absolute momentum mainly reduces volatility/drawdown more than relative momentum adds return — [Antonacci paper](https://c.mql5.com/forextsd/forum/207/Absolute%20Momentum%20-%20A%20Simple%20Rule-Based%20Strategy%20and%20Universal%20Trend-Following%20Overlay.pdf); [TradingView implementation](https://www.tradingview.com/script/VQitbpmM/)
- Time-series momentum (Moskowitz-Ooi-Pedersen): rule is sign of past 12-month return; position sizes inversely proportional to realised volatility; target vol ~40% vs avg vol ~19% (≈2× leverage) per one secondary source only — [CME Group summary](https://www.cmegroup.com/content/dam/cmegroup/education/files/improving-time-series-momentum-strategies.pdf); [Alpha Architect](https://alphaarchitect.com/2016/12/time-series-momentum-volatility-scaling-and-crisis-alpha/); paper: [SSRN 2089463](https://papers.ssrn.com/abstract=2089463)
- Hurst-Ooi-Pedersen (JPM 2017): 67 markets (commodities, equity indices, bonds, currencies), Jan 1880–Dec 2016; equal-weighted combination of 1-, 3- and 12-month TSMOM; positive average returns in each decade; performed well in 8 of the 10 largest 60/40 drawdown periods; target vol 10%; gross and net-of-cost results reported — [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing); [Alpha Architect](https://alphaarchitect.com/2018/02/08/time-series-momentum-aka-trend-following-the-historical-evidence/); a secondary source mentions drawdowns up to 25% over extended periods
- George-Hwang (2004) 52-week high: rank stocks by price ÷ 52-week high; winners = top 30%, equal weighted; US 1963–2001, ~0.45%/month; nearness to the 52-week high predicts better than past returns, no long-run reversal — [Alpha Architect](https://alphaarchitect.com/2014/11/11/the-secret-to-momentum-is-the-52-week-high/); [paper](https://www.bauer.uh.edu/tgeorge/papers/gh5-paper.pdf)
- Jegadeesh-Titman (1993): winners over past 6 months beat losers by ~1%/month over next 6–12 months (another source says ~1.2%) — [Alpha Architect 52-week-high article](https://alphaarchitect.com/2014/11/11/the-secret-to-momentum-is-the-52-week-high/) and [Rotterdam thesis](https://thesis.eur.nl/pub/35581/Staak-D.-van-der-372681-.pdf)
- Zakamulin: studies MA rules on monthly index data (S&P Composite and other US series, 155 years); book "Market Timing with Moving Averages" — [SSRN 2677212](https://papers.ssrn.com/abstract=2677212); [CXO summary](https://www.cxoadvisory.com/technical-trading/long-run-moving-average-horse-race-for-timing-the-u-s-stock-market); [Springer 2014](https://link.springer.com/article/10.1057/jam.2014.25)

### Inferences
- Faber and Antonacci absolute momentum are both monthly, binary in/out rules on the month-end close, so directly codable on monthly data; absolute momentum with 10 months ≈ Faber SMA with 10 months in spirit but they are different formulas (return sign vs price vs average).
- Volume is not used by any rule found; all are price-only.

### Gaps
- UNVERIFIED (from training memory, check before coding): Faber: invest when month-end close > 10-month SMA of month-end closes, else cash (T-bills), evaluated monthly, 1973–2005 for US stocks. Jegadeesh-Titman 12-1: rank on return from t−12 to t−2 (skip last month), hold winners/losers decile 1–12 months. Brock et al.: variable MA (1-50, 1-150, 1-200, 5-150, 2-200 days), fixed-length-hold, 0% and 1% band; trading-range break over 50/150/200 days. Donchian/turtle: breakout of N-day high (20/55), exit at 10/20-day low. Zakamulin's rule families: price-vs-MA, MA crossover (short/long), momentum (return over n months > 0), with MA types SMA/EMA/weighted.
- Primary text of Donchian/Turtle rule not sourced; no academic source for it found in this session.
- Clare, Seaton, Smith, Thomas (momentum/trend following papers): search returned nothing; not covered.
- Exact Antonacci GEM parameters (US/ex-US/aggregate bonds, 12-month, T-bill hurdle) not verified from primary source.

## Q2. Out-of-sample results and critical papers

### Takeaway
Long-sample evidence (Hurst et al., Faber) is supportive for diversified, multi-asset trend following, but for single equity indices and technical rules the literature is sceptical: edge concentrated in early samples, disappears after data-snooping correction in later periods, and low transaction costs wipe out gains.

### Cited Findings
- Sullivan-Timmermann-White (JF 1999): expanded BLL's 26 rules into a large universe, 100 years of DJIA, White Reality Check bootstrap; BLL's results sustained after snooping adjustment in the original sample but rules did not perform in the later 1987–1996 period — [paper](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf); [econpapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:5:p:1647-1691)
- Ready (2002) finds BLL profits spurious (different adjustment); Bessembinder-Chan (1998) argue transaction costs offset BLL profits; Urquhart-type study finds MA predictability diminished over 1987–2013 in three markets — [Urquhart et al.](https://eprints.soton.ac.uk/377140/1/Urquhart_How.pdf) (as summarised in search result)
- Bajgrowicz-Scaillet (JFE 2012): false-discovery-rate control on DJIA daily data 1897–2011 (working paper 1897–2008); investor could not have picked future best rules ex ante (persistence tests); even in-sample performance fully offset by low transaction costs — [JFE record](https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491); [paper](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf)
- Zakamulin (SSRN 2677212, 155-year data): no statistically significant evidence that MA timing beats the market in the second half of the sample; changing weighting function or OOS scheme did not help; case for timing rests mostly on 1860–1942; Sharpe ratio beat buy-and-hold in full sample and subperiods because volatility fell more than mean; best-rule performance overstated by data snooping; realistic transaction costs → performance "highly overstated" in his JAM-type work; OOS outperformance very uneven in time — [SSRN](https://papers.ssrn.com/abstract=2677212); [CXO](https://www.cxoadvisory.com/technical-trading/long-run-moving-average-horse-race-for-timing-the-u-s-stock-market); [Zakamulin OOS app](https://rstudio.uia.no/shiny/valeriz/oos-test/)
- 2023 study (23 developed + 18 emerging indices, 6,406 rules, SPA test): few rules beat the index in developed markets; most lose edge after modest transaction costs — [Springer, Financial Markets and Portfolio Management](https://link.springer.com/content/pdf/10.1007/s11408-023-00433-2.pdf)
- Kim-Tse-Wald: TSMOM results largely driven by volatility scaling (risk parity) rather than momentum; unscaled TSMOM and buy-and-hold have similar cumulative returns — via [Alpha Architect summary](https://alphaarchitect.com/2016/12/time-series-momentum-volatility-scaling-and-crisis-alpha/)
- Antonacci replications: a South African study found superior risk-adjusted returns but a vast range of underperformance across variants — [UCT](https://open.uct.ac.za/server/api/core/bitstreams/edf34055-a6af-4ea5-b880-2151ea6aaa9a/content); evidence is mostly blogs/theses, not peer-reviewed tests of GEM

### Inferences
- Pattern across sources: MA/trend rules cut drawdown and volatility (Sharpe gain) but typically do not raise return versus buy-and-hold; this matches the user's own finding that Ichimoku/Keltner/MA exits lower DD at the cost of CAGR.
- A rule chosen as best from a grid on 2012–26 data is exposed to exactly the snooping and persistence problem described by Bajgrowicz-Scaillet and Zakamulin; use single pre-registered rules (Faber 10m, 12m TSMOM) as the primary tests, grids only with a deflation correction.
- Survivorship: no source in this session quantified it for MA rules; it is a known bias for current-constituent universes, but the size is not documented here.

### Gaps
- Exact post-2000 performance numbers for Faber's rule (2018 update) not retrieved.
- Faber out-of-sample after 2008 numbers not retrieved (SSRN page blocked).
- Transaction-cost break-even levels per paper not retrieved.
- Survivorship-bias quantification for trend rules not found.

## Q3. Rules on individual stocks; momentum crashes and fixes

### Takeaway
Cross-sectional stock momentum (Jegadeesh-Titman, George-Hwang) is documented but crashes in "panic" states; volatility-scaled or state-conditioned versions (Barroso-Santa-Clara, Daniel-Moskowitz) fix most of it. Time-series trend rules on single stocks are less documented in what I found.

### Cited Findings
- Daniel-Moskowitz (JFE 2016, "Momentum Crashes"): crashes occur in "panic" states — after market declines, when market volatility is high — contemporaneous with market rebounds; losers behave like written call options in bear markets; dynamic weighting by forecast of momentum's mean and variance approximately doubles alpha and Sharpe of static momentum — [NBER w20439](https://www.nber.org/papers/w20439); [Chicago Booth Review](https://www.chicagobooth.edu/review/understanding-momentum-crashes)
- Barroso-Santa-Clara (JFE 2015, "Momentum has its moments"): momentum risk is highly variable and predictable; scaling exposure by realised volatility virtually eliminates crashes and nearly doubles Sharpe; secondary source: Sharpe 0.53 → 0.97, 1927–2011, raw momentum 14.5%/yr; turnover about the same — [JFE record](https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:111-120); [ETF.com](https://www.etf.com/node/94292.md) (Sharpe figures not confirmed in the paper's abstract)
- Later work: volatility scaling mainly beneficial for momentum portfolios, much less clear for other anomalies — [Bianchi et al. 2022](https://strathprints.strath.ac.uk/90217/1/Bianchi-etal-SSRN-2022-Taming-momentum-crashes.pdf)
- George-Hwang 52-week-high is a stock-level rule using price ÷ 52w high (see Q1) — [paper](https://www.bauer.uh.edu/tgeorge/papers/gh5-paper.pdf)

### Inferences
- Implementable fixes on monthly data: (a) scale the momentum book by trailing ~6-month realised volatility of the momentum portfolio's daily/monthly returns (needs the portfolio's own return series); (b) switch off or cut exposure when the market is in a bear state (e.g. market below its 12-month return / 10-month SMA) combined with high volatility — this is the Daniel-Moskowitz "panic state" idea in simplified form.
- User's CEM10 (momentum + market filter SPY SMA 12) is already close to the market-state filter fix.

### Gaps
- Daniel-Moskowitz exact forecasting regression (bear-market indicator × market variance) and parameters not retrieved; UNVERIFIED memory: bear indicator = past 24-month market return < 0; variance forecast from 126-day daily momentum-portfolio volatility.
- Barroso-Santa-Clara UNVERIFIED memory: scale = target vol (12%) ÷ 6-month realised daily vol of the WML portfolio.
- Time-series (absolute) trend rules applied to single stocks (not indices): no primary academic study found in this session.
- Monthly OHLC-based channel rules (Donchian) on stocks: no academic source found.
