"""Etap 166: dane S&P 500: aktualny skład z Wikipedii (Date added) i miesięczne OHLC yfinance 1990-2026."""
import io, requests, pandas as pd, yfinance as yf, warnings; warnings.filterwarnings('ignore')
h = {'User-Agent': 'Mozilla/5.0 (research script)'}
html = requests.get('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies', headers=h, timeout=60).text
cur = pd.read_html(io.StringIO(html))[0]; cur['t'] = cur.Symbol.str.replace('.', '-', regex=False)
cur[['t', 'Security', 'GICS Sector', 'Date added']].to_csv('sp500_obecny.csv', index=False)
tk = sorted(cur.t.unique()) + ['^GSPC']
d = yf.download(tk, start='1990-01-01', interval='1mo', auto_adjust=False, progress=False, group_by='ticker', threads=True)
rows = []
for t in tk:
    try: x = d[t].dropna(subset=['Close']).copy()
    except KeyError: continue
    if len(x) < 24: continue
    x['t'] = t; x['ym'] = x.index.to_period('M').astype(str); rows.append(x.reset_index(drop=True))
O = pd.concat(rows); O = O[['t', 'ym', 'Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']]
O.to_parquet('ohlc_sp500_30.parquet'); print(O.shape, O.t.nunique(), O.groupby('t').ym.min().describe())
print((O.groupby('t').ym.min() <= '1996-01').sum(), 'tickerów z danymi od 1996')
