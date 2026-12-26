"""Etap 169: reguły z literatury (rankingi czynnikowe, pasma BLL, CEM10 ze skalowaniem zmiennością) vs CEM10, SPY, koszyk. Protokół: etap 169."""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import d86_sp500_kontrolna as d
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
Aall = P.pivot(index='ym', columns='t', values='adj'); Vall = P.pivot(index='ym', columns='t', values='vol'); Call = P.pivot(index='ym', columns='t', values='close')
Aall = Aall.where(Aall > 0); Aall = Aall.where(~(Aall.pct_change() > 4)); good = [t for t in Aall.columns if '-' not in t and '_old' not in t]
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
L_main = {int(y): [t for t in g[g.r2 <= 100].t if t in good] for y, g in U.groupby('rok') if y >= 2012}
DV = (Aall[good] * Vall[good]).rolling(12).mean(); L_ctrl = {}
for y in range(2007, 2012):
    p = pd.Period(f'{y - 1}-12', 'M'); r = DV.loc[p].dropna(); r = r[Call.loc[p, r.index] >= 10].sort_values(ascending=False); L_ctrl[y] = list(r.index[:100])
cols = sorted(set(sum(L_main.values(), [])) | set(sum(L_ctrl.values(), [])))
idx = Aall.index[Aall.index >= pd.Period('2005-06', 'M')]; A = Aall.loc[idx, cols]; SPYs = sp.reindex(idx); R = A.pct_change(fill_method=None); rm = SPYs.pct_change()
sma = lambda x, n: x.rolling(n).mean()
S = {}
mom = lambda a, b: A.shift(b) / A.shift(a) - 1
vol12 = R.rolling(12, min_periods=9).std()
S['Momentum 12−1'] = mom(12, 1); S['Momentum 6−1'] = mom(6, 1); S['Cena ÷ maks. 12 mies. (George-Hwang)'] = A / A.rolling(12).max()
S['Odwrócenie 1 mies.'] = -R; S['Niska zmienność 12 mies.'] = -vol12; S['Momentum 12−1 ÷ zmienność'] = mom(12, 1) / vol12
beta = R.rolling(36, min_periods=24).cov(rm) .div(rm.rolling(36, min_periods=24).var(), axis=0) if False else None
cv = pd.DataFrame({c: R[c].rolling(36, min_periods=24).cov(rm) for c in cols}); beta = cv.div(rm.rolling(36, min_periods=24).var(), axis=0)
E = R.sub(beta.mul(rm, axis=0)); esd = E.rolling(36, min_periods=24).std(); S['Momentum rezydualne (Blitz)'] = E.shift(1).rolling(11).sum() / esd; S['Niska zmienność idiosynkratyczna'] = -esd
pos = (R > 0).astype(float).rolling(11).sum().shift(1) / 11; neg = (R < 0).astype(float).rolling(11).sum().shift(1) / 11; ID = np.sign(mom(12, 1)) * (neg - pos)
M12 = mom(12, 1); top30 = M12.rank(axis=1, ascending=False) <= 30; S['Frog-in-the-pan (top 30 wg momentum, najniższe ID)'] = (-ID).where(top30)
S['Czynnik trendu (średnia cena ÷ SMA 3/6/12)'] = ((A / sma(A, 3)) + (A / sma(A, 6)) + (A / sma(A, 12))) / 3 - 1
S['Sezonowość (ten sam miesiąc, 5 lat)'] = sum(R.shift(12 * k - 1) for k in range(1, 6)) / 5
def portf(sig, lista, N, a, b, cost=0.001):
    months = [m for m in A.index if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]; wp = pd.Series(dtype=float); out = []
    for m in months:
        lst = lista[m.year]; s = sig.loc[m - 1, lst].dropna(); s = s[A.loc[m - 1, s.index].notna()]; top = s.sort_values(ascending=False).index[:N]
        w = pd.Series(1.0 / N, index=top); ret = float((w * R.loc[m, top].fillna(0)).sum()); ix_ = wp.index.union(w.index)
        turn = float((w.reindex(ix_).fillna(0) - wp.reindex(ix_).fillna(0)).abs().sum()); out.append(ret - cost * turn); wp = w
    return pd.Series(out, index=months)
def latch(en, ex):
    e = en.values; x = ex.values; s = np.zeros(e.shape, bool); cur = np.zeros(e.shape[1], bool)
    for i in range(e.shape[0]): cur = np.where(cur, ~x[i], e[i]); s[i] = cur
    return pd.DataFrame(s, index=en.index, columns=en.columns)
