"""Etap 260: ta sama zasada (czas w kanale > 80 %, dziś w kanale, wzrost × czas) dla prostej z 30 tygodni … całej historii; USA (100 największych) i GPW."""
import sys
import d274_gpw_kanal as GP
from d257_tempo import *   # noqa: F403
ZT = {'30 tyg.': 30, '1 rok': 52, '2 lata': 104, '5 lat': 260}
def tyg(Y):   # macierz tygodni × spółki (log): wzrost na rok, czas, dziś, kąt
    n = len(Y); x = np.arange(n) - (n - 1) / 2; my = Y.mean(0); b = (x[:, None] * Y).sum(0) / (x ** 2).sum(); e = Y - my - np.outer(x, b); km = round(.3 * n); sz = 2 * np.abs(b) * np.sqrt((km * km - 1) / 12); return np.exp(52.18 * b) - 1, (np.abs(e) <= sz).mean(0), np.abs(e[-1]) <= sz, b
def mies_(h, okno):
    T = np.arange(len(h))[:, None].astype(float); g = np.isfinite(h); n = np.maximum(g.sum(0), 1); Y = np.where(g, h, 0); mx = (T * g).sum(0) / n; my = Y.sum(0) / n; vx = (T ** 2 * g).sum(0) / n - mx ** 2; b = ((T * Y).sum(0) / n - mx * my) / np.maximum(vx, 1e-9); e = h - my - b * (T - mx); st = len(h) - 1 - g.argmax(0); km = 36 if okno else np.maximum(36, np.round(.3 * st)); sz = 2 * np.abs(b) * np.sqrt((km ** 2 - 1.) / 12); ok = (n >= 36) & (st >= 36) & g[-1]
    return np.where(ok, np.exp(12 * b) - 1, np.nan), (g & (np.abs(e) <= sz)).sum(0) / n, np.abs(e[-1]) <= sz
def listy(P, h, k, LC, j, RA, IL, m):   # RA[nazwa][m]
    C = {n: tyg(LC[j - w + 1:j + 1][:, P]) for n, w in ZT.items() if j >= w - 1}; C |= {'10 lat': mies_(h[max(k - 120, 0):k + 1][:, P], 1), 'cała historia': mies_(h[:k + 1][:, P], 0)}
    for n in (*ZT, '10 lat', 'cała historia'):
        c = C.get(n)
        for a in ('zasada', 'bez warunków'):
            if c is None: RA.setdefault(f'{n}, {a}', {})[m] = []; continue
            f = np.isfinite(c[0]) & (c[0] > 0) & ((c[1] > .8) & c[2] if a == 'zasada' else True); q = np.nonzero(f)[0]; RA.setdefault(f'{n}, {a}', {})[m] = P[q[np.argsort(-(c[0] * c[1])[q], kind='stable')]].tolist(); IL.setdefault(f'{n}, {a}', []).append(len(q))
    kt = C['30 tyg.'][3] if '30 tyg.' in C else np.full(len(P), np.nan); q = np.nonzero(np.isfinite(kt))[0]; RA.setdefault('kąt z 30 tygodni', {})[m] = P[q[np.argsort(-kt[q], kind='stable')]].tolist(); IL.setdefault('kąt z 30 tygodni', []).append(len(q))
if __name__ == '__main__':
    gpw = sys.argv[1] == 'GPW'; RA, IL, PU = {}, {}, {}
    if gpw: IDXx, RWx, FINx, KO = GP.IDX, GP.RW, GP.FIN, list(GP.W.columns); H = np.log(GP.W.values); d0 = 0; LC = GP.LC; KN = GP.KON; sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in KO]); T0 = ('2010-02', '2026-11'); start = '2009-12'
    else:
        IDXx, RWx, FINx, KO = IDX, RW, FIN, TK; H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; T0 = ('2012-02', '2026-11'); start = '2012-01'
        for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
        TY = pd.read_pickle(os.environ['TYG']); D = pd.DataFrame({t: TY[t][~TY[t].index.duplicated()] for t in TK if t in TY}).sort_index().reindex(columns=TK); LC = np.log(D.ffill(limit=2).values.astype(float)); mi = (D.index - pd.Timedelta(days=2)).to_period('M'); KN = pd.Series(range(len(D)), index=mi).groupby(level=0).last()
    cov = []
    with np.errstate(all='ignore'):
        for m in pd.period_range(start, IDXx[-1], freq='M'):
            i = IDXx.get_loc(m)
            if gpw: P = np.nonzero(ix & FINx[i])[0]
            else: y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]
            PU[m] = P; j = KN[m]; cov.append(np.isfinite(LC[j][P]).mean()); listy(P, H, d0 + i, LC, j, RA, IL, m)
    print('pokrycie tygodniami', round(min(cov), 2), round(np.mean(cov), 2)); f = GP.biegG if gpw else bieg48
    V = [(n, 10, 10, 3) for n in RA if 'kąt' not in n] + [(n, 10, 10, 1) for n in RA if 'zasada' in n] + [('kąt z 30 tygodni', 10, 30, 1)]; zad = [(*v, mr, pod, T0, False, ()) for v in V for pod in (0, 1) for mr in range(1, v[3] + 1)]
    with mp.Pool(initializer=GP.ini if gpw else ini48, initargs=(RA, {})) as p: R = p.map(f, zad, 3)
    pu = np.array([RWx[IDXx.get_loc(m)][PU[m - 1]].mean() for m in pd.period_range(*T0, freq='M')]); n2 = len(pu) // 2; md = lambda q, v, pod: np.median([q(x[0]) for z, x in zip(zad, R) if z[:4] == v and z[5] == pod]); T = []
    for v in V: T.append(dict(wersja=v[0], poza=v[2], co=v[3], CAGR=md(cagr, v, 0), DD=md(dd, v, 0), Sh=md(sh, v, 0), po_pod=md(cagr, v, 1), I=md(lambda x: cagr(x[:n2]), v, 0), II=md(lambda x: cagr(x[n2:]), v, 0), zak=np.mean([x[1] for z, x in zip(zad, R) if z[:4] == v and z[5] == 0]), spelnia=np.mean(IL[v[0]]), mies_lt10=100 * np.mean(np.array(IL[v[0]]) < 10)))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv(f'../wyniki/r310_{sys.argv[1].lower()}.csv', index=False); print('pula po równo', round(cagr(pu), 1), round(dd(pu)), round(cagr(pu[:n2]), 1), round(cagr(pu[n2:]), 1))
    if not gpw: s = SR.loc[T0[0]:T0[1]].values; print('SPY', round(cagr(s), 1), round(dd(s)), round(cagr(s[:n2]), 1), round(cagr(s[n2:]), 1))
