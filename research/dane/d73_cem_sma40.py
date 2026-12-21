"""Etap 157c: CEM5 / CEM10 z wyjściem pod tygodniową SMA 40 (jak GLB)."""
import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d71_ulepszenia.py')
cem, spy, A, C, Cw, weeks, lista = G['cem'], G['spy'], G['A'], G['C'], G['Cw'], G['G']['weeks'], G['lista']
M = G['M']; sm10 = M.rolling(10).mean(); r6 = M.pct_change(6)
S40 = Cw.rolling(40).mean(); sy = G['sy']; spsma = G['spsma']
mend = set(M.index)
def cem40(N, cost=0.001, th=0.30):
    cash = 1.0; pos = {}; eq = {}
    wk = pd.Series(weeks, index=weeks); me = wk.groupby(wk.index.to_period('M')).max()   # ostatni tydzień miesiąca
    lastw = {w: p.to_timestamp('M') for p, w in me.items()}
    for w in weeks:
        for t, p in list(pos.items()):
            if np.isnan(A.at[w, t]): continue
            if C.at[w, t] < S40.at[w, t]: cash += p * A.at[w, t] * (1 - cost); del pos[t]
        val = cash + sum(p * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        if w in lastw:
            m = lastw[w]
            if m in M.index and sy.get(m, np.nan) > spsma.get(m, np.nan):
                cand = []
                for t in lista.get(m.year, ()):
                    if t not in M.columns or t in pos or np.isnan(M.at[m, t]) or np.isnan(sm10.at[m, t]) or np.isnan(S40.at[w, t]): continue
                    if M.at[m, t] > sm10.at[m, t] and r6.at[m, t] > th and C.at[w, t] > S40.at[w, t]: cand.append((r6.at[m, t], t))
                for sc, t in sorted(cand, reverse=True):
                    if len(pos) >= N: break
                    amt = min(val / N, cash)
                    if amt <= 0: break
                    pos[t] = amt * (1 - cost) / A.at[w, t]; cash -= amt
        eq[w] = cash + sum(p * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
    return pd.Series(eq).resample('ME').last()
res = {'CEM5 (SMA10 mies.)': cem(N=5)[0], 'CEM5 wyjście SMA40 tyg.': cem40(5), 'CEM10 (SMA10 mies.)': cem(N=10)[0], 'CEM10 wyjście SMA40 tyg.': cem40(10)}
sp = spy.resample('ME').last(); res['SPY'] = sp[(sp.index >= '2012-01-31') & (sp.index <= '2026-09-30')]
ix = res['CEM10 (SMA10 mies.)'].index; rows = {}
for k in res:
    e = res[k].reindex(ix).ffill(); e = e / e.iloc[0]; res[k] = e
    r = e.pct_change().dropna(); dd = e / e.cummax() - 1; f = lambda s: (s.iloc[-1] / s.iloc[0]) ** (12 / len(s)) - 1
    rows[k] = dict(CAGR=f(e) * 100, vol=r.std() * 12 ** .5 * 100, DD=dd.min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5, c1=f(e[e.index.year <= 2018]) * 100, c2=f(e[e.index.year >= 2019]) * 100, w12=(e / e.shift(12) - 1).min() * 100, koniec=e.iloc[-1])
print(pd.DataFrame(rows).T.round(2).to_string())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for k, e in res.items():
    kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=1.6, ls='--' if 'SMA10' in k else '-')
    ax[0].plot(e.index, e, label=k, **kw); ax[1].plot(e.index, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].set_title('Krzywa kapitału (log)'); ax[0].legend(fontsize=8); ax[1].set_title('Obsunięcie od szczytu, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r205_cem_sma40.png', dpi=110)
