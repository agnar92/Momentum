"""Etap 160: Tenkan/Kijun i Kijun na miesięcznym, top 50. Protokół: etap 160."""
import numpy as np, pandas as pd
O = pd.read_parquet('ohlc_top100.parquet'); O['ym'] = pd.PeriodIndex(O.ym, freq='M'); O = O.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
H = O.pivot(index='ym', columns='t', values='High'); L = O.pivot(index='ym', columns='t', values='Low'); C = O.pivot(index='ym', columns='t', values='Close'); A = O.pivot(index='ym', columns='t', values='Adj Close')
tenkan = (H.rolling(9).max() + L.rolling(9).min()) / 2; kijun = (H.rolling(26).max() + L.rolling(26).min()) / 2
sigs = {'Kijun (cena > Kijun)': (C > kijun), 'Tenkan > Kijun': (tenkan > kijun)}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= 50]
lista_all = {int(y): list(g.t) for y, g in U.groupby('rok')}; lista = {y: [t for t in v if t in A.columns] for y, v in lista_all.items()}
print('pokrycie slotów: %.0f %%' % (100 * np.mean([len(lista[y]) / len(lista_all[y]) for y in lista])))
R = A.pct_change(fill_method=None); months = [m for m in A.index if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
def run(sig, var, cost=0.001, bh=False):
    wp = pd.Series(dtype=float); out = {}
    for m in months:
        lst = lista[m.year]; s = pd.Series(1.0, index=lst) if bh else sig.loc[m - 1, lst].astype(float).where(A.loc[m - 1, lst].notna() & tenkan.loc[m - 1, lst].notna() & kijun.loc[m - 1, lst].notna(), 0.0)
        w = s / len(lst) if (bh or var == 'A') else (s / s.sum() if s.sum() > 0 else s)
        if bh: w = s / len(lst)
        ret = float((w * R.loc[m, lst].fillna(0)).sum()); idx = wp.index.union(w.index)
        turn = float((w.reindex(idx).fillna(0) - wp.reindex(idx).fillna(0)).abs().sum()); out[m] = (ret - cost * turn, w.sum()); wp = w
    return pd.DataFrame(out, index=['r', 'exp']).T
def stats(r, exp=None):
    e = (1 + r).cumprod(); y = len(r) / 12; h = lambda s: (np.prod(1 + s) ** (12 / len(s)) - 1) * 100
    return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, vol=r.std() * 12 ** .5 * 100, DD=(e / e.cummax() - 1).min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5,
                c1=h(r[[m.year <= 2018 for m in r.index]]), c2=h(r[[m.year >= 2019 for m in r.index]]), w12=((1 + r).rolling(12).apply(np.prod) - 1).min() * 100, koniec=e.iloc[-1], wrynku=exp.mean() * 100 if exp is not None else np.nan)
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY; spr = sp.pct_change().reindex(months)
bh = run(None, 'A', bh=True); res = {'Koszyk top 50 (kup i trzymaj)': bh}
rows = {'Koszyk top 50 (kup i trzymaj)': stats(bh.r, bh.exp)}
for nm, sg in sigs.items():
    for v in ('A', 'B'): d = run(sg, v); res[f'{nm} {v}'] = d; rows[f'{nm} {v}'] = stats(d.r, d.exp)
rows['SPY'] = stats(spr); T = pd.DataFrame(rows).T; pd.set_option('display.width', 220); print(T.round(2).to_string())
for nm, sg in sigs.items():
    tr = []
    for t in sorted(set(sum(lista.values(), []))):
        on = False
        for m in months:
            if t not in lista[m.year]:
                if on: on = False
                continue
            s_ = bool(sg.at[m - 1, t]) if pd.notna(kijun.at[m - 1, t]) else False
            if s_ and not on: on = True; p0 = m - 1
            elif not s_ and on: on = False; tr.append((A.at[m - 1, t] / A.at[p0, t] - 1, (m - 1 - p0).n))
    tr = pd.DataFrame(tr, columns=['z', 'mies']).dropna(); print(nm, 'transakcje', len(tr), 'śr. %.1f %%' % (tr.z.mean() * 100), 'med %.1f %%' % (tr.z.median() * 100), 'wygr %.0f %%' % ((tr.z > 0).mean() * 100), 'czas %.1f mies.' % tr.mies.mean())
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r208_kijun.csv')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
res['SPY'] = pd.DataFrame({'r': spr.fillna(0)})
for k, d in res.items():
    if k.endswith(' B') and 'Kijun (' in k or k.endswith(' B') and 'Tenkan' in k: continue
    e = (1 + d.r).cumprod(); x = e.index.to_timestamp(); kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=1.7, ls='--' if 'Koszyk' in k else '-')
    ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=8); ax[0].set_title('Krzywa kapitału (log)'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r208_kijun.png', dpi=110)
