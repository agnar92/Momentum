"""Etap 269: prosta z 5 lat na pulach 100, 200 i od 10 mld USD."""
from d257_tempo import *   # noqa: F403
import d257_tempo as DT
from d276_kazdy_zakres import mies_
def okno(h, km):   # jak mies_, ale kanał z km miesięcy
    T = np.arange(len(h))[:, None].astype(float); g = np.isfinite(h); n = np.maximum(g.sum(0), 1); Y = np.where(g, h, 0); mx = (T * g).sum(0) / n; my = Y.sum(0) / n; vx = (T ** 2 * g).sum(0) / n - mx ** 2; b = ((T * Y).sum(0) / n - mx * my) / np.maximum(vx, 1e-9); e = h - my - b * (T - mx); sz = 2 * np.abs(b) * np.sqrt((km ** 2 - 1.) / 12); la = (len(h) - 1 - g.argmax(0)) / 12
    return np.where((n >= 36) & (la >= 3) & g[-1], np.exp(12 * b) - 1, np.nan), (g & (np.abs(e) <= sz)).sum(0) / n, np.abs(e[-1]) <= sz
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, RA = {}, {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M'); EV = []
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', '2026-11', freq='M'):
            i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); ko = np.argsort(-kap, kind='stable'); ko = ko[kap[ko] > 0]; h = H[k - 120:k + 1][:, ko]; la = (120 - np.isfinite(h).argmax(0)) / 12
            for nz, (r, c, dz), ml in (('5 lat, pełne 5', X5 := okno(h[-61:], 18), 5), ('5 lat, min. 3', X5, 3), ('5 lat, spółki z 10 latami', X5, 10), ('10 lat, pełne 10', mies_(h, 1), 10)):
                q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz & (la >= ml - .01))[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]
                for pn, w in (('100', np.arange(len(ko)) < 100), ('200', np.arange(len(ko)) < 200), ('od 10 mld', kap[ko] >= 1e10)):
                    RA.setdefault(f'{pn}|{nz}', {})[m] = L = [int(ko[a]) for a in q if w[a]]
                    if i + 12 < len(RW) and L: z = np.prod(1 + RW[i + 1:i + 13], 0) - 1; EV.append((pn, nz, m.year, z[L[:10]].mean() - z[ko[w]].mean()))
    DT.RN, DT.WN = RA, {}; T = []; Y = np.array([m.year for m in OK]); E = pd.DataFrame(EV, columns=['p', 'n', 'rok', 'r']).groupby(['p', 'n', 'rok']).r.mean(); ST = pd.period_range(T0[0], '2021-12', freq='M')[::3]; so = [cagr(SR.loc[str(m):T0[1]].values) for m in ST]
    for n in sorted(RA, key=lambda n: (['100', '200', 'od 10 mld'].index(n.split('|')[0]), n.split('|')[1])):
        X = [DT.bieg48((n, 10, 10, 3, p, pod, T0, False, ())) for pod in (0, 1) for p in (1, 2, 3)]; md = lambda f, a=0: np.median([f(x[0]) for x in X[a:a + 3]]); e = E[tuple(n.split('|'))]; st = [cagr(DT.bieg48((n, 10, 10, 3, (m - 1).month, 0, (str(m), T0[1]), False, ()))[0]) > o for m, o in zip(ST, so)]
        T.append(dict(pula=n.split('|')[0], prosta=n.split('|')[1], CAGR=md(cagr), mn=min(cagr(x[0]) for x in X[:3]), mx=max(cagr(x[0]) for x in X[:3]), DD=md(dd), Sh=md(sh), po_pod=md(cagr, 3), I=md(lambda x: cagr(x[:89])), II=md(lambda x: cagr(x[89:])), r2022=md(lambda x: 100 * (np.prod(1 + x[Y == 2022]) - 1)), starty=100 * np.mean(st), spelnia=np.mean([len(v) for v in RA[n].values()]), nad_pula=100 * e.mean(), lat_plus=100 * (e > 0).mean()))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r320_5lat.csv', index=False); print({n: ' '.join(TK[t] for t in RA[n][pd.Period('2026-11', 'M')][:10]) for n in ('100|5 lat, pełne 5', 'od 10 mld|5 lat, pełne 5', '100|10 lat, pełne 10', 'od 10 mld|10 lat, pełne 10')})
