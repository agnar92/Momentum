"""Etap 271: VIX / VIX3M jako filtr rynku."""
import inspect
import yfinance as yf
import d257_tempo as DT
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, RA = {}, {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M')
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
with np.errstate(all='ignore'):
    for m in pd.period_range('2012-01', '2026-11', freq='M'):
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; h = H[k - 120:k + 1][:, P]; r, c, dz = mies_(h, 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz & np.isfinite(h[0]))[0]; RA[m] = P[q[np.argsort(-(r * c)[q], kind='stable')]].tolist()
src = inspect.getsource(DT.bieg48).replace('def bieg48', 'def biegV').replace('[t for t in r if t not in w][:N - len(w)]', '([] if d in ZLE else [t for t in r if t not in w][:N - len(w)])').replace('w = {t: v * (1 + RW[i + 1][t])', 'LOG.append({t: v / (cash + sum(w.values())) for t, v in w.items()}); w = {t: v * (1 + RW[i + 1][t])'); RN, WN, ZLE, LOG = {'r': RA}, {}, set(), []; exec(src)
# dzienne
px = yf.download(['^VIX', '^VIX3M', 'SPY'], start='2006-01-01', end='2026-12-01', auto_adjust=True, progress=False)['Close']; px.index = pd.DatetimeIndex(px.index).tz_localize(None); S = (px['^VIX'] / px['^VIX3M']).dropna(); S = S[S.index <= '2026-11-30']; print('VIX/VIX3M od', S.index[0].date(), 'rozkład', S.quantile([.01, .05, .1, .25, .5, .75, .9, .95, .99]).round(2).to_dict(), '% dni ponad', {p: round(100 * (S > p).mean()) for p in (.7, .75, .8, .85, .9, .95, 1., 1.05)})
poz = {}
for p in (1, 2, 3): LOG = []; x = biegV(('r', 10, 10, 3, p, 0, T0, False, ()))[0]; poz[p] = (LOG, x)
uz = sorted({TK[t] for L, _ in poz.values() for w in L for t in w}); D = yf.download([t for t in uz if '_' not in t], start='2012-01-25', end='2026-12-01', auto_adjust=True, progress=False, threads=True)['Close']; D.index = pd.DatetimeIndex(D.index).tz_localize(None); dni = px['SPY'].dropna().index; dni = dni[(dni >= '2012-01-25') & (dni <= '2026-11-30')]; D = D.reindex(dni).ffill(limit=5); RD = D.pct_change(fill_method=None); md_ = dni.to_period('M'); brak = set()
def dzienne(L, x):
    o = pd.Series(0., index=dni[md_ >= OK[0]])
    for a, m in enumerate(OK):
        d = dni[md_ == m]; c = 1 - sum(L[a].values()); V = np.full(len(d), c)
        for t, w in L[a].items():
            z = RD[TK[t]].reindex(d).values if TK[t] in RD else np.full(len(d), np.nan); mr = RW[IDX.get_loc(m)][t]
            if np.isfinite(z).sum() < len(d) - 2 or abs(np.nanprod(1 + z) - 1 - mr) > .08: z = np.full(len(d), (1 + mr) ** (1 / len(d)) - 1); brak.add((TK[t], str(m)))
            V = V + w * np.cumprod(1 + np.nan_to_num(z))
        o[d] = V / np.append(1, V[:-1]) - 1
    return o
X = {p: dzienne(*poz[p]) for p in poz}; print('spółko-miesięcy bez dziennych:', len(brak), 'z', sum(len(w) for L, _ in poz.values() for w in L), sorted({t for t, _ in brak})[:12], '| zgodność z miesięcznym:', {p: (round(100 * (np.prod(1 + X[p]) ** (252 / len(X[p])) - 1), 1), round(cagr(poz[p][1]), 1)) for p in X})
cg = lambda r: 100 * (np.prod(1 + r) ** (252 / len(r)) - 1); sD = lambda r: np.mean(r) / np.std(r) * 252 ** .5
def dD(r): e = np.append(1, np.cumprod(1 + r)); return 100 * (e / np.maximum.accumulate(e) - 1).min()
def filtr(r, syg):   # syg(t) znany po zamknięciu t, zamiana na zamknięciu t+1, działa od t+2
    f = 1. - syg.reindex(r.index, method='ffill').shift(2).fillna(False).astype(float).values; return f * r.values - .001 * np.abs(np.diff(f, prepend=f[0])), f
def opis(n, rr, ff): Y = X[1].index.year if len(rr[0]) == len(X[1]) else None; md = lambda g: np.median([g(r) for r in rr]); h = len(rr[0]) // 2; rok = lambda y: md(lambda r: 100 * (np.prod(1 + r[Y == y]) - 1)) if Y is not None else np.nan; return dict(wersja=n, CAGR=md(cg), DD=md(dD), Sh=md(sD), I=md(lambda r: cg(r[:h])), II=md(lambda r: cg(r[h:])), r2018=rok(2018), r2020=rok(2020), r2022=rok(2022), w_akcjach=100 * np.mean(ff), zmian_rok=np.mean([np.sum(np.abs(np.diff(f)) > 0) for f in ff]) / len(rr[0]) * 252, zysk_na_spadek=md(lambda r: cg(r) / -dD(r)))
T = [opis('lista bez filtra', [x.values for x in X.values()], [np.ones(9)])]
for nz, s in (('A', S), ('B śr. 5 dni', S.rolling(5).mean().dropna())):
    for p in (.7, .8, .85, .9, .95, 1., 1.05): z = [filtr(x, s > p) for x in X.values()]; T.append(opis(f'{nz} wyjście > {p:.2f}', [a for a, _ in z], [b for _, b in z])); f_ = np.mean([b for _, b in z]); q = [x.values * f_ for x in X.values()]; T[-1]['stala_CAGR'] = np.median([cg(a) for a in q]); T[-1]['stala_DD'] = np.median([dD(a) for a in q])
SM = S.groupby(S.index.to_period('M')).last()
for p in (.8, .85, .9, .95, 1.):
    ZLE = {m for m in SM.index if SM[m] > p}; R = []; fr = []
    for q in (1, 2, 3): LOG = []; x = biegV(('r', 10, 10, 3, q, 0, T0, False, ()))[0]; R.append(dzienne(LOG, x).values); fr.append(np.array([sum(w.values()) for w in LOG]))
    T.append(opis(f'C bez zakupów > {p:.2f}', R, fr)); T[-1]['zmian_rok'] = np.nan
T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2), zysk_na_spadek=T.zysk_na_spadek.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r322_vix.csv', index=False)
sp = px['SPY'].pct_change(fill_method=None).loc[S.index[0]:'2026-11-30'].dropna(); Q = [dict(wersja='S&P 500 bez filtra', CAGR=cg(sp), DD=dD(sp.values), Sh=sD(sp), w=100.)]
for p in (.7, .8, .85, .9, .95, 1., 1.05): a, f = filtr(sp, S > p); g = sp.values * f.mean(); Q.append(dict(wersja=f'> {p:.2f}', CAGR=cg(a), DD=dD(a), Sh=sD(a), w=100 * f.mean(), zmian=np.sum(np.abs(np.diff(f)) > 0) / len(f) * 252, stala_CAGR=cg(g), stala_DD=dD(g)))
Q = pd.DataFrame(Q); print('S&P 500 od', sp.index[0].date()); print(Q.round(2).to_string(index=False)); Q.round(3).to_csv('../wyniki/r322_vix_spy.csv', index=False)
for p in (.9, 1.): a = (S > p).reindex(sp.index).fillna(False); n5 = sp.rolling(21).apply(lambda z: np.prod(1 + z) - 1, raw=True).shift(-22); print(f'następne 21 dni S&P 500: > {p}', round(100 * n5[a].mean(), 2), '% , ≤', round(100 * n5[~a].mean(), 2))
