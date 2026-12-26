"""Etap 157d: CEM5 / CEM10 / SPY / QQQ (Nasdaq 100, ETF z dywidendami)."""
import runpy, io, contextlib, numpy as np, pandas as pd, yfinance as yf
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d71_ulepszenia.py')
cem, spy = G['cem'], G['spy']
q = yf.download('QQQ', start='2011-12-01', end='2026-10-05', interval='1mo', auto_adjust=False, progress=False)['Adj Close'].squeeze()
q.index = pd.to_datetime(q.index) + pd.offsets.MonthEnd(0); q.to_csv('qqq_miesieczne.csv')
res = {'CEM5': cem(N=5)[0], 'CEM10': cem(N=10)[0]}
sp = spy.resample('ME').last(); res['SPY'] = sp[(sp.index >= '2012-01-31') & (sp.index <= '2026-09-30')]; res['Nasdaq 100 (QQQ)'] = q
ix = res['CEM10'].index; rows = {}
for k in res:
    e = res[k].reindex(ix).ffill(); e = e / e.iloc[0]; res[k] = e
    r = e.pct_change().dropna(); dd = e / e.cummax() - 1; f = lambda s: (s.iloc[-1] / s.iloc[0]) ** (12 / len(s)) - 1
    rows[k] = dict(CAGR=f(e) * 100, vol=r.std() * 12 ** .5 * 100, DD=dd.min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5, c1=f(e[e.index.year <= 2018]) * 100, c2=f(e[e.index.year >= 2019]) * 100, w12=(e / e.shift(12) - 1).min() * 100, koniec=e.iloc[-1])
print(pd.DataFrame(rows).T.round(2).to_string())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for k, e in res.items():
    kw = dict(lw=2.4, color='k') if k == 'SPY' else (dict(lw=2, color='C1', ls='--') if 'Nasdaq' in k else dict(lw=1.8))
    ax[0].plot(e.index, e, label=k, **kw); ax[1].plot(e.index, (e / e.cummax() - 1) * 100, label=k, **kw)
ax[0].set_yscale('log'); ax[0].set_title('Krzywa kapitału (start = 1, log)'); ax[0].legend(); ax[1].set_title('Obsunięcie od szczytu, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r205_cem_qqq.png', dpi=110)
