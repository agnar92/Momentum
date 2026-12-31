"""Etap 256: zakres prostej dla kanału prosta ± 2 × stdev(prosta, N)."""
from d257_tempo import *   # noqa: F403
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}; IL = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); ko = np.argsort(-kap, kind='stable'); k = d0 + i
            for K, oka in ((100, (4, 5, 7, 8, 10, 12, 15, 20, 25, 99)),):
                P = ko[:K]; P = P[kap[P] > 0]
                for w in oka:
                    h = H[max(k - 12 * w, 0):k + 1][:, P]; T = np.arange(len(h))[:, None].astype(float); g = np.isfinite(h); n = np.maximum(g.sum(0), 1); Y = np.where(g, h, 0); mx = (T * g).sum(0) / n; my = Y.sum(0) / n; vx = (T ** 2 * g).sum(0) / n - mx ** 2; b = ((T * Y).sum(0) / n - mx * my) / vx; e = h - my - b * (T - mx); vy = (Y ** 2).sum(0) / n - my ** 2; r2 = b * b * vx / np.maximum(vy, 1e-12); p = g.argmax(0); D = h[12:] - h[:-12]; naj = np.where(np.isfinite(D).any(0), np.nanmax(np.where(np.isfinite(D), D, -9), 0), np.nan); bn = (h[-1] - h[p, np.arange(len(P))] - naj) / np.maximum(len(h) - 1 - p - 12, 1); ok = (n >= 36) & np.isfinite(h[-1]) & (b > 0) & (bn > 0) & np.isfinite(h[-24:]).all(0); wz = np.exp(12 * bn) - 1
                    def dod(nz, v, f): v = np.where(ok & f, v, -1); q = np.argsort(-v, kind='stable'); q = q[v[q] > 0]; RA.setdefault(nz, {})[m] = P[q].tolist(); IL.setdefault(nz, []).append(len(q))
                    for N in (30, 36, 42):
                        sz = 2 * b * np.sqrt((N * N - 1) / 12); ud = (g & (np.abs(e) <= sz)).sum(0) / n; dz = np.abs(e[-1]) <= sz; dod(f'{K} okno {w} N {N}', wz * ud, dz)
                    if m == IDX[-1]: q = RA[f'{K} okno {w} N 36'][m][:10]; print(w, ' '.join(TK[t] for t in q), '| wiek', np.median([(len(IDX) + d0 - 1 - np.isfinite(H[:, t]).argmax()) / 12 for t in q]).round())
    V = [(v, 10, 10, 3, ()) for v in RA] + [(f'100 okno {w} N 36', 10, 10, 3, (j_['AVGO'],)) for w in (4, 5, 7, 8, 10, 12, 15, 20, 25, 99)]; ST = pd.period_range('2012-02', '2021-12', freq='M')[::3]; zad = [(v, N, p, c, mr, pod, T1, False, bz) for v, N, p, c, bz in V for pod in (0, 1) for mr in range(1, c + 1)]
    with mp.Pool(initializer=ini48, initargs=(RA, {})) as p: R = dict(zip(zad, p.map(bieg48, zad, 4))); Z = p.map(bieg48, [(v, N, q, c, (m - 1).month, 0, (str(m), T1[1]), False, bz) for v, N, q, c, bz in V for m in ST], 8)
    X = lambda v, pod: [R[(*v[:4], mr, pod, T1, False, v[4])] for mr in range(1, v[3] + 1)]; md = lambda f, v, pod: np.median([f(x[0]) for x in X(v, pod)]); T = []
    for j, v in enumerate(V): nd = [cagr(Z[j * len(ST) + q][0]) - cagr(SR.loc[str(m):T1[1]].values) for q, m in enumerate(ST)]; T.append(dict(wersja=v[0] + ''.join(' bez ' + TK[t] for t in v[4]), N=v[1], poza=v[2], co=v[3], CAGR=md(cagr, v, 0), mn=min(cagr(x[0]) for x in X(v, 0)), mx=max(cagr(x[0]) for x in X(v, 0)), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:89]), v, 1), II=md(lambda x: cagr(x[89:]), v, 1), zak=np.mean([x[1] for x in X(v, 0)]), starty=100 * np.mean(np.array(nd) > 0), nad=np.median(nd), p10=np.quantile(nd, .1), spelnia=np.mean(IL[v[0]])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r306_zakres.csv', index=False); T['okno'] = T.wersja.str.extract(r'okno (\d+)').astype(int); B = T[T.wersja.str.contains('bez')].set_index('okno').CAGR; G = T[~T.wersja.str.contains('bez')].groupby('okno')[['CAGR', 'DD', 'Sh', 'po_pod', 'I', 'II', 'zak', 'starty', 'nad', 'p10', 'spelnia']].mean(); G['bezAVGO'] = B; print(G.round(1).assign(Sh=G.Sh.round(2)).to_string()); G.round(3).to_csv('../wyniki/r306_srednio.csv')
