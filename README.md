# Fundamenta

Fundamenta is a Polish-language stock research app for **one investment method**: the method from the chapter „Inwestowanie aktywne w praktyce”. It looks for companies that have grown revenue and operating profit (EBIT) regularly for years, still have large room to grow, and trade at a price that is reasonable for that growth.

The app takes you through the method in eight steps, each with charts:

1. **Skaner**: revenue per share and EBIT per share 5Y CAGR, market capitalization, years with dividends.
2. **Historia wyników**: regular revenue and EBIT growth year after year, and operating leverage (a rising operating margin).
3. **Sprawozdania finansowe** (chapter „Jak czytać raporty finansowe”): the income statement from revenue to net profit, operating cash flow (CFO) vs net profit, FCF, debt ÷ equity and the current ratio. These are informational and do not change the verdict.
4. **Trend kursu**: a long-term uptrend over 3–5 years, with no fall of several tens of percent (unless the whole market fell).
5. **Biznes i przyszłość**: your own assessment, with checklists, LLM prompts and links to sources.
6. **Ryzyka**: a foreign competitor, regulation, currencies and image scandals.
7. **Wycena**: C/Z (P/E) on forecast profit compared with the growth rate, the payback table, and a ±30% channel around fair value.
8. **Kiedy sprzedawać**: 3–4 quarters without delivering results, or a valuation that is years ahead of value.

## Thresholds

| Criterion | GPW (book) | USA |
|---|---:|---:|
| Revenue per share, 5Y CAGR | ≥ 7% | ≥ 10% |
| EBIT per share, 5Y CAGR | ≥ 7% | ≥ 10% |
| Market capitalization | ≥ 300m PLN | ≥ 8bn USD |
| Years with payouts | ≥ 4 (dividend) | ≥ 4 (dividend or buyback) |

You can edit the thresholds in the scanner.

The engine is `momentum/metoda.py`, mirrored in `docs/js/metoda.js`.

## Data sources

- USA: Nasdaq stock list, SEC EDGAR/XBRL and Yahoo Finance (`python spolki.py`).
- GPW: BiznesRadar and Yahoo Finance (`python gpw.py`).

Both pipelines finish with `metoda.przelicz`. You can also recompute the method on existing data with `python -m momentum.metoda docs/data`.

## Run locally

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q && ruff check .
npm ci && npm test && npm run lint
cd docs && python3 -m http.server
```

This is an informational tool, not investment advice.
