"""Etap 164: miesięczne OHLC (yfinance, bez korekty o dywidendy w Close, Adj Close osobno) dla unii top 500 2012-26."""
import pandas as pd, yfinance as yf
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
tk = sorted(U[U.r2 <= 500].t.unique()); out = []
for i in range(0, len(tk), 60):
    b = tk[i:i + 60]
    try: d = yf.download(' '.join(b), start='2005-01-01', interval='1mo', auto_adjust=False, progress=False, group_by='ticker', threads=True)
    except Exception as e: print('błąd', i, e); continue
    for t in b:
        try: x = d[t].dropna(subset=['Close']).reset_index().rename(columns={'Date': 'Date'}); x['t'] = t; out.append(x[['t', 'Date', 'Open', 'High', 'Low', 'Close', 'Adj Close']])
        except Exception: pass
    print(i, len(out), flush=True)
O = pd.concat(out); O['ym'] = pd.to_datetime(O.Date).dt.to_period('M').astype(str); O.to_parquet('ohlc_top500.parquet'); print(O.t.nunique(), 'z', len(tk))
