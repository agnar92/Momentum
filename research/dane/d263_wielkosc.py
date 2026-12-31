"""Etap 251, ostatnia próba: wybór wg tempa, niepewność w wielkości pozycji (1/s albo Kelly)."""
from d257_tempo import *   # noqa: F403
def ini62(a, w): global WB62; WB62 = w; ini48(a, None)
def bieg62(a):   # część najwyżej 20 %
    import d257_tempo as D; v, w, mr, pod, okr, bz = a
    if w != 'równe':
        W = WB62[int(v[:3]), w]
        class Wg(dict):
            def __getitem__(s, m): f = W[m]; t = [x for x in D.RN[v][m] if x not in bz][:10]; med = sum(f[x] for x in t) / max(len(t), 1); return {x: min(f[x], 2 * med) for x in f}
        D.WN = Wg()
    return D.bieg48((v, 10, 10, 3, mr, pod, okr, w != 'równe', bz))
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}; WA = {}; O = []; ss = SR.reindex(IDX).fillna(0).values; cs = np.cumsum(np.log1p(ss)); osM = pd.period_range('1962-01', IDX[-1], freq='M'); q = pd.read_parquet('sp500_mies.parquet'); mk = pd.Series(q.r.values, index=pd.PeriodIndex(q.m, freq='M')).reindex(osM).fillna(0).values; X = np.full_like(H, np.nan); X[1:] = np.diff(H, axis=0) - mk[1:, None]; age = {}; D12 = np.full_like(H, np.nan); D12[12:] = H[12:] - H[:-12]; M12 = np.fmax.accumulate(D12, 0); DZ = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); k = d0 + i
            for K in (100, 500):
                P = np.argsort(-kap, kind='stable')[:K]; P = P[kap[P] > 0]; x = X[1:k + 1][:, P]; g = np.isfinite(x); ok = (g.sum(0) >= 12) & np.isfinite(H[k, P]); x0 = np.where(g, x, 0); wiek = np.arange(k)[::-1][:, None]; lat = g.sum(0) / 12; OC = {}
                for h in (5, 10, 999):
                    w = np.where(g, .5 ** (wiek / (12 * h)), 0); sw = w.sum(0); a = (w * x0).sum(0) / sw; n = sw ** 2 / (w ** 2).sum(0); s2 = (w * (x0 - a) ** 2).sum(0) / sw * n / np.maximum(n - 1, 1); se2 = s2 / n; p = a[ok].mean(); t2 = max(a[ok].var() - se2[ok].mean(), .05 * a[ok].var()); f = t2 / (t2 + se2); po = p + (a - p) * f; nm = 'bez zapominania' if h == 999 else f'H {h}'; OC[f'Bayes {nm}'] = po
                    OC[f'sama średnia {nm}'] = a
                    if h == 77: OC[f'dolna granica {nm}'] = a - np.sqrt(se2); OC[f'prawdopodobieństwo {nm}'] = po / np.sqrt(f * se2)
                b, r2, l, z, bn = cechy(H[:, P], M12[:, P], k); te = nach(H[:, P], k, 24); OC['etap 248 cała historia'] = np.where((b > 0) & (bn > 0) & (l >= 2.95) & (np.abs(z) <= 2) & np.isfinite(te), (np.exp(12 * bn) - 1) * r2, -9)
                hh = H[max(0, k - 180):k + 1][:, P]; D = hh[12:] - hh[:-12]; M = np.where(np.isfinite(D).any(0), np.nanmax(np.where(np.isfinite(D), D, -9), 0), np.nan); b, r2, l, z, bn = cechy(hh, np.vstack([M] * len(hh)), len(hh) - 1); OC['okno 15 lat'] = np.where((b > 0) & (bn > 0) & (l >= 2.95) & (np.abs(z) <= 2), (np.exp(12 * bn) - 1) * r2, -9)
                x5 = X[max(1, k - 59):k + 1][:, P]; vol = np.nanstd(x5, 0); vol = np.maximum(vol, .03)
                for a in ('sama średnia H 5', 'sama średnia H 10', 'sama średnia bez zapominania', 'Bayes H 10', 'okno 15 lat'):
                    v = np.where(ok & np.isfinite(OC[a]), OC[a], -9); q = np.argsort(-v, kind='stable'); q = q[v[q] > -5]; RA.setdefault(f'{K} {a}', {})[m] = P[q].tolist(); pb = OC['Bayes H 10']; WA.setdefault('1/s', {}).setdefault((K, m), dict(zip(P.tolist(), (1 / vol).tolist()))); WA.setdefault('Kelly', {}).setdefault((K, m), dict(zip(P.tolist(), (np.maximum(pb, 1e-4) / vol ** 2).tolist()))); t = q[:10]; e = dict(k=K, a=a, wiek=np.median(lat[t]), mlode5=100 * (lat[t] < 5).mean(), mlode10=100 * (lat[t] < 10).mean(), tempo5=np.median([100 * (np.exp(12 * np.nanmean(x5[:, c] + mk[max(1, k - 59):k + 1])) - 1) for c in t]), kor=np.nan)
                    if i + 12 < len(IDX): zy = FIN[i + 12, P]; ex = np.where(zy, CUM[i + 12, P] - CUM[i, P] - (cs[i + 12] - cs[i]), 0); e.update(kor=pd.Series(v[q]).corr(pd.Series(ex[q]), method='spearman'))
                    O.append(e)
                    if m == IDX[-1]: DZ[K, a] = ' '.join(f'{TK[P[c]]}' for c in t)
    D = pd.DataFrame(O).groupby(['k', 'a']).mean().round(2); V = list(RA); ST = pd.period_range('2012-02', '2021-12', freq='M')[::3]; VV = [(v, w) for v in V for w in ('równe', '1/s', 'Kelly')]
    pul = {(v, w): {m: 1 for m in RA[v]} for v, w in VV}; WB = {(K, w): {m: WA[w][K, m] for m in RA['100 okno 15 lat']} for K in (100, 500) for w in ('1/s', 'Kelly')}
    zad = [(v, w, mr, pod, T1, ()) for v, w in VV for pod in (0, 1) for mr in (1, 2, 3)] + [(v, w, (m - 1).month, 0, (str(m), T1[1]), ()) for v, w in VV for m in ST]
    with mp.Pool(initializer=ini62, initargs=(RA, WB)) as p: R = dict(zip([z[:5] for z in zad], p.map(bieg62, zad, 6))); B3 = dict(zip(VV, p.map(bieg62, [(v, w, 1, 0, T1, tuple(R[v, w, 1, 0, T1][2][:3])) for v, w in VV], 2)))
    md = lambda f, v, pod: np.median([f(R[(*v, mr, pod, T1)][0]) for mr in (1, 2, 3)]); T = []
    for v in VV: nd = [cagr(R[(*v, (m - 1).month, 0, (str(m), T1[1]))][0]) - cagr(SR.loc[str(m):T1[1]].values) for m in ST]; e = D.loc[int(v[0][:3]), v[0][4:]]; T.append(dict(wersja=v[0], wagi=v[1], CAGR=md(cagr, v, 0), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:89]), v, 1), II=md(lambda x: cagr(x[89:]), v, 1), bez3=cagr(B3[v][0]), zak=np.mean([R[(*v, mr, 0, T1)][1] for mr in (1, 2, 3)]), starty=100 * np.mean(np.array(nd) > 0), nad=np.median(nd), p10=np.quantile(nd, .1), kor=e.kor, wiek=e.wiek, mlode5=e.mlode5, mlode10=e.mlode10, tempo5=e.tempo5))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2), kor=T.kor).to_string(index=False)); T.round(3).to_csv('../wyniki/r301_wielkosc.csv', index=False); [print(a, b) for a, b in DZ.items()]
