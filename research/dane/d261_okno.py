"""Etap 250: długość okna linii dla listy „na lata”."""
from d257_tempo import *   # noqa: F403
OK_ = (3, 4, 5, 7, 10, 12, 15, 20, 99)
def cW(h):   # h: log kursu w oknie (mies. × spółki), ostatni wiersz = dziś
    k = len(h) - 1; D = h[12:] - h[:-12]; M = np.where(np.isfinite(D).any(0), np.nanmax(np.where(np.isfinite(D), D, -9), 0), np.nan); return cechy(h, np.vstack([M] * (k + 1))[:k + 1] if k < 900 else None, k)
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}; WA = {}; O = []; ss = SR.reindex(IDX).fillna(0).values; cs = np.cumsum(np.log1p(ss)); nz = lambda w: 'cała' if w == 99 else f'{w} lat'; DZ = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; k = d0 + i; hp = H[:, P]; rg = []
            for w in OK_:
                a = 0 if w == 99 else max(k - 12 * w, 0); h = hp[a:k + 1]; b, r2, l, z, bn = cW(h); te = nach(hp, k, 24) / b; ok = np.isfinite(b) & (l >= 2.95) & np.isfinite(te) & (b > 0) & (bn > 0) & (np.abs(z) <= 2); B = np.where(ok, (np.exp(12 * bn) - 1) * r2, -1); q = np.argsort(-B, kind='stable'); q = q[B[q] > 0]; RA.setdefault(nz(w), {})[m] = P[q].tolist(); f = np.nan_to_num(np.clip(te, .5, 1.5), nan=1.); WA.setdefault(nz(w), {})[m] = dict(zip(P.tolist(), f.tolist()))
                if w in (5, 10, 99): rg.append(pd.Series(np.where(B > 0, B, -1)).rank(ascending=False).values)
                if m == IDX[-1]: DZ[nz(w)] = [TK[P[t]] for t in q[:10]]; ms = P.tolist().index(j_['MSFT']); print('MSFT', nz(w), f'linia {100 * (np.exp(12 * b[ms]) - 1):.0f}% bez najl. {100 * (np.exp(12 * bn[ms]) - 1):.0f}% R2 {r2[ms]:.2f} odch {z[ms]:+.1f} miejsce', q.tolist().index(ms) + 1 if ms in q else '-')
                sd = np.std(h - np.nan, 0) if False else None; T = np.arange(len(h))[:, None]; g = np.isfinite(h); n = g.sum(0); mx = (T * g).sum(0) / n; my = np.nansum(h, 0) / n; s = (h[-1] - my - b * (len(h) - 1 - mx)) / z
                for hor in (12, 36):
                    if i + hor < len(IDX):
                        fut = CUM[i + hor, P] - CUM[i, P]; zyje = FIN[i + hor, P]; lin = z * s; bl = fut + lin - b * hor; o = ok & zyje; ex = fut - (cs[i + hor] - cs[i]); O.append(dict(w=w, h=hor, m=m, n=o.sum(), wyzej=100 * (fut[o] > 0).mean(), oba=100 * ((fut[o] > 0) & (np.abs(bl[o]) <= 2 * s[o])).mean(), pod=100 * (bl[o] < -2 * s[o]).mean(), szer=100 * (np.exp(np.median(s[o])) - 1), blad=100 * (np.exp(np.median(np.abs(bl[o]))) - 1), tempo=100 * (fut[o] >= .5 * b[o] * hor).mean(), kor=pd.Series(B[o]).corr(pd.Series(ex[o]), method='spearman'), r2kor=pd.Series(r2[o]).corr(pd.Series(-np.abs(bl[o])), method='spearman'), top=100 * (np.exp(ex[q[:10]][zyje[q[:10]]].mean()) - 1)))
            r = np.mean(rg, 0); f = np.mean([[WA[a][m][t] for t in P.tolist()] for a in ('5 lat', '10 lat', 'cała')], 0); q = np.argsort(r, kind='stable'); RA.setdefault('średnia 5/10/cała', {})[m] = [int(P[t]) for t in q if all(P[t] in RA[a][m] for a in ('5 lat', '10 lat', 'cała'))]; WA.setdefault('średnia 5/10/cała', {})[m] = dict(zip(P.tolist(), f.tolist()))
    D = pd.DataFrame(O); print(D.groupby(['h', 'w']).mean(numeric_only=True).round(2).to_string()); D.groupby(['h', 'w']).mean(numeric_only=True).round(3).to_csv('../wyniki/r300_okno_opis.csv')
    import d257_tempo as DD
    V = list(RA); ST = pd.period_range('2012-02', '2021-12', freq='M')[::3]; al = {f'{v}|': 0 for v in V}; global_ = {}
    zad = [(v, 10, 10, 3, mr, pod, T1, wg, ()) for v in V for wg in (True, False) for pod in (0, 1) for mr in (1, 2, 3)]; X = {}
    for v in V:
        with mp.Pool(4, initializer=ini48, initargs=({v: RA[v]}, WA[v])) as p: z = [q for q in zad if q[0] == v]; X.update(zip(z, p.map(bieg48, z, 2))); X.update({(v, m): x for m, x in zip(ST, p.map(bieg48, [(v, 10, 10, 3, (m - 1).month, 0, (str(m), T1[1]), True, ()) for m in ST], 4))}); X[v, 'b3'] = bieg48.__call__ and p.map(bieg48, [(*z[0][:8], tuple(X[z[0]][2][:3]))])[0]; X[v, 'AVGO'] = p.map(bieg48, [(*z[0][:8], (j_['AVGO'],))])[0]
    md = lambda f, v, pod, wg=True: np.median([f(X[v, 10, 10, 3, mr, pod, T1, wg, ()][0]) for mr in (1, 2, 3)]); T = []
    for v in V: nd = [cagr(X[v, m][0]) - cagr(SR.loc[str(m):T1[1]].values) for m in ST]; T.append(dict(okno=v, CAGR=md(cagr, v, 0), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:89]), v, 1), II=md(lambda x: cagr(x[89:]), v, 1), rowne=md(cagr, v, 0, False), bez3=cagr(X[v, 'b3'][0]), bezAVGO=cagr(X[v, 'AVGO'][0]), zak=np.mean([X[v, 10, 10, 3, mr, 0, T1, True, ()][1] for mr in (1, 2, 3)]), starty=100 * np.mean(np.array(nd) > 0), nadSPY=np.median(nd), p10=np.quantile(nd, .1), spelnia=np.mean([len(x) for x in RA[v].values()])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r300_okno.csv', index=False); [print(a, ' '.join(x)) for a, x in DZ.items()]; print('średnia', ' '.join(TK[t] for t in RA['średnia 5/10/cała'][IDX[-1]][:10]))
