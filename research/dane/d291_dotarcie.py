"""Etap 272: po jakim czasie kurs robi roczny wzrost zapowiadany przez prostą."""
import d274_gpw_kanal as GP
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_, tyg
H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, Z = {}, []; L = np.log1p(np.where(np.isfinite(RW), RW, 0)); HZ = (6, 12, 24, 36, 60)
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
def zapis(rk, m, mc, t, r, e, c): O = np.cumsum(mc); n = len(O); k = np.nonzero(O >= np.log1p(r) - 1e-9)[0]; c0 = k[0] + 1 if len(k) else 999; Z.append(dict(rk=rk, m=m, rok=m.year, t=t, miejsce=c, tempo=r, odl=e, n=n, czas=c0, r12=np.exp(O[11]) - 1 if n >= 12 else np.nan, r36=np.exp(O[35] / 3) - 1 if n >= 36 else np.nan))
with np.errstate(all='ignore'):
    for m in pd.period_range('2012-01', '2026-10', freq='M'):
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; h = H[k - 120:k + 1][:, P]; r, c, dz = mies_(h, 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz & np.isfinite(h[0]))[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]; x = np.arange(121) - 60.
        konc = IDX.get_loc(pd.Period('2026-11', 'M')) + 1
        for a, s in enumerate(q):
            yy = h[:, s]; g = np.isfinite(yy); b, w = np.polyfit(x[g], yy[g], 1); zapis('USA', m, L[i + 1:konc, P[s]], TK[P[s]], r[s], np.exp(yy[-1] - w - b * 60) - 1, a + 1)
    LG = np.log1p(np.nan_to_num(GP.RW)); sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in GP.W.columns]); kg = GP.IDX.get_loc(pd.Period('2026-11', 'M')) + 1
    for m in pd.period_range('2010-01', '2026-10', freq='M'):
        i = GP.IDX.get_loc(m); P = np.nonzero(ix & GP.FIN[i])[0]; j = GP.KON[m]; r, c, dz, _ = tyg(GP.LC[j - 29:j + 1][:, P]); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz)[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]
        for a, s in enumerate(q[:10]): zapis('GPW', m, LG[i + 1:kg, P[s]], GP.W.columns[P[s]], r[s], 0., a + 1)
Z = pd.DataFrame(Z); T = []
def op(n, z):
    d = dict(grupa=n, przyp=len(z), tempo=100 * z.tempo.median(), **{f'do_{h}': 100 * (z[z.n >= h].czas <= h).mean() for h in HZ}); f = z[z.n >= 60]; d['mediana_mies'] = np.median(f.czas); d['r12_med'] = 100 * z.r12.median(); d['r12_sr'] = 100 * z.r12.mean(); d['r12_strata'] = 100 * (z.r12.dropna() < 0).mean(); d['r36_med'] = 100 * z.r36.median(); T.append(d)
A = Z[Z.rk == 'USA']; X = A[A.miejsce <= 10]; op('USA spełniające', A); op('USA pierwsza 10', X)
for n, f in (('10: kurs ≤ −15 %', X.odl <= -.15), ('10: blisko', X.odl.abs() < .15), ('10: kurs ≥ +15 %', X.odl >= .15)): op(n, X[f])
for n, f in (('tempo do 20 %', A.tempo < .2), ('tempo 20–35 %', (A.tempo >= .2) & (A.tempo < .35)), ('tempo > 35 %', A.tempo >= .35)): op(n, A[f])
op('GPW pierwsza 10', Z[Z.rk == 'GPW']); T = pd.DataFrame(T); print(T.round(0).to_string(index=False)); T.round(2).to_csv('../wyniki/r323_dotarcie.csv', index=False)
print('pierwsza 10 USA, w 12 mies. wg roku startu:', {int(y): round(100 * (g[g.n >= 12].czas <= 12).mean()) for y, g in X.groupby('rok') if (g.n >= 12).any()}); print('w 24 mies.:', {int(y): round(100 * (g[g.n >= 24].czas <= 24).mean()) for y, g in X.groupby('rok') if (g.n >= 24).any()})
print({t: (len(g), round(100 * (g[g.n >= 24].czas <= 24).mean()), float(np.median(g[g.n >= 36].czas))) for t, g in X.groupby('t') if t in ('NVDA', 'AVGO', 'LLY', 'KLAC', 'AMD', 'AAPL', 'AMZN', 'NFLX', 'MA')})
