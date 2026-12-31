"""Etap 253: odległość od linii w procentach zamiast kanału ze zmienności (okno 15 lat)."""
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
            h = hp[max(k - 180, 0):k + 1]; b, r2, l, z, bn = cW(h); te = nach(hp, k, 24) / b; ok = np.isfinite(b) & (l >= 2.95) & np.isfinite(te) & (b > 0) & (bn > 0) & (np.abs(z) <= 2); T = np.arange(len(h))[:, None]; g = np.isfinite(h); n = g.sum(0); mx = (T * g).sum(0) / n; my = np.nansum(h, 0) / n; e = h - my - b * (T - mx); s = np.sqrt(np.nansum(e ** 2, 0) / n); ud = lambda p: np.where(g, np.abs(e) <= p, 0).sum(0) / n
            dz = np.exp(z * s) - 1; ty = np.exp(np.nansum(np.abs(e), 0) / n) - 1; ok = np.isfinite(b) & (l >= 2.95) & np.isfinite(te) & (b > 0) & (bn > 0); wz = np.exp(12 * bn) - 1
            pas = lambda p: np.abs(z * s) <= np.log(1 + p); W = {'bez warunku': ok, '± 2 odch. (obecny)': ok & (np.abs(z) <= 2), '± 25 %': ok & pas(.25), '± 40 %': ok & pas(.4), '± 60 %': ok & pas(.6), 'nie niżej niż −40 %': ok & (dz >= -.4)}
            for a, f in [(f'{x} | ×R²', (o, wz * r2)) for x, o in W.items()] + [(f'{x} | ÷ odległość', (W[x], wz / (1 + ty))) for x in ('bez warunku', '± 40 %')]:
                B = np.where(f[0], f[1], -1); q = np.argsort(-B, kind='stable'); q = q[B[q] > 0]; RA.setdefault(a, {})[m] = P[q].tolist(); WA.setdefault(a, {})[m] = {}
            if i + 12 < len(IDX): zy = np.nonzero(ok & FIN[i + 12, P])[0]; O += [(dz[c], wz[c] * r2[c], 100 * (np.exp(CUM[i + 12, P[c]] - CUM[i, P[c]]) - np.exp(cs[i + 12] - cs[i]))) for c in zy]
            if m == IDX[-1]: t = pd.DataFrame({'dziś od linii %': np.round(100 * dz), 'typowo %': np.round(100 * ty), 'wzrost': np.round(100 * wz), 'R2': np.round(r2, 2), 'pkt': np.round(100 * wz * r2, 1), 'z': np.round(z, 1)}, index=[TK[c] for c in P]); print(t[ok].sort_values('pkt', ascending=False).head(24).to_string()); print(t.loc[['AAPL', 'MA', 'COST', 'PG', 'AMZN', 'UNH', 'MU']].to_string())
    D = pd.DataFrame(O, columns=['d', 'p', 'n']); D['od'] = pd.cut(D.d, [-1, -.6, -.4, -.25, -.1, .1, .25, .4, .6, 9]); print(D.groupby('od', observed=True).n.agg(['size', 'mean', 'median', lambda x: 100 * (x > 0).mean()]).round(1).to_string())
    import d257_tempo as DD
    V = list(RA); ST = pd.period_range('2012-02', '2021-12', freq='M')[::3]; al = {f'{v}|': 0 for v in V}; global_ = {}
    zad = [(v, 10, 10, 3, mr, pod, T1, wg, ()) for v in V for wg in (False,) for pod in (0, 1) for mr in (1, 2, 3)]; X = {}
    for v in V:
        with mp.Pool(4, initializer=ini48, initargs=({v: RA[v]}, WA[v])) as p: z = [q for q in zad if q[0] == v]; X.update(zip(z, p.map(bieg48, z, 2))); X.update({(v, m): x for m, x in zip(ST, p.map(bieg48, [(v, 10, 10, 3, (m - 1).month, 0, (str(m), T1[1]), False, ()) for m in ST], 4))}); X[v, 'b3'] = bieg48.__call__ and p.map(bieg48, [(*z[0][:8], tuple(X[z[0]][2][:3]))])[0]; X[v, 'AVGO'] = p.map(bieg48, [(*z[0][:8], (j_['AVGO'],))])[0]
    md = lambda f, v, pod, wg=False: np.median([f(X[v, 10, 10, 3, mr, pod, T1, wg, ()][0]) for mr in (1, 2, 3)]); T = []
    for v in V: nd = [cagr(X[v, m][0]) - cagr(SR.loc[str(m):T1[1]].values) for m in ST]; T.append(dict(okno=v, CAGR=md(cagr, v, 0), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:89]), v, 1), II=md(lambda x: cagr(x[89:]), v, 1), bez3=cagr(X[v, 'b3'][0]), bezAVGO=cagr(X[v, 'AVGO'][0]), zak=np.mean([X[v, 10, 10, 3, mr, 0, T1, False, ()][1] for mr in (1, 2, 3)]), starty=100 * np.mean(np.array(nd) > 0), nadSPY=np.median(nd), p10=np.quantile(nd, .1), spelnia=np.mean([len(x) for x in RA[v].values()])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r303_odleglosc.csv', index=False); [print(a, ' '.join(TK[t] for t in RA[a][IDX[-1]][:10])) for a in V]
