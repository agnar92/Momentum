"""Etap 178: tygodniowe kursy (yfinance) dla uniwersum178 i S&P 500; odrzucone serie, które nie zgadzają się z EODHD (ticker przejęty przez inną spółkę)."""
import os, pandas as pd, numpy as np, yfinance as yf, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import d123_ceny as CE
T = sorted(pd.read_parquet('uniwersum178.parquet').t.unique()); R, _ = CE.zwroty(T); out = {}; zle = []
for i in range(0, len(T), 100):
    part = [t for t in T[i:i + 100]]
    d = yf.download([t.replace('.', '-') for t in part], start='2006-01-01', interval='1wk', auto_adjust=True, progress=False, threads=True)['Close']
    for t in part:
        y = t.replace('.', '-')
        if y not in d: continue
        s = d[y].dropna()
        if len(s) < 60: continue
        m = s.resample('ME').last().pct_change(); m.index = m.index.to_period('M'); a, b = m.align(R[t].dropna(), join='inner')
        ok = len(a.dropna()) >= 12 and a.corr(b) > .8
        if ok: out[t] = s
        else: zle.append(t)
    print(i + len(part), len(out), flush=True)
spx = yf.download('^GSPC', start='2005-01-01', interval='1wk', auto_adjust=True, progress=False)['Close'].squeeze().dropna(); out['^GSPC'] = spx
pd.to_pickle(out, os.environ.get('TYG', '/tmp/tyg178.pkl')); print('serie', len(out) - 1, 'z', len(T), 'niezgodne', len(zle))
