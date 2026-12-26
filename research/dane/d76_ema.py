"""Etap 159: przecięcia EMA 10/20 na miesięcznym, top 50. Protokół: etap 159."""
import numpy as np, pandas as pd
P = pd.read_parquet('ceny_m.parquet'); P['data'] = pd.to_datetime(P['data']); P['ym'] = P.data.dt.to_period('M')
P = P[P.adj > 0].sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= 50]
lista = {int(y): [t for t in g.t if t in A.columns] for y, g in U.groupby('rok')}
print('spółek z cenami w liście (średnio):', np.mean([len(v) for v in lista.values()]))
e10 = A.ewm(span=10, adjust=False, min_periods=1).mean(); e20 = A.ewm(span=20, adjust=False, min_periods=1).mean()
n = A.notna().cumsum(); sig = (e10 > e20) & (n >= 24) & A.notna()
R = A.pct_change(fill_method=None)
months = [m for m in A.index if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
def run(var, cost=0.001, mode='sig'):
    w_prev = pd.Series(dtype=float); out = {}
    for m in months:
        prev = m - 1; lst = lista[m.year]
        if mode == 'bh': s = pd.Series(1.0, index=lst)
        else: s = sig.loc[prev, lst].astype(float)
        if mode == 'bh' or var == 'A': w = s / 50 if mode != 'bh' else s / len(lst)
        else: w = s / s.sum() if s.sum() > 0 else s
        r = R.loc[m, lst].fillna(0); ret = float((w * r).sum())
        wd = w.reindex(w_prev.index.union(w.index)).fillna(0); wp = w_prev.reindex(wd.index).fillna(0)
        # dryf wag w miesiącu pomijamy; koszt od zmiany docelowych wag
        turn = float((wd - wp).abs().sum()); out[m] = (ret - cost * turn, w.sum()); w_prev = w
    return pd.DataFrame(out, index=['r', 'exp']).T
def stats(r, exp=None):
    e = (1 + r).cumprod(); y = len(r) / 12; dd = (e / e.cummax() - 1).min()
    h = lambda s: (np.prod(1 + s) ** (12 / len(s)) - 1) * 100
    return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, vol=r.std() * 12 ** .5 * 100, DD=dd * 100, Sharpe=r.mean() / r.std() * 12 ** .5,
                c1=h(r[[m.year <= 2018 for m in r.index]]), c2=h(r[[m.year >= 2019 for m in r.index]]), w12=((1 + r).rolling(12).apply(np.prod) - 1).min() * 100, koniec=e.iloc[-1], wrynku=(exp.mean() * 100 if exp is not None else np.nan))
res = {}
a = run('A'); b = run('B'); bh = run('A', mode='bh')
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY
spr = sp.pct_change().reindex(months)
T = pd.DataFrame({'EMA 10/20 A (1/50 na spółkę, reszta gotówka)': stats(a.r, a.exp), 'EMA 10/20 B (równo na spółki w sygnale)': stats(b.r, b.exp), 'Koszyk top 50 kup i trzymaj': stats(bh.r, bh.exp), 'SPY': stats(spr)}).T
pd.set_option('display.width', 220); print(T.round(2).to_string())
# transakcje (po spółce, w obrębie listy roku; wejście = przecięcie w górę)
tr = []
for t in sorted(set(sum(lista.values(), []))):
    s = sig[t]; a_ = A[t]; inpos = False
    for m in months:
        if m.year not in lista or t not in lista[m.year]: 
            if inpos: tr.append((t, p0, m - 1, a_.get(m - 1)  / a_[p0] - 1 if m - 1 in a_.index and pd.notna(a_.get(m - 1)) else np.nan, m - 1 - p0)); inpos = False
            continue
        on = bool(s.get(m - 1, False))
        if on and not inpos: inpos = True; p0 = m - 1
        elif not on and inpos:
            inpos = False; tr.append((t, p0, m - 1, a_[m - 1] / a_[p0] - 1, (m - 1 - p0).n))
tr = pd.DataFrame(tr, columns=['t', 'wej', 'wyj', 'zwrot', 'mies']); tr = tr.dropna()
tr['mies'] = [x.n if hasattr(x, 'n') else x for x in tr.mies]
print('transakcje:', len(tr), 'średni zwrot %.1f %%' % (tr.zwrot.mean() * 100), 'mediana %.1f %%' % (tr.zwrot.median() * 100), 'wygrane %.0f %%' % ((tr.zwrot > 0).mean() * 100), 'śr. czas %.1f mies.' % tr.mies.mean())
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r207_ema.csv')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for k, r in [('EMA 10/20 A', a.r), ('EMA 10/20 B', b.r), ('Koszyk top 50 (B&H)', bh.r), ('SPY', spr.fillna(0))]:
    e = (1 + r).cumprod(); x = e.index.to_timestamp(); kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=1.7)
    ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(); ax[0].set_title('Krzywa kapitału (start = 1, log)'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r207_ema.png', dpi=110)
