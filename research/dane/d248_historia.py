"""Etap 242: miesięczne kursy od debiutu (Yahoo, z dywidendami) dla spółek z uniwersum -> historia242.parquet."""
import pandas as pd
import yfinance as yf
u = pd.read_parquet('uniwersum178.parquet'); T = sorted(set(u[u.kap >= 8e9].t)); o = []; print(len(T))
for i in range(0, len(T), 120):
    d = yf.download([t.replace('.', '-') for t in T[i:i + 120]], period='max', interval='1mo', auto_adjust=True, progress=False, group_by='ticker', threads=True)
    for t in T[i:i + 120]:
        y = t.replace('.', '-')
        if y in d.columns.get_level_values(0):
            c = d[y]['Close'].dropna()
            if len(c) > 12: o.append(pd.DataFrame(dict(t=t, m=c.index.strftime('%Y-%m'), c=c.values.astype('float32'))))
r = pd.concat(o); r.to_parquet('historia242.parquet', index=False, compression='zstd'); print(r.t.nunique(), r.shape, r.groupby('t').m.min().str[:4].astype(int).describe().to_dict())