def sygn(sg, var, lista, a, b, cost=0.001):
    months = [m for m in A.index if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]; wp = pd.Series(dtype=float); out = []
    for m in months:
        lst = lista[m.year]; s = (sg.loc[m - 1, lst] & A.loc[m - 1, lst].notna()).astype(float)
        w = s / len(lst) if var == 'A' else (s / s.sum() if s.sum() > 0 else s); ret = float((w * R.loc[m, lst].fillna(0)).sum()); ix_ = wp.index.union(w.index)
        turn = float((w.reindex(ix_).fillna(0) - wp.reindex(ix_).fillna(0)).abs().sum()); out.append(ret - cost * turn); wp = w
    return pd.Series(out, index=months)
Aspy = A.copy(); Aspy['SPY'] = SPYs; d.A, d.tk, d.ix, d.IDX, d.R1 = Aspy, cols, Aspy.index, 'SPY', Aspy.pct_change(); st = d.stat
spr = lambda a, b: SPYs.pct_change().reindex([m for m in A.index if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')])
BM = dict(CEM10=d.cem10(L_main, a='2012-01', b='2026-10'), koszyk=d.basket(L_main, a='2012-01', b='2026-10'), SPY=spr('2012-01', '2026-10'))
BC = dict(CEM10=d.cem10(L_ctrl, a='2007-01', b='2011-12'), koszyk=d.basket(L_ctrl, a='2007-01', b='2011-12'), SPY=spr('2007-01', '2011-12'))
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
ref = {k: (st(r), st(h1(r)), st(h2(r))) for k, r in BM.items()}; refc = {k: st(r) for k, r in BC.items()}
for k, v in ref.items(): print('GŁÓWNA', k, [tuple(round(float(x), 2) for x in t) for t in v])
for k, v in refc.items(): print('KONTROLNA', k, tuple(round(float(x), 2) for x in v))
rows = []; curves = {}
def dodaj(nazwa, r, c):
    a_, x1, x2, cc = st(r), st(h1(r)), st(h2(r)), st(c); curves[nazwa] = r
    rows.append(dict(regula=nazwa, CAGR=a_[0], DD=a_[1], Sharpe=a_[2], C1=x1[0], C2=x2[0], S1=x1[2], S2=x2[2], kCAGR=cc[0], kDD=cc[1], kSharpe=cc[2]))
for k, sg in S.items():
    for N in (10, 20): dodaj(f'{k} [top {N}]', portf(sg, L_main, N, '2012-01', '2026-10'), portf(sg, L_ctrl, N, '2007-01', '2011-12'))
for n in (3, 6, 10, 12):
    Cc = A; m_ = sma(Cc, n); sg = latch(Cc > m_ * 1.01, Cc < m_ * 0.99)
    for v in 'AB': dodaj(f'SMA{n} z pasmem ±1 % [{v}]', sygn(sg, v, L_main, '2012-01', '2026-10'), sygn(sg, v, L_ctrl, '2007-01', '2011-12'))
for cel in (0.15, 0.20):
    out = []
    for r_ in (BM['CEM10'], BC['CEM10']):
        full = pd.concat([BC['CEM10'], BM['CEM10']]); rv = full.rolling(6, min_periods=4).std().shift(1) * 12 ** .5; sc = (cel / rv).clip(upper=1).fillna(1); out.append((full * sc).reindex(r_.index))
    dodaj(f'CEM10 skalowane zmiennością (cel {int(cel * 100)} %)', out[0], out[1])
T = pd.DataFrame(rows); c = ref['CEM10']
T['bije_CEM10_obie'] = (T.C1 > c[1][0]) & (T.C2 > c[2][0]); T['bije_koszyk_obie'] = (T.C1 > ref['koszyk'][1][0]) & (T.C2 > ref['koszyk'][2][0]); T['kontrola_CEM10'] = (T.kCAGR > refc['CEM10'][0]) & (T.kSharpe > refc['CEM10'][2])
T.round(3).to_csv('/home/user/Momentum/research/wyniki/r219_literatura_rankingi.csv', index=False); pd.to_pickle((T, curves, BM, ref), '/tmp/w169.pkl')
pd.set_option('display.width', 250); print('konfiguracji:', len(T), '| bije CEM10 CAGR w obu połowach:', int(T.bije_CEM10_obie.sum()), '| bije koszyk w obu:', int(T.bije_koszyk_obie.sum()), '| kontrola > CEM10:', int(T.kontrola_CEM10.sum()))
print(T.sort_values('CAGR', ascending=False)[['regula', 'CAGR', 'DD', 'Sharpe', 'C1', 'C2', 'kCAGR', 'kSharpe', 'bije_CEM10_obie']].round(2).to_string())
