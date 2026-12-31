"""Etap 266: próg czasu w kanale i warunek „dziś w kanale” na GPW, prosta z 30 tygodni."""
import d274_gpw_kanal as GP
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import tyg
T0 = ('2010-02', '2026-11'); OK = pd.period_range(*T0, freq='M'); sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in GP.W.columns]); NG = [t[:-3] for t in GP.W.columns]; PR = (0, .5, .6, .7, .8, .9); RA, EV = {}, []
with np.errstate(all='ignore'):
    for m in pd.period_range('2010-01', '2026-11', freq='M'):
        i = GP.IDX.get_loc(m); P = np.nonzero(ix & GP.FIN[i])[0]; j = GP.KON[m]; r, c, dz, _ = tyg(GP.LC[j - 29:j + 1][:, P]); q = np.nonzero(np.isfinite(r) & (r > 0))[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]
        for p in PR:
            for d in (0, 1): RA.setdefault((p, d), {})[m] = [int(P[t]) for t in q if c[t] > p and (dz[t] or not d)]
        if m <= pd.Period('2026-08', 'M'):
            z = np.prod(1 + GP.RW[i + 1:i + 4], 0) - 1; t = q[:30]; a = c[t] > .8; b = c[t] > .7; e = dz[t]; f = lambda x: z[P[t[x]]].mean() if x.any() else np.nan; EV.append((m.year, f(b), f(~b), f(a), f(~a), f(e), f(~e), z[P[t]].mean()))
GP.ini(RA, {}); T = []; md = lambda f, X: np.median([f(x) for x in X]); B0 = [GP.biegG(((0, 0), 10, 10, 3, p, 0, T0, False, ())) for p in (1, 2, 3)]
def udz(k, p):   # średnia część zajętych miejsc w miesiącu według ostatniego przeglądu
    return np.array([min(len(RA[k][m]), 10) / 10 for m in OK - 1])
for k in RA:
    X = [GP.biegG((k, 10, 10, 3, p, 0, T0, False, ())) for p in (1, 2, 3)]; Z = [GP.biegG((k, 10, 10, 3, p, 0, T0, False, (x[2][0],)))[0] for p, x in zip((1, 2, 3), X)]; u = udz(k, 1); x0 = [x[0] for x in X]
    T.append(dict(prog=k[0], dzis=k[1], CAGR=md(cagr, x0), mn=min(map(cagr, x0)), mx=max(map(cagr, x0)), DD=md(dd, x0), Sh=md(sh, x0), I=md(lambda x: cagr(x[:101]), x0), II=md(lambda x: cagr(x[101:]), x0), bez1=md(cagr, Z), bez1_DD=md(dd, Z), spelnia=np.mean([len(RA[k][m]) for m in OK - 1]), zajete=100 * u.mean(), bez_filtra_tyle_akcji=md(cagr, [x[0] * u for x in B0]), bft_DD=md(dd, [x[0] * u for x in B0]), najl=NG[X[0][2][0]]))
T = pd.DataFrame(T); print(T.round(1).assign(prog=T.prog, Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r317_prog_gpw.csv', index=False)
E = pd.DataFrame(EV, columns=['rok', 'ponad70', 'do70', 'ponad80', 'do80', 'dzis_w', 'dzis_poza', 'cala30']); Y = E.groupby('rok').mean(); print('następne 3 miesiące, %', (100 * E.drop(columns='rok').mean()).round(1).to_dict())
for a, b in (('ponad70', 'do70'), ('ponad80', 'do80'), ('dzis_w', 'dzis_poza')): d = (Y[a] - Y[b]).dropna(); print(a, '-', b, round(100 * d.mean(), 1), '±', round(100 * d.std() / len(d) ** .5, 1), 'lat na plus', round(100 * (d > 0).mean()))
