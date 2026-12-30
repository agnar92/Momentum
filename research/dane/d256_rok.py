"""Etap 247: wzrost roczny × R², jedyny warunek to rok na giełdzie (100 i 500 największych)."""
from d251_large_cap import *   # noqa: F403
def regr1(H, k):   # jak regr, ale od 13 miesięcy historii: nachylenie, R², staż, odchylenia od linii
    x = np.arange(k + 1)[:, None].astype(float); g = np.isfinite(H[:k + 1]); n = np.maximum(g.sum(0), 1); Y = np.where(g, H[:k + 1], 0); X = np.where(g, x, 0); mx, my = X.sum(0) / n, Y.sum(0) / n; vx, vy = (X ** 2).sum(0) / n - mx ** 2, (Y ** 2).sum(0) / n - my ** 2; b = ((X * Y).sum(0) / n - mx * my) / np.maximum(vx, 1e-9); r2 = b ** 2 * vx / np.maximum(vy, 1e-12); p = np.where(g.any(0), g.argmax(0), k); return np.where((g.sum(0) >= 13) & g[k], b, np.nan), r2, (k - p) / 12, (H[k] - my - b * (k - mx)) / np.sqrt(np.maximum(vy * (1 - r2), 1e-9))
if __name__ == '__main__':
    WI = []; ss = SR.reindex(IDX).fillna(0).values
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); k = d0 + i; b, r2, l, z = regr1(H, k); rok = np.exp(12 * b) - 1; ok = np.isfinite(b) & (b > 0); PK = {f'od {q} lat': np.where(l >= q - .05, rok * r2, -1) for q in (1, 3, 5, 10)}
            for kn, B in (('100', np.argsort(-kap, kind='stable')[:100]), ('500', np.argsort(-kap, kind='stable')[:500])):
                P = B[ok[B]]
                for a, v in PK.items(): Q = P[v[P] > 0]; RA.setdefault(f'{kn} {a}', {})[m] = Q[np.argsort(-v[Q], kind='stable')].tolist()
            if i + 12 < len(IDX):
                f = FIN[i + 1:i + 13]; zw = np.prod(1 + np.nan_to_num(np.where(f, RW[i + 1:i + 13], ss[i + 1:i + 13][:, None])), 0); sp = np.prod(1 + ss[i + 1:i + 13]); WI += [(kn, l[t], 100 * (zw[t] - sp)) for kn in ('100', '500') for t in RA[f'{kn} od 1 lat'][m][:10]]
    for kn in ('100', '500'): print(kn, '; '.join(f'{TK[t]} {100 * rok[t] * r2[t]:.1f} ({100 * rok[t]:.0f}%×{r2[t]:.2f}, {l[t]:.1f} l., {z[t]:+.1f})' for t in RA[f'{kn} od 1 lat'][IDX[-1]][:20]))
    WI = pd.DataFrame(WI, columns=['k', 'l', 'n']); WI['wiek'] = pd.cut(WI.l, [0, 3, 5, 10, 99]); print(WI.groupby(['k', 'wiek'], observed=True).n.agg(['size', 'mean', 'median', lambda x: 100 * (x > 0).mean()]).round(1).to_string())
    V = [(f'{kn} {a}', N, N) for kn in ('100', '500') for a in PK for N in (10, 20)]; ST = pd.period_range('2012-02', '2021-12', freq='2M')
    with mp.Pool(initializer=ini22, initargs=(RA,)) as p: R = p.map(bieg23, [(*v, mr, pod, T1, ()) for v in V for pod in (0, 1) for mr in range(1, 13)], 6); G = lambda j, q: R[24 * j + 12 * q:24 * j + 12 * q + 12]; B3 = p.map(bieg23, [(*v, mr, 0, T1, tuple(G(j, 0)[mr - 1][2][:3])) for j, v in enumerate(V) for mr in (1, 4, 7, 10)], 4); Z = p.map(bieg23, [(*v, (m - 1).month, 0, (str(m), T1[1]), ()) for v in V for m in ST], 6)
    md = lambda f, X: np.median([f(x[0]) for x in X]); nad = lambda j: np.array([cagr(Z[j * len(ST) + q][0]) - cagr(SR.loc[str(m):T1[1]].values) for q, m in enumerate(ST)]); T = pd.DataFrame([dict(wersja=v[0], N=v[1], poza=v[2], CAGR=md(cagr, G(j, 0)), mn=min(cagr(x[0]) for x in G(j, 0)), mx=max(cagr(x[0]) for x in G(j, 0)), DD=md(dd, G(j, 0)), Sh=md(sh, G(j, 0)), po_pod=md(cagr, G(j, 1)), I=md(lambda x: cagr(x[:89]), G(j, 1)), II=md(lambda x: cagr(x[89:]), G(j, 1)), bez3=md(cagr, B3[4 * j:4 * j + 4]), zak=np.mean([x[1] for x in G(j, 0)]), starty=100 * np.mean(nad(j) > 0), nadSPY=np.median(nad(j)), p10=np.quantile(nad(j), .1)) for j, v in enumerate(V)])
    print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r297_rok.csv', index=False); [print(kn, m, ' '.join(f'{TK[t]}' for t in RA[f'{kn} od 1 lat'][pd.Period(m, 'M')][:10])) for kn in ('100', '500') for m in ('2012-01', '2016-01', '2020-01', '2021-10', '2024-01')]
    Y = np.array([m.year for m in pd.period_range(*T1, freq='M')]); w = lambda r: {int(v): round(100 * (np.prod(1 + r[Y == v]) - 1)) for v in np.unique(Y)}; print(w(np.mean([x[0] for x in G(0, 0)], 0))); print(w(np.mean([x[0] for x in G(8, 0)], 0))); print('najwięcej dały', [TK[t] for t in G(0, 0)[0][2][:6]])
