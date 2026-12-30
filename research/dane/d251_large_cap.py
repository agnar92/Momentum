"""Etap 243: największe spółki, wzrost z całej historii × staż, 10 najlepszych co roku."""
from d249_cala_historia import *   # noqa: F403
def historia():
    h = pd.read_parquet('historia242.parquet'); h['m'] = pd.PeriodIndex(h.m, freq='M'); Hp = h.pivot_table(index='m', columns='t', values='c', aggfunc='last'); osM = pd.period_range('1962-01', IDX[-1], freq='M'); Hp = np.log(Hp.where(Hp > 0)).reindex(osM); d0 = len(osM) - len(IDX); LM = np.where(FIN, CUM, np.nan); H = np.full((len(osM), len(TK)), np.nan)
    for j, t in enumerate(TK):
        H[d0:, j] = LM[:, j]
        if t in Hp:
            y = Hp[t].values; a, b = np.diff(y[d0:]), np.diff(LM[:, j]); g = np.isfinite(a) & np.isfinite(b)
            if g.sum() >= 12 and np.corrcoef(a[g], b[g])[0, 1] > .8: q = np.nonzero(np.isfinite(LM[:, j]) & np.isfinite(y[d0:]))[0][0]; H[:d0 + q, j] = y[:d0 + q] + LM[q, j] - y[d0 + q]
    return H, d0
def ini22(a): global RN; RN = a
def bieg23(a):   # lista, N, sprzedaż poza, miesiąc przeglądu, podatek, okres, bez
    n, N, poza, mr, pod, okr, bez = a; bz = set(bez); w, bs, cash, out, zak, strata, brut, wk = {}, {}, 1., [], 0, 0., 0., {}; ms = pd.period_range(*okr, freq='M')
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; prz = q == 0 or d.month == mr; r = [t for t in RN[n][d] if t not in bz]; top = set(r[:poza])
        for t in list(w):
            if not FIN[i, t] or (prz and t not in top): x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if prz or len(w) < N:
            for t in [t for t in r if t not in w][:N - len(w)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = bs[t] = x; ob += x; zak += 1
        for t, v in w.items(): wk[t] = wk.get(t, 0) + v / tot * RW[i + 1][t]
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), zak / len(out) * 12, sorted(wk, key=wk.get)[::-1]
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    RA = {}; PO = {}; s = SR.loc[T1[0]:T1[1]].values
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', '2026-10', freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0)); kap = np.nan_to_num(kap); kol = np.argsort(-kap, kind='stable')
            for h_, t0 in (('', 0), (', od 2006', d0)):
                b, sd, l = regr(H, d0 + i, t0); ok = np.isfinite(b) & (l >= 4.9) & (b > 0)
                for K in (50, 100, 200, 500):
                    P = kol[:K]; P = P[(kap[P] > 0) & ok[P]]
                    for n, v in (('premia', b * np.minimum(l / 30, 1)), ('bez premii', b)): RA.setdefault(f'{K} {n}{h_}', {})[m] = P[np.argsort(-v[P], kind='stable')].tolist()
                    if not h_: PO.setdefault(K, []).append(np.nan_to_num(RW[i + 1][kol[:K]]).mean())
    V = [(f'{K} {n}', N, p) for K in (100, 50, 200, 500) for n, N, p in (('premia', 10, 10), ('premia', 10, 20), ('premia', 20, 20), ('premia', 20, 40), ('bez premii', 10, 10))] + [(f'{K} premia, od 2006', N, p) for K in (100, 200, 500) for N, p in ((10, 10), (10, 20), (20, 20))]; pods = lambda x: ((1 + .81 * (np.prod(1 + x) - 1)) ** (12 / len(x)) - 1) * 100; ST = pd.period_range('2012-02', '2021-12', freq='M')
    with mp.Pool(initializer=ini22, initargs=(RA,)) as p:
        R = p.map(bieg23, [(*v, mr, pod, T1, ()) for v in V for pod in (0, 1) for mr in range(1, 13)], 6); G = lambda j, q: R[24 * j + 12 * q:24 * j + 12 * q + 12]; B3 = p.map(bieg23, [(*v, mr, 0, T1, tuple(G(j, 0)[mr - 1][2][:3])) for j, v in enumerate(V) for mr in (1, 4, 7, 10)], 4); Z = p.map(bieg23, [(*v, (m - 1).month, 0, (str(m), T1[1]), ()) for v in V for m in ST], 6)
    md = lambda f, X: np.median([f(x[0]) for x in X]); nad = lambda j: np.array([cagr(Z[j * len(ST) + q][0]) - cagr(SR.loc[str(m):T1[1]].values) for q, m in enumerate(ST)]); T = pd.DataFrame([dict(koszyk=v[0], N=v[1], poza=v[2], CAGR=md(cagr, G(j, 0)), mn=min(cagr(x[0]) for x in G(j, 0)), mx=max(cagr(x[0]) for x in G(j, 0)), DD=md(dd, G(j, 0)), Sh=md(sh, G(j, 0)), po_pod=md(cagr, G(j, 1)), I=md(lambda x: cagr(x[:89]), G(j, 1)), II=md(lambda x: cagr(x[89:]), G(j, 1)), bez3=md(cagr, B3[4 * j:4 * j + 4]), zak=np.mean([x[1] for x in G(j, 0)]), starty=100 * np.mean(nad(j) > 0), nadSPY=np.median(nad(j)), p10=np.quantile(nad(j), .1)) for j, v in enumerate(V)])
    print('SPY', round(cagr(s), 1), round(dd(s)), 'po podatku', round(pods(s), 1), round(pods(s[:89]), 1), round(pods(s[89:]), 1), '| koszyk po równo', {K: (round(cagr(np.array(x)), 1), round(dd(np.array(x)))) for K, x in PO.items()}); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r293_large_cap.csv', index=False)
    for y in range(2012, 2027): m = pd.Period(f'{y}-01', 'M') if y < 2026 else pd.Period('2026-10', 'M'); print(m, ' '.join(TK[t] for t in RA['100 premia'][m][:10]))
    y = np.array([m.year for m in pd.period_range(*T1, freq='M')]); r = G(0, 0)[0][0]; print({int(v): (round(100 * (np.prod(1 + r[y == v]) - 1)), round(100 * (np.prod(1 + s[y == v]) - 1))) for v in np.unique(y)}); print('najwięcej dały', [TK[t] for t in G(0, 0)[0][2][:8]])
