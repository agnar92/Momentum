"""Etap 254: czas we wstędze Bollingera wokół linii regresji (okno 15 lat)."""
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
            h = hp[max(k - 180, 0):k + 1]; b, r2, l, z, bn = cW(h); te = nach(hp, k, 24) / b; ok = np.isfinite(b) & (l >= 2.95) & np.isfinite(te) & (b > 0) & (bn > 0) ; T = np.arange(len(h))[:, None]; g = np.isfinite(h); n = g.sum(0); mx = (T * g).sum(0) / n; my = np.nansum(h, 0) / n; e = h - my - b * (T - mx); s = np.sqrt(np.nansum(e ** 2, 0) / n); ud = lambda p: np.where(g, np.abs(e) <= p, 0).sum(0) / n
            hd = pd.DataFrame(hp[max(k - 180 - 40, 0):k + 1]); bo = lambda q: np.where(g, np.abs(e) <= 2 * hd.rolling(q, min_periods=q).std(ddof=0).values[-len(h):], 0).sum(0) / np.maximum((g & np.isfinite(hd.rolling(q, min_periods=q).std(ddof=0).values[-len(h):])).sum(0), 1); b20 = bo(20)
            M = {'R²': r2, 'wstęga 20 mies.': b20, 'wstęga 12 mies.': bo(12), 'wstęga 36 mies.': bo(36), 'R² × wstęga 20': r2 * b20, 'R², wstęga ≥ 80 %': np.where(b20 >= .8, r2, -1)}; w5 = [100 * (np.exp(12 * np.nanmean(np.diff(hp[max(0, k - 60):k + 1, c]))) - 1) for c in range(len(P))]
            for a, v in M.items():
                B = np.where(ok, (np.exp(12 * bn) - 1) * v, -1); q = np.argsort(-B, kind='stable'); q = q[B[q] > 0]; RA.setdefault(a, {})[m] = P[q].tolist(); WA.setdefault(a, {})[m] = {}; o = dict(a=a, p10=np.nanquantile(v[ok], .1), sr=np.nanmedian(v[ok]), p90=np.nanquantile(v[ok], .9), z_R2=pd.Series(v[ok]).corr(pd.Series(r2[ok]), method='spearman'), wiek=np.median(l[q[:10]]), tempo5=np.median([w5[c] for c in q[:10]]))
                if i + 12 < len(IDX): fut = CUM[i + 12, P] - CUM[i, P]; zy = ok & FIN[i + 12, P]; bl = np.abs(fut + z * s - b * 12); o.update(kor_zwrot=pd.Series(v[zy]).corr(pd.Series(fut[zy]), method='spearman'), kor_linia=pd.Series(v[zy]).corr(pd.Series(-bl[zy]), method='spearman'))
                O.append(o)
            if m == IDX[-1]: tab = pd.DataFrame({**{a: np.round(v, 2) for a, v in M.items()}, 'odch %': np.round(100 * (np.exp(s) - 1)), 'bez': np.round(100 * (np.exp(12 * bn) - 1))}, index=[TK[t] for t in P]); print(tab.loc[[t for t in ('AAPL', 'MSFT', 'AVGO', 'NVDA', 'TSLA', 'MA', 'V', 'ORLY', 'APH', 'PG', 'MU', 'LLY', 'COST') if t in tab.index]].to_string())
    D = pd.DataFrame(O); print(D.groupby('a', sort=False).mean().round(2).to_string())
    import d257_tempo as DD
    V = list(RA); ST = pd.period_range('2012-02', '2021-12', freq='M')[::3]; al = {f'{v}|': 0 for v in V}; global_ = {}
    zad = [(v, 10, 10, 3, mr, pod, T1, wg, ()) for v in V for wg in (False,) for pod in (0, 1) for mr in (1, 2, 3)]; X = {}
    for v in V:
        with mp.Pool(4, initializer=ini48, initargs=({v: RA[v]}, WA[v])) as p: z = [q for q in zad if q[0] == v]; X.update(zip(z, p.map(bieg48, z, 2))); X.update({(v, m): x for m, x in zip(ST, p.map(bieg48, [(v, 10, 10, 3, (m - 1).month, 0, (str(m), T1[1]), False, ()) for m in ST], 4))}); X[v, 'b3'] = bieg48.__call__ and p.map(bieg48, [(*z[0][:8], tuple(X[z[0]][2][:3]))])[0]; X[v, 'AVGO'] = p.map(bieg48, [(*z[0][:8], (j_['AVGO'],))])[0]
    md = lambda f, v, pod, wg=False: np.median([f(X[v, 10, 10, 3, mr, pod, T1, wg, ()][0]) for mr in (1, 2, 3)]); T = []
    for v in V: nd = [cagr(X[v, m][0]) - cagr(SR.loc[str(m):T1[1]].values) for m in ST]; T.append(dict(okno=v, CAGR=md(cagr, v, 0), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:89]), v, 1), II=md(lambda x: cagr(x[89:]), v, 1), bez3=cagr(X[v, 'b3'][0]), bezAVGO=cagr(X[v, 'AVGO'][0]), zak=np.mean([X[v, 10, 10, 3, mr, 0, T1, False, ()][1] for mr in (1, 2, 3)]), starty=100 * np.mean(np.array(nd) > 0), nadSPY=np.median(nd), p10=np.quantile(nd, .1), spelnia=np.mean([len(x) for x in RA[v].values()])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r304_wstega.csv', index=False); [print(a, ' '.join(TK[t] for t in RA[a][IDX[-1]][:10])) for a in V]
