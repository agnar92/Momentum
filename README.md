# Fundamenta

Fundamenta is a Polish-language stock research app built around **one five-stage investment strategy**:

1. Initial screen — market size, liquidity, five-year revenue growth and EBITDA per share.
2. Business quality — margin trends, EPS stability and cyclicality.
3. Cash and balance sheet — leverage, interest coverage, operating cash conversion and free cash flow.
4. Valuation — historical PEG-H, DCF, historical P/E, EV/EBITDA and FCF yield. Valuation never improves the quality qualification.
5. Position management — normally 5–10% per company, one or two entry tranches, review after each report and exit when the investment thesis breaks.

## Market profiles

| Criterion | USA | GPW |
|---|---:|---:|
| Minimum market capitalization | 8bn USD | 300m PLN |
| Minimum average daily dollar volume | 10m USD | — |
| Revenue CAGR, 5Y | 7% | 7% |
| EBITDA per share CAGR, 5Y | 8% | 7% |
| Dividend history | 5 years preferred, not mandatory | 4 years required |

USA data is sourced from Finviz, SEC EDGAR/XBRL and Yahoo Finance. GPW data is sourced from BiznesRadar and Yahoo Finance. The two data pipelines remain separate, but both feed the same strategy engine in `momentum/strategia.py`.

Missing values are reported as unknown and are never treated as positive evidence. Sector-specific accounting models (banks, insurers and REITs) are not mixed into the standard universe.

## Run locally

- USA dataset: `python spolki.py`
- GPW dataset: `python gpw.py`
- Tests: `python -m pytest`
- JavaScript tests: `npm test`
- JavaScript lint: `npm run lint`

The static app is served from `docs/` and does not require a frontend build step.

## Important limitations

- EBITDA per share depends on available SEC depreciation/amortization tags or GPW EBITDA disclosures. Missing data remains unknown.
- The USA liquidity gate depends on the average-volume field supplied by Finviz.
- GPW thresholds are working assumptions and have not yet been validated by a sufficiently long historical backtest.
- PEG-H, DCF and historical P/E are decision-support tools, not automatic buy/sell signals.
