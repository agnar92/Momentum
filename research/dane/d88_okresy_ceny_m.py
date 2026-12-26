"""Etap 167: Keltner / Supertrend / CEM10 na ceny_m.parquet (bez przeżywalności) 2007-2026 + zwroty rok po roku."""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import d86_sp500_kontrolna as d
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); V = P.pivot(index='ym', columns='t', values='vol')
C0 = P.pivot(index='ym', columns='t', values='close'); A = A.where(A > 0); A = A.where(~(A.pct_change() > 4)); tk = [t for t in A.columns if '-' not in t and '_old' not in t]; C0 = C0.reindex(columns=tk)
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY
A['SPY'] = sp.reindex(A.index)
def atr(h, l, c, n): return (c.diff().abs() * 2.04).ewm(alpha=1 / n, adjust=False).mean()
d.A, d.tk, d.ix, d.IDX = A, tk, A.index, 'SPY'; d.Cs = d.Hs = d.Ls = A[tk]; d.atr = atr; d.R1 = A.pct_change()
DV = (A[tk] * V[tk]).rolling(12).mean()
def listy(N):
    out = {}
    for y in range(2007, 2027):
        p = pd.Period(f'{y - 1}-12', 'M'); r = DV.loc[p].dropna(); r = r[C0.loc[p, r.index] >= 10].sort_values(ascending=False); out[y] = list(r.index[:N])
    return out
def per(r, a, b):
    x = r[[a <= m.year <= b for m in r.index]]; return d.stat(x)
rows = []; yr = {}
def st_nan(n, m):
    R = atr(None, None, A[tk], n); c = A[tk].values; hl2 = c; ub0, lb0 = c + m * R.values, c - m * R.values; ub, lb, up = ub0.copy(), lb0.copy(), np.zeros(c.shape, bool)
    for i in range(1, len(c)):
        pu, pl = ub[i - 1], lb[i - 1]
        ub[i] = np.where(np.isnan(pu) | (ub0[i] < pu) | (c[i - 1] > pu), ub0[i], pu); lb[i] = np.where(np.isnan(pl) | (lb0[i] > pl) | (c[i - 1] < pl), lb0[i], pl)
        up[i] = np.where(c[i] > pu, True, np.where(c[i] < pl, False, up[i - 1]))
    return pd.DataFrame(up, index=A.index, columns=tk), (A[tk] - d.ema(A[tk], n)) / R
KS, KST = d.keltner(10, 1.5), st_nan(10, 3)
for N in (100, 200):
    ls = listy(N); res = {}
    for nm, (sg, sr), K in (('Keltner(10;1,5) + siła trendu K10', KS, 10), ('Keltner(10;1,5) + siła trendu K20', KS, 20), ('Keltner(10;1,5) bez doboru', KS, None), ('Supertrend(10;3) + siła trendu K20', KST, 20)):
        res[nm] = d.sim(sg, sr, ls, K, a='2007-01', b='2026-10')
    res['CEM10'] = d.cem10(ls, a='2007-01', b='2026-10'); res[f'Koszyk top {N}'] = d.basket(ls, a='2007-01', b='2026-10'); res['SPY'] = A['SPY'].pct_change().reindex(res['CEM10'].index)
    for nm, r in res.items():
        row = dict(N=N, strategia=nm)
        for lab, a, b in (('2007-11', 2007, 2011), ('2007-09', 2007, 2009), ('2010-11', 2010, 2011), ('2012-18', 2012, 2018), ('2019-26', 2019, 2026), ('2007-26', 2007, 2026)):
            c, dd, s = per(r, a, b); row.update({f'CAGR {lab}': c, f'DD {lab}': dd, f'Sharpe {lab}': s})
        rows.append(row)
        if N == 100: yr[nm] = r.groupby([m.year for m in r.index]).apply(lambda x: ((1 + x).prod() - 1) * 100)
T = pd.DataFrame(rows); T.round(2).to_csv('/home/user/Momentum/research/wyniki/r217_okresy_ceny_m.csv', index=False)
Y = pd.DataFrame(yr).round(1); Y.to_csv('/home/user/Momentum/research/wyniki/r217_rok_po_roku_top100.csv'); pd.to_pickle((Y, T), '/tmp/y167.pkl')
pd.set_option('display.width', 250)
print(T[['N', 'strategia', 'CAGR 2007-11', 'DD 2007-11', 'Sharpe 2007-11', 'CAGR 2012-18', 'CAGR 2019-26', 'Sharpe 2012-18', 'Sharpe 2019-26', 'CAGR 2007-26', 'DD 2007-26', 'Sharpe 2007-26']].round(2).to_string())
k = 'Keltner(10;1,5) + siła trendu K10'; b = 'Koszyk top 100'
print(Y[[k, 'CEM10', b, 'SPY']].to_string()); print('lata KC > koszyk:', int((Y[k] > Y[b]).sum()), '| CEM10 > koszyk:', int((Y['CEM10'] > Y[b]).sum()), '| z 20')
up = Y.SPY > 0; print('SPY w górę (n=%d): KC>kosz %d, CEM10>kosz %d | SPY w dół (n=%d): KC>kosz %d, CEM10>kosz %d' % (up.sum(), (Y[k][up] > Y[b][up]).sum(), (Y.CEM10[up] > Y[b][up]).sum(), (~up).sum(), (Y[k][~up] > Y[b][~up]).sum(), (Y.CEM10[~up] > Y[b][~up]).sum()))
print('korelacja rocznych zwrotów KC vs CEM10: %.2f' % Y[k].corr(Y.CEM10))
