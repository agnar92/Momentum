"""Etap 240: coroczne sprawdzanie, czy tempo linii 5-letniej się utrzymuje."""
from d242_dlugoterminowe import *   # noqa: F403
def ini20(*a): global RAN, NA, WC; RAN, NA, WC = a
def bieg20(a):   # wyb: ranking; tol: tolerancja (None = trzymaj bez sprawdzania; 'los' = sprzedaż losowa z prawd. p); mr: miesiąc przeglądu
    wyb, tol, mr, pod, z, p, bez = a; rng = np.random.default_rng(z); bz = set(bez); N = 10; w, bs, cash, out, zak, spr, okazji, strata, brut = {}, {}, 1., [], 0, 0, 0, 0., 0.; ms = pd.period_range(*T1, freq='M'); wk = {}
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; prz = q == 0 or d.month == mr
        for t in list(w):
            zle = not FIN[i, t]
            if prz and q and not zle and tol is not None:
                okazji += 1; zle = rng.random() < p if tol == 'los' else not (NA[d][t] >= WC[d][t] * (1 - tol) and NA[d][t] > 0)
                spr += zle
            if zle: x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if prz:
            for t in [t for t in RAN[wyb][d] if t not in w and t not in bz][:N - len(w)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = bs[t] = x; ob += x; zak += 1
        for t, v in w.items(): wk[t] = wk.get(t, 0) + v / tot * RW[i + 1][t]
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z_ = brut + strata; strata = min(z_, 0); brut = 0.; f = 1 - .19 * max(z_, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), zak / len(out) * 12, spr / max(okazji, 1), sorted(wk, key=wk.get)[::-1]
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); RA = {k: {} for k in 'ABCD'}; NA_, WC_ = {}, {}; O = []
    with np.errstate(all='ignore'):
        for m in [m for m in rk if m >= pd.Period('2012-01', 'M')]:
            i = IDX.get_loc(m); k = km[i]; b, s = linie5(Lw_, k)[260]; b0 = linie5(Lw_, k - 52)[260][0]; NA_[m], WC_[m] = np.nan_to_num(b, nan=-9), np.nan_to_num(b0, nan=9); P = np.array(rk[m]); g = np.isfinite(b[P]) & np.isfinite(b0[P]); P = P[g]; so = lambda v, u: P[u][np.argsort(-v[u], kind='stable')].tolist(); x, y = b[P], b0[P]; ut = (x >= y) & (x > 0); RA['A'][m] = so(x, x > 0); RA['B'][m] = so(x, ut); RA['C'][m] = so(x - y, x > 0); RA['D'][m] = so(x / np.maximum(s[P], .01), ut)
            st = np.zeros(len(P), bool); st[np.argsort(-x)[:30]] = True
            for lat in (1, 3):
                if m + 12 * lat <= pd.Period('2026-11', 'M'): r = np.prod(1 + np.where(FIN[i + 1:i + 1 + 12 * lat][:, P], RW[i + 1:i + 1 + 12 * lat][:, P], 0), 0) ** (1 / lat) - 1; up = x >= y; O.append((lat, m, r[up].mean(), r[~up].mean(), r[st & up].mean() if (st & up).any() else np.nan, r[st & ~up].mean() if (st & ~up).any() else np.nan, np.mean(up), np.mean(up[st])))
    O = pd.DataFrame(O, columns=['lat', 'm', 'rośnie', 'maleje', '30 stromych, rośnie', '30 stromych, maleje', 'ud', 'ud30'])
    for lat, g in O.groupby('lat'):
        def tn(d): d = d.dropna().values; u = d - d.mean(); L = 12 * lat; v = (u @ u + 2 * sum((1 - j / (L + 1)) * (u[j:] @ u[:-j]) for j in range(1, L + 1))) / len(u); return d.mean() / (v / len(u)) ** .5
        print('następne', lat, 'lat, % rocznie:', (100 * g.iloc[:, 2:6].mean()).round(1).to_dict(), 't', round(tn(g['rośnie'] - g['maleje']), 1), round(tn(g['30 stromych, rośnie'] - g['30 stromych, maleje']), 1), 'udział z rosnącym tempem', round(100 * g.ud.mean()), 'wśród 30', round(100 * g.ud30.mean()))
    V = [('A', None), ('A', 0.), ('B', None), ('B', 0.), ('B', .1), ('B', .25), ('C', 0.), ('C', .1), ('D', None), ('D', 0.), ('D', .1), ('D', .25)]; s = SR.loc[T1[0]:T1[1]].values; pods = lambda x: ((1 + .81 * (np.prod(1 + x) - 1)) ** (12 / len(x)) - 1) * 100
    with mp.Pool(initializer=ini20, initargs=(RA, NA_, WC_)) as p:
        R = p.map(bieg20, [(*v, mr, pod, 0, 0, ()) for v in V for pod in (0, 1) for mr in range(1, 13)], 4); G = lambda j, pod: R[24 * j + 12 * pod:24 * j + 12 * pod + 12]; j0 = V.index(('B', 0.)); pr = np.mean([x[2] for x in G(j0, 0)]); LO = p.map(bieg20, [('B', 'los', mr, 0, z, pr, ()) for z in range(5) for mr in range(1, 13)], 4); B10 = p.map(bieg20, [('B', 0., mr, 0, 0, 0, tuple(G(j0, 0)[mr - 1][3][:10])) for mr in range(1, 13)], 2)
    md = lambda f, X: np.median([f(x[0]) for x in X]); T = pd.DataFrame([dict(wybor=v[0], sprawdzanie='brak' if v[1] is None else f'≥ {100 - 100 * v[1]:.0f} % tempa', CAGR=md(cagr, G(j, 0)), min=min(cagr(x[0]) for x in G(j, 0)), max=max(cagr(x[0]) for x in G(j, 0)), DD=md(dd, G(j, 0)), Sh=md(sh, G(j, 0)), po_pod=md(cagr, G(j, 1)), I=md(lambda x: cagr(x[:89]), G(j, 1)), II=md(lambda x: cagr(x[89:]), G(j, 1)), minus24=md(lambda x: dod(x)[0], G(j, 0)), zak=np.mean([x[1] for x in G(j, 0)]), sprzedane=100 * np.mean([x[2] for x in G(j, 0)])) for j, v in enumerate(V)])
    print('SPY', round(cagr(s), 1), round(dd(s)), 'po podatku', round(pods(s), 1), round(pods(s[:89]), 1), round(pods(s[89:]), 1)); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r290_tempo5lat.csv', index=False); print('B, sprzedaż losowa tej samej częstości: mediana', round(md(cagr, LO), 1), 'spadek', round(md(dd, LO)), '| B bez 10 najlepszych', round(md(cagr, B10), 1)); m = max(RA['B']); print('dziś', m, 'B:', [(TK[t], round(100 * WC_[m][t], 2), round(100 * NA_[m][t], 2)) for t in RA['B'][m][:12]]); j = list(TK).index('AVGO'); print('AVGO tempo 5 lat w styczniu', {str(q): round(100 * NA_[q][j], 2) for q in NA_ if q.month == 1})
