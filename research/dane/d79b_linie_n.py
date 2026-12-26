"""Etap 162: każda linia Ichimoku z osobna, miesięcznie, top 50. Protokół: etap 162."""
import sys, numpy as np, pandas as pd
NN = int(sys.argv[1])
O = pd.read_parquet('ohlc_top100.parquet'); O['ym'] = pd.PeriodIndex(O.ym, freq='M'); O = O.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
H = O.pivot(index='ym', columns='t', values='High'); L = O.pivot(index='ym', columns='t', values='Low'); C = O.pivot(index='ym', columns='t', values='Close'); A = O.pivot(index='ym', columns='t', values='Adj Close')
mid = lambda k: (H.rolling(k).max() + L.rolling(k).min()) / 2
ten, kij, b52 = mid(9), mid(26), mid(52); sa = (ten + kij) / 2
lin = {'Tenkan (9)': ten, 'Kijun (26)': kij, 'Span A wysunięta 26': sa.shift(26), 'Span B wysunięta 26': b52.shift(26), 'Span A niewysunięta': sa, 'Span B niewysunięta': b52}
sig = {k: (C > v) & v.notna() for k, v in lin.items()}; sig['Chikou (cena > cena sprzed 26)'] = (C > C.shift(26)) & C.shift(26).notna()
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= NN]
la = {int(y): list(g.t) for y, g in U.groupby('rok')}; lista = {y: [t for t in v if t in A.columns] for y, v in la.items()}
R = A.pct_change(fill_method=None); months = [m for m in A.index if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
def run(sg, var, bh=False, cost=0.001):
    wp = pd.Series(dtype=float); out = {}
    for m in months:
        lst = lista[m.year]; s = pd.Series(1.0, index=lst) if bh else (sg.loc[m - 1, lst] & A.loc[m - 1, lst].notna()).astype(float)
        w = s / len(lst) if (bh or var == 'A') else (s / s.sum() if s.sum() > 0 else s)
        ret = float((w * R.loc[m, lst].fillna(0)).sum()); idx = wp.index.union(w.index)
        turn = float((w.reindex(idx).fillna(0) - wp.reindex(idx).fillna(0)).abs().sum()); out[m] = (ret - cost * turn, w.sum()); wp = w
    return pd.DataFrame(out, index=['r', 'exp']).T
def stats(r, exp=None):
    e = (1 + r).cumprod(); y = len(r) / 12; h = lambda s: (np.prod(1 + s) ** (12 / len(s)) - 1) * 100
    return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, vol=r.std() * 12 ** .5 * 100, DD=(e / e.cummax() - 1).min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5,
                c1=h(r[[m.year <= 2018 for m in r.index]]), c2=h(r[[m.year >= 2019 for m in r.index]]), wrynku=exp.mean() * 100 if exp is not None else np.nan)
bh = run(None, 'A', bh=True); rows = {'Koszyk top 50 (kup i trzymaj)': stats(bh.r, bh.exp)}; resA = {'Koszyk top 50': bh}
for k, sg in sig.items():
    for v in ('A', 'B'):
        d = run(sg, v); rows[f'{k} {v}'] = stats(d.r, d.exp)
        if v == 'A': resA[k] = d
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY; spr = sp.pct_change().reindex(months); rows['SPY'] = stats(spr)
T = pd.DataFrame(rows).T; pd.set_option('display.width', 200); print('N =', NN, 'pokrycie slotów %.0f %%' % (100*np.mean([len(lista[y])/len(la[y]) for y in lista]))); print(T.round(2).to_string())
tr_rows = {}
for k, sg in sig.items():
    tr = []
    for t in sorted(set(sum(lista.values(), []))):
        on = False
        for m in months:
            if t not in lista[m.year]: on = False; continue
            s_ = bool(sg.at[m - 1, t]) if t in sg.columns else False
            if s_ and not on: on = True; p0 = m - 1
            elif not s_ and on: on = False; tr.append((A.at[m - 1, t] / A.at[p0, t] - 1, (m - 1 - p0).n))
    tr = pd.DataFrame(tr, columns=['z', 'mies']).dropna(); tr_rows[k] = dict(n=len(tr), sr=tr.z.mean() * 100, med=tr.z.median() * 100, wygr=(tr.z > 0).mean() * 100, czas=tr.mies.mean())
print(pd.DataFrame(tr_rows).T.round(1).to_string())
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r210_linie_top%d.csv'%NN+''); pd.DataFrame(tr_rows).T.round(1).to_csv('/home/user/Momentum/research/wyniki/r210_linie_transakcje_top%d.csv'%NN+'')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7.5), sharex=True); resA['SPY'] = pd.DataFrame({'r': spr.fillna(0)})
for k, d in resA.items():
    e = (1 + d.r).cumprod(); x = e.index.to_timestamp(); kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=2.2, color='k', ls='--') if 'Koszyk' in k else dict(lw=1.3)
    ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=7); ax[0].set_title('Krzywa kapitału (log), wariant A: 1/50 na spółkę, reszta gotówka'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r210_linie_top%d.png'%NN+'', dpi=110)
