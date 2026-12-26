"""Etap 168: ~230 wskaźników (186 z etapu 163 + literatura) na ceny_m (bez przeżywalności) vs CEM10, SPY i koszyk. Protokół: etap 168."""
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
cols = sorted(set(sum(L_main.values(), [])) | set(sum(L_ctrl.values(), []))); print('tickerów w listach:', len(cols), flush=True)
idx = Aall.index[Aall.index >= pd.Period('2005-06', 'M')]
Ac = Aall.loc[idx, cols]; Vc = Vall.loc[idx, cols]; SPYs = sp.reindex(idx)
ns = dict(np=np, pd=pd, A=Ac, C=Ac, H=Ac, L=Ac, Op=Ac.shift(1), V=Vc, SPYs=SPYs)
src = open('d80_wskazniki.py').read(); a0 = src.index('sma = lambda'); a1 = src.index("print('sygnałów:'"); exec(src[a0:a1], ns)
EXTRA = r'''
C = ns_C; V = ns_V; SPYc = ns_SPY
sgn = np.sign(C.diff()); obv = (sgn * V).fillna(0).cumsum(); add('OBV > SMA10(OBV)', 'OBV', obv > sma(obv, 10)); add('OBV rośnie 12 mies.', 'OBV12', obv > obv.shift(12))
mf = C * V; pos = mf.where(C > C.shift(), 0).rolling(10).sum(); neg = mf.where(C < C.shift(), 0).rolling(10).sum(); mfi = 100 - 100 / (1 + pos / neg)
add('MFI(10) > 50', 'MFI', mfi > 50); add('MFI(10): wejście > 60, wyjście < 40', 'MFI hist', latch(mfi > 60, mfi < 40))
fi = C.diff() * V; add('Force Index EMA13 > 0', 'Force', ema(fi, 13) > 0)
vpt = (C.pct_change() * V).fillna(0).cumsum(); add('VPT > SMA10', 'VPT', vpt > sma(vpt, 10))
add('Wolumen rośnie (SMA3 > SMA12) i cena > SMA10', 'Wolumen+trend', (sma(V, 3) > sma(V, 12)) & (C > sma(C, 10)))
r12 = C / C.shift(12) - 1; s12 = SPYc / SPYc.shift(12) - 1; add('Dual momentum (12 m > 0 i > SPY)', 'Dual mom', (r12 > 0) & r12.sub(s12, axis=0).gt(0))
add('Absolutne momentum 12 m > 0', 'Abs mom', r12 > 0)
rs = C.div(SPYc, axis=0); add('Mansfield RS > SMA10(RS)', 'Mansfield', rs > sma(rs, 10)); add('RS rośnie 6 mies. i cena > SMA10', 'RS6', (rs > rs.shift(6)) & (C > sma(C, 10)))
add('Minervini (miesięczny)', 'Minervini', (C > sma(C, 10)) & (sma(C, 10) > sma(C, 20)) & (sma(C, 20) > sma(C, 20).shift()) & (C >= 0.75 * C.rolling(12).max()))
add('Weinstein etap 2 (C > SMA7, SMA7 rośnie)', 'Weinstein', (C > sma(C, 7)) & (sma(C, 7) > sma(C, 7).shift()))
roc = lambda n: C / C.shift(n) - 1; kst = sma(roc(3), 3) + 2 * sma(roc(4), 3) + 3 * sma(roc(6), 4) + 4 * sma(roc(9), 6)
add('KST > SMA3(KST) i > 0', 'KST', (kst > sma(kst, 3)) & (kst > 0)); add('KST > SMA3(KST)', 'KST2', kst > sma(kst, 3))
ppo = (ema(C, 6) - ema(C, 13)) / ema(C, 13); add('PPO(6,13) > 0', 'PPO', ppo > 0); add('PPO > EMA4(PPO)', 'PPO2', ppo > ema(ppo, 4))
add('DPO(10) > 0', 'DPO', C - sma(C, 10).shift(6) > 0)
d_ = C.diff(); su = d_.clip(lower=0).rolling(9).sum(); sd = (-d_).clip(lower=0).rolling(9).sum(); cmo = 100 * (su - sd) / (su + sd)
add('CMO(9) > 0', 'CMO', cmo > 0); add('CMO(9): wejście > 50, wyjście < 0', 'CMO2', latch(cmo > 50, cmo < 0))
tsi = 100 * ema(ema(d_, 13), 6) / ema(ema(d_.abs(), 13), 6); add('TSI(13,6) > 0', 'TSI', tsi > 0); add('TSI > EMA7(TSI)', 'TSI2', tsi > ema(tsi, 7))
add('Elder: EMA13 rośnie i cena > EMA13', 'Elder', (ema(C, 13) > ema(C, 13).shift()) & (C > ema(C, 13)))
for n_, m_ in ((6, 3), (10, 3), (10, 2)): add(f'Chandelier({n_};{m_}): cena > maks − m·ATR', 'Chandelier', C > (C.rolling(n_).max() - m_ * atr(n_)))
x = ((C - C.rolling(10).min()) / (C.rolling(10).max() - C.rolling(10).min()) - 0.5) * 1.98; x = x.clip(-0.999, 0.999); fish = 0.5 * np.log((1 + x) / (1 - x))
add('Fisher(10) > 0', 'Fisher', fish > 0); add('Fisher(10) rośnie', 'Fisher2', fish > fish.shift())
z = (C - sma(C, 12)) / C.rolling(12).std(); add('Z-score(12) > 1', 'Zscore', z > 1); add('Z-score(12) > 0 i rośnie', 'Zscore2', (z > 0) & (z > z.shift()))
add('Wstęga SMA 3 > 6 > 9 > 12', 'Ribbon', (sma(C, 3) > sma(C, 6)) & (sma(C, 6) > sma(C, 9)) & (sma(C, 9) > sma(C, 12)))
dema = 2 * ema(C, 10) - ema(ema(C, 10), 10); tema = 3 * ema(C, 10) - 3 * ema(ema(C, 10), 10) + ema(ema(ema(C, 10), 10), 10)
add('DEMA(10) rośnie i cena > DEMA', 'DEMA', (dema > dema.shift()) & (C > dema)); add('TEMA(10) rośnie i cena > TEMA', 'TEMA', (tema > tema.shift()) & (C > tema))
mk = SPYc > SPYc.rolling(10).mean(); add('Rynek: SPY > SMA10', 'Filtr rynku', pd.DataFrame(np.repeat(mk.values[:, None], C.shape[1], 1), index=C.index, columns=C.columns))
mk12 = SPYc > SPYc.rolling(12).mean(); add('Rynek: SPY > SMA12 i cena > SMA10', 'Filtr rynku2', pd.DataFrame(np.repeat(mk12.values[:, None], C.shape[1], 1), index=C.index, columns=C.columns) & (C > sma(C, 10)))
hal = pd.Series([m.month in (10, 11, 12, 1, 2, 3) for m in C.index], index=C.index); add('Halloween (inwestuj listopad–kwiecień)', 'Halloween', pd.DataFrame(np.repeat(hal.values[:, None], C.shape[1], 1), index=C.index, columns=C.columns))
'''
ns['ns_C'] = ns['C']; ns['ns_V'] = Vc; ns['ns_SPY'] = SPYs; exec(EXTRA, ns); S, F = ns['S'], ns['F']; print('sygnałów:', len(S), 'rodzin:', len(set(F.values())), flush=True)
R = Ac.pct_change(fill_method=None)
def run(sg, var, lista, a, b, cost=0.001):
    months = [m for m in Ac.index if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]; wp = pd.Series(dtype=float); out = []
    for m in months:
        lst = lista[m.year]; s = (sg.loc[m - 1, lst] & Ac.loc[m - 1, lst].notna()).astype(float)
        w = s / len(lst) if var == 'A' else (s / s.sum() if s.sum() > 0 else s); ret = float((w * R.loc[m, lst].fillna(0)).sum()); ix_ = wp.index.union(w.index)
        turn = float((w.reindex(ix_).fillna(0) - wp.reindex(ix_).fillna(0)).abs().sum()); out.append(ret - cost * turn); wp = w
    return pd.Series(out, index=months)
