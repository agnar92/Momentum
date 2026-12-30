"""Etap 244: pełna historia × staż, wybór co roku, koszyki według progu kapitalizacji."""
from d251_large_cap import *   # noqa: F403
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    RA = {}; IL = {}; WL = []; s = SR.loc[T1[0]:T1[1]].values; PRO = (10, 20, 50, 100, 200)
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', '2026-10', freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); b, sd, l = regr(H, d0 + i); ok = np.isfinite(b) & (l >= 4.9) & (b > 0); pk = b * np.minimum(l / 30, 1)
            for K in PRO:
                P = np.nonzero((kap >= K * 1e9) & ok)[0]; IL.setdefault(K, []).append((kap >= K * 1e9).sum())
                for n, v in (('premia', pk), ('bez premii', b)): RA.setdefault(f'≥ {K} mld {n}', {})[m] = P[np.argsort(-v[P], kind='stable')].tolist()
            if m <= pd.Period('2025-11', 'M'):
                r = np.prod(1 + np.nan_to_num(RW[i + 1:i + 13]), 0) - 1; sp = np.prod(1 + SR.reindex(IDX).fillna(0).values[i + 1:i + 13]) - 1; t = RA['≥ 10 mld premia'][m][:30]; WL += [(m, k_, 100 * (r[a] - sp)) for a in t for k_ in ('10–30' if kap[a] < 3e10 else '30–100' if kap[a] < 1e11 else '> 100',)]
    V = [(f'≥ {K} mld premia', N, p) for K in PRO for N, p in ((10, 10), (10, 20), (20, 20), (20, 40), (30, 30))] + [(f'≥ {K} mld bez premii', 10, 10) for K in PRO]; ST = pd.period_range('2012-02', '2021-12', freq='M')
    with mp.Pool(initializer=ini22, initargs=(RA,)) as p: R = p.map(bieg23, [(*v, mr, pod, T1, ()) for v in V for pod in (0, 1) for mr in range(1, 13)], 6); G = lambda j, q: R[24 * j + 12 * q:24 * j + 12 * q + 12]; Z = p.map(bieg23, [(*v, (m - 1).month, 0, (str(m), T1[1]), ()) for v in V for m in ST], 6)
    md = lambda f, X: np.median([f(x[0]) for x in X]); nad = lambda j: np.array([cagr(Z[j * len(ST) + q][0]) - cagr(SR.loc[str(m):T1[1]].values) for q, m in enumerate(ST)]); T = pd.DataFrame([dict(koszyk=v[0], N=v[1], poza=v[2], CAGR=md(cagr, G(j, 0)), mn=min(cagr(x[0]) for x in G(j, 0)), mx=max(cagr(x[0]) for x in G(j, 0)), DD=md(dd, G(j, 0)), Sh=md(sh, G(j, 0)), po_pod=md(cagr, G(j, 1)), I=md(lambda x: cagr(x[:89]), G(j, 1)), II=md(lambda x: cagr(x[89:]), G(j, 1)), zak=np.mean([x[1] for x in G(j, 0)]), starty=100 * np.mean(nad(j) > 0), nadSPY=np.median(nad(j)), p10=np.quantile(nad(j), .1)) for j, v in enumerate(V)])
    print('średnio spółek', {K: round(np.mean(v)) for K, v in IL.items()}); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r294_od10mld.csv', index=False); W = pd.DataFrame(WL, columns=['m', 'w', 'r']); print('30 najwyżej punktowanych, następny rok ponad SPY wg wielkości (mld):', W.groupby('w').r.agg(['size', 'mean', 'median']).round(1).to_dict('index')); [print(m, ' '.join(TK[t] for t in RA['≥ 10 mld premia'][pd.Period(m, 'M')][:10])) for m in ('2012-01', '2016-01', '2020-01', '2023-01', '2026-10')]
