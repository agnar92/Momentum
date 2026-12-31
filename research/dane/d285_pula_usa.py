"""Etap 267: wielkość puli USA (100 największych czy od 10 mld USD) przy obecnej zasadzie."""
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); print(u.groupby('rok').kap.agg(['size', 'min', 'median', 'max']).iloc[[0, 4, 9, -1]]); j_ = {t: j for j, t in enumerate(TK)}; KA, RA, IL, KP = {}, {}, {}, {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M')
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    sk = 1 if u.kap.max() > 1e10 else 1e9 / (1 if u.kap.max() < 1e5 else 1e3); PULE = {f'{k} największych': ('n', k) for k in (50, 100, 150, 200, 300, 500)} | {f'od {k} mld USD': ('k', k * 1e9) for k in (10, 20, 50, 100)}
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', '2026-11', freq='M'):
            i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = sk * np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); ko = np.argsort(-kap, kind='stable'); ko = ko[kap[ko] > 0]; r, c, dz = mies_(H[k - 120:k + 1][:, ko], 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz)[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]
            for n, (t, w) in PULE.items(): L = [int(ko[a]) for a in q if (a < w if t == 'n' else kap[ko[a]] >= w)]; RA.setdefault(n, {})[m] = L; IL.setdefault(n, []).append((len(L), min(w, len(ko)) if t == 'n' else (kap >= w).sum())); KP.setdefault(n, []).append(np.median(kap[L[:10]]) / 1e9 if L else np.nan)
    AN = (j_['AVGO'], j_['NVDA']); V = [(n, 10, ()) for n in PULE] + [('od 10 mld USD', 20, ()), ('od 10 mld USD', 30, ())] + [(n, 10, AN) for n in ('100 największych', 'od 10 mld USD')]; ST = pd.period_range(T0[0], '2021-12', freq='M')[::3]; zad = [(n, N, N, 3, p, pod, T0, False, b) for n, N, b in V for pod in (0, 1) for p in (1, 2, 3)]; zs = [(n, N, N, 3, (m - 1).month, 0, (str(m), T0[1]), False, b) for n, N, b in V for m in ST]
    with mp.Pool(initializer=ini48, initargs=(RA, {})) as p: R = p.map(bieg48, zad, 6); Z = p.map(bieg48, zs, 10)
    Y = np.array([m.year for m in OK]); T = []; so = [cagr(SR.loc[str(m):T0[1]].values) for m in ST]
    for j, (n, N, b) in enumerate(V):
        X = [x[0] for z, x in zip(zad, R) if (z[0], z[1], z[8], z[5]) == (n, N, b, 0)]; P = [x[0] for z, x in zip(zad, R) if (z[0], z[1], z[8], z[5]) == (n, N, b, 1)]; md = lambda f, Q=X: np.median([f(x) for x in Q]); st = np.array([cagr(Z[j * len(ST) + a][0]) - so[a] for a in range(len(ST))]); top = next(x[2] for z, x in zip(zad, R) if (z[0], z[1], z[8]) == (n, N, b))
        T.append(dict(pula=n + (' bez AVGO i NVDA' if b else ''), N=N, CAGR=md(cagr), DD=md(dd), Sh=md(sh), po_pod=md(cagr, P), I=md(lambda x: cagr(x[:89])), II=md(lambda x: cagr(x[89:])), r2022=md(lambda x: 100 * (np.prod(1 + x[Y == 2022]) - 1)), starty=100 * np.mean(st > 0), nad=np.median(st), w_puli=np.mean([a[1] for a in IL[n]]), spelnia=np.mean([a[0] for a in IL[n]]), kap_mld=np.nanmean(KP[n]), najl=' '.join(TK[t] for t in top[:3])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r318_pula_usa.csv', index=False); m = pd.Period('2026-11', 'M'); print({n: ' '.join(TK[t] for t in RA[n][m][:10]) for n in ('100 największych', 'od 10 mld USD')})