# odniesienia przez silnik d86 (CEM10, koszyk)
Aspy = Ac.copy(); Aspy['SPY'] = SPYs; d.A, d.tk, d.ix, d.IDX, d.R1 = Aspy, cols, Aspy.index, 'SPY', Aspy.pct_change()
st = lambda r: d.stat(r)
spr = lambda a, b: SPYs.pct_change().reindex([m for m in Ac.index if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')])
BM = {}; BC = {}
BM['CEM10'] = d.cem10(L_main, a='2012-01', b='2026-10'); BM['koszyk'] = d.basket(L_main, a='2012-01', b='2026-10'); BM['SPY'] = spr('2012-01', '2026-10')
BC['CEM10'] = d.cem10(L_ctrl, a='2007-01', b='2011-12'); BC['koszyk'] = d.basket(L_ctrl, a='2007-01', b='2011-12'); BC['SPY'] = spr('2007-01', '2011-12')
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
ref = {k: dict(all=st(r), h1=st(h1(r)), h2=st(h2(r))) for k, r in BM.items()}; refc = {k: st(r) for k, r in BC.items()}
for k, v in ref.items(): print('GŁÓWNA', k, {a: tuple(round(x, 2) for x in b_) for a, b_ in v.items()})
for k, v in refc.items(): print('KONTROLNA 2007-11', k, tuple(round(x, 2) for x in v))
rows = []; curves = {}
for k, sg in S.items():
    for v in 'AB':
        r = run(sg, v, L_main, '2012-01', '2026-10'); c = run(sg, v, L_ctrl, '2007-01', '2011-12'); a_, x1, x2, cc = st(r), st(h1(r)), st(h2(r)), st(c); curves[(k, v)] = r
        rows.append(dict(sygnal=k, rodzina=F[k], wariant=v, CAGR=a_[0], DD=a_[1], Sharpe=a_[2], C1=x1[0], C2=x2[0], S1=x1[2], S2=x2[2], kCAGR=cc[0], kDD=cc[1], kSharpe=cc[2]))
T = pd.DataFrame(rows)
for nm in ('koszyk', 'CEM10'):
    T[f'L_{nm}'] = (T.C1 > ref[nm]['h1'][0]) & (T.C2 > ref[nm]['h2'][0]) & (T.S1 > ref[nm]['h1'][2]) & (T.S2 > ref[nm]['h2'][2])
T['kontrola_CEM10'] = (T.kCAGR > refc['CEM10'][0]) & (T.kSharpe > refc['CEM10'][2]); T['kontrola_koszyk'] = (T.kCAGR > refc['koszyk'][0]) & (T.kSharpe > refc['koszyk'][2])
T.round(3).to_csv('/home/user/Momentum/research/wyniki/r218_wskazniki_vs_cem10.csv', index=False)
pd.to_pickle((T, curves, BM, BC, ref, refc, F), '/tmp/w168.pkl')
pd.set_option('display.width', 250)
print('konfiguracji:', len(T), '| bije koszyk w obu połowach:', int(T.L_koszyk.sum()), '| bije CEM10 w obu połowach:', int(T.L_CEM10.sum()), '| kontrola 2007-11 bije CEM10:', int(T.kontrola_CEM10.sum()), 'bije koszyk:', int(T.kontrola_koszyk.sum()))
print('mediana konfiguracji: CAGR %.1f DD %.1f Sharpe %.2f' % (T.CAGR.median(), T.DD.median(), T.Sharpe.median()), '| CEM10 %.1f / %.1f / %.2f' % ref['CEM10']['all'])
print('--- bije koszyk w obu połowach (top 15 wg Sharpe):'); print(T[T.L_koszyk].sort_values('Sharpe', ascending=False).head(15)[['sygnal', 'wariant', 'CAGR', 'DD', 'Sharpe', 'C1', 'C2', 'kCAGR', 'kSharpe', 'L_CEM10', 'kontrola_koszyk']].round(2).to_string())
sel = T.sort_values('S1', ascending=False).drop_duplicates('rodzina').head(5); print('--- WYBÓR wg Sharpe 2012–18 -> 2019–26 i kontrola'); print(sel[['sygnal', 'wariant', 'S1', 'S2', 'C1', 'C2', 'kCAGR', 'kSharpe']].round(2).to_string())
print('CEM10: S1 %.2f S2 %.2f C1 %.1f C2 %.1f | kontrola CAGR %.1f Sh %.2f' % (ref['CEM10']['h1'][2], ref['CEM10']['h2'][2], ref['CEM10']['h1'][0], ref['CEM10']['h2'][0], refc['CEM10'][0], refc['CEM10'][2]))
print('korelacja S1–S2:', round(T.S1.corr(T.S2), 2), '| mediana S2 20 najlepszych wg S1:', round(T.sort_values('S1', ascending=False).head(20).S2.median(), 2))
print('--- 10 najlepszych wg Sharpe (cały okres):'); print(T.sort_values('Sharpe', ascending=False).head(10)[['sygnal', 'wariant', 'CAGR', 'DD', 'Sharpe', 'C1', 'C2', 'kCAGR', 'kSharpe']].round(2).to_string())
