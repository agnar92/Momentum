"""Etap 156b: krzywa kapitału i obsunięcie portfela z pullbacków (SMA 10/20/40), 10 miejsc po 1/10 wartości portfela, koszt 0,1 %/stronę."""
import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d68_pullback.py')
D, full, spy = G['D'], G['full'], G['spy']
A = full['Adj Close'].unstack(0).ffill(limit=4); C = full['Close'].unstack(0).ffill(limit=4)
weeks = sorted(set(D.Date)); weeks = [w for w in A.index if '2012-01-01' <= str(w.date()) <= '2026-09-30']
def sim(mn, L, N=10, cost=0.001):
    E = D[D[mn] & D[f'ev{L}'] & D[f'tr{L}']].sort_values(['Date', 'm26'], ascending=[True, False])
    ev = {w: g.t.tolist() for w, g in E.groupby('Date')}
    S = full[f's{L}'].unstack(0)
    cash = 1.0; pos = {}; eq = []; sold = 0
    for i, w in enumerate(weeks):
        for t, p in list(pos.items()):  # wyjście: zamknięcie < SMA lub 52 tyg.
            if np.isnan(A.at[w, t]): continue
            if C.at[w, t] < S.at[w, t] or i - p['i'] >= 52:
                cash += p['q'] * A.at[w, t] * (1 - cost); del pos[t]
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        for t in ev.get(w, []):
            if t in pos or len(pos) >= N or np.isnan(A.at[w, t]): continue
            amt = min(val / N, cash)
            if amt <= 0: continue
            pos[t] = {'q': amt * (1 - cost) / A.at[w, t], 'i': i}; cash -= amt
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        eq.append(val)
    return pd.Series(eq, index=weeks)
def st(e):
    r = e.pct_change().dropna(); y = len(e) / 52
    dd = (e / e.cummax() - 1)
    return dict(CAGR=(e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1, vol=r.std() * 52 ** .5, DD=dd.min(), Sharpe=r.mean() / r.std() * 52 ** .5)
sp = spy.reindex(weeks).ffill(); sp = sp / sp.iloc[0]
res = {}
for mn, L in [('m1', 10), ('m1', 20), ('m2', 10), ('m2', 20), ('m2', 40)]:
    e = sim(mn, L); res[f'{mn} SMA{L}'] = e
res['SPY'] = sp
rows = []
for k, e in res.items():
    s = st(e); h1 = e[e.index.year <= 2018]; h2 = e[e.index.year >= 2019]
    s['CAGR 12-18'] = (h1.iloc[-1] / h1.iloc[0]) ** (52 / len(h1)) - 1; s['CAGR 19-26'] = (h2.iloc[-1] / h2.iloc[0]) ** (52 / len(h2)) - 1
    dd = e / e.cummax() - 1; s['DD data'] = str(dd.idxmin().date()); rows.append((k, s))
T = pd.DataFrame({k: s for k, s in rows}).T
for c in ['CAGR', 'vol', 'DD', 'CAGR 12-18', 'CAGR 19-26']: T[c] = (T[c].astype(float) * 100).round(1)
T['Sharpe'] = T.Sharpe.astype(float).round(2); print(T.to_string())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for k, e in res.items():
    ax[0].plot(e.index, e, label=k, lw=2.2 if k == 'SPY' else 1.2, color='k' if k == 'SPY' else None); ax[1].plot(e.index, (e / e.cummax() - 1) * 100, lw=1.2, color='k' if k == 'SPY' else None)
ax[0].set_yscale('log'); ax[0].set_title('Krzywa kapitału (start = 1, skala log)'); ax[0].legend(); ax[1].set_title('Obsunięcie od szczytu, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r204_krzywa.png', dpi=110)
