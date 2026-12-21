"""Etap 161: Senkou Span B 52 tyg., tygodniowo, top 50. Protokół: etap 161."""
import numpy as np, pandas as pd
W = pd.read_parquet('tyg_top100.parquet'); W['Date'] = pd.to_datetime(W.Date); W['Date'] = W.Date - pd.to_timedelta(W.Date.dt.dayofweek, unit='D'); W = W.drop_duplicates(['t', 'Date'])
W = W[W.Date < W.Date.max()]
spy = W[W.t == 'SPY'].set_index('Date')['Adj Close']; W = W[W.t != 'SPY']
H = W.pivot(index='Date', columns='t', values='High'); L = W.pivot(index='Date', columns='t', values='Low'); C = W.pivot(index='Date', columns='t', values='Close'); A = W.pivot(index='Date', columns='t', values='Adj Close')
sb = (H.rolling(52).max() + L.rolling(52).min()) / 2
sig = {'Span B 52 (niewysunięty)': C > sb, 'Span B 52 (wysunięty o 26 tyg.)': C > sb.shift(26)}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= 50]
la = {int(y): list(g.t) for y, g in U.groupby('rok')}; lista = {y: [t for t in v if t in A.columns] for y, v in la.items()}
print('pokrycie slotów: %.0f %%' % (100 * np.mean([len(lista[y]) / len(la[y]) for y in lista])))
R = A.pct_change(fill_method=None); weeks = [w for w in A.index if '2012-01-01' <= str(w.date()) <= '2026-09-28']
def run(sg, var, bh=False, cost=0.001):
    wp = pd.Series(dtype=float); out = {}; prev_i = {w: A.index[A.index.get_loc(w) - 1] for w in weeks}
    for w in weeks:
        lst = lista[w.year]; p = prev_i[w]
        s = pd.Series(1.0, index=lst) if bh else (sg.loc[p, lst] & A.loc[p, lst].notna() & sb.loc[p, lst].notna()).astype(float)
        wt = s / len(lst) if (bh or var == 'A') else (s / s.sum() if s.sum() > 0 else s)
        ret = float((wt * R.loc[w, lst].fillna(0)).sum()); idx = wp.index.union(wt.index)
        turn = float((wt.reindex(idx).fillna(0) - wp.reindex(idx).fillna(0)).abs().sum()); out[w] = (ret - cost * turn, wt.sum()); wp = wt
    return pd.DataFrame(out, index=['r', 'exp']).T
def stats(r, exp=None):
    e = (1 + r).cumprod(); y = len(r) / 52; h = lambda s: (np.prod(1 + s) ** (52 / len(s)) - 1) * 100
    return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, vol=r.std() * 52 ** .5 * 100, DD=(e / e.cummax() - 1).min() * 100, Sharpe=r.mean() / r.std() * 52 ** .5,
                c1=h(r[r.index.year <= 2018]), c2=h(r[r.index.year >= 2019]), w12=((1 + r).rolling(52).apply(np.prod) - 1).min() * 100, koniec=e.iloc[-1], wrynku=exp.mean() * 100 if exp is not None else np.nan)
bh = run(None, 'A', bh=True); res = {'Koszyk top 50 (kup i trzymaj)': bh}; rows = {'Koszyk top 50 (kup i trzymaj)': stats(bh.r, bh.exp)}
for nm, sg in sig.items():
    for v in ('A', 'B'): d = run(sg, v); res[f'{nm} {v}'] = d; rows[f'{nm} {v}'] = stats(d.r, d.exp)
spr = spy.pct_change().reindex(weeks); rows['SPY'] = stats(spr); T = pd.DataFrame(rows).T
pd.set_option('display.width', 220); print(T.round(2).to_string())
for nm, sg in sig.items():
    tr = []
    for t in sorted(set(sum(lista.values(), []))):
        on = False
        for w in weeks:
            p = A.index[A.index.get_loc(w) - 1]
            if t not in lista[w.year]: on = False; continue
            s_ = bool(sg.at[p, t]) if pd.notna(sb.at[p, t]) else False
            if s_ and not on: on = True; p0 = p
            elif not s_ and on: on = False; tr.append((A.at[p, t] / A.at[p0, t] - 1, (p - p0).days / 7))
    tr = pd.DataFrame(tr, columns=['z', 'tyg']).dropna(); print(nm, 'transakcje', len(tr), 'śr. %.1f %%' % (tr.z.mean() * 100), 'med %.1f %%' % (tr.z.median() * 100), 'wygr %.0f %%' % ((tr.z > 0).mean() * 100), 'czas %.0f tyg.' % tr.tyg.mean())
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r209_spanb.csv')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True); res['SPY'] = pd.DataFrame({'r': spr.fillna(0)})
for k, d in res.items():
    if k.endswith(' B'): continue
    e = (1 + d.r).cumprod(); kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=1.7, ls='--' if 'Koszyk' in k else '-')
    ax[0].plot(e.index, e, label=k, **kw); ax[1].plot(e.index, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=8); ax[0].set_title('Krzywa kapitału (log), wariant A'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r209_spanb.png', dpi=110)
