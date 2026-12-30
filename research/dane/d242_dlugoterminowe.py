"""Etap 238: linie z 2 i 5 lat jako podstawa inwestowania długoterminowego."""
from d226_cem10_linia import *   # noqa: F403
OKN = (30, 52, 104, 156, 260)
def linie5(L, k):
    o = {}
    for W in OKN:
        if k - W + 1 < 0: o[W] = (np.full(L.shape[1], np.nan),) * 2; continue
        x = np.arange(W) - (W - 1) / 2; Y = L[k - W + 1:k + 1]; g = np.isfinite(Y); ok = (g.sum(0) >= .95 * W) & g[-1] & g[:4].any(0); my = np.nanmean(Y, 0); b = np.nansum(x[:, None] * (Y - my), 0) / (x @ x); s = np.nanstd(Y - my - x[:, None] * b, 0); o[W] = (np.where(ok, b, np.nan), np.where(ok, s, np.nan))
    return o
def ini18(*a): global KOL, WYJ; KOL, WYJ = a
def bieg18(a):   # n: ranking; wyj: 'rank' (poza 30) albo '2 lata' (linia 104 tyg. opada); rok: przegląd tylko w styczniu
    (n, wyj, rok), okr, bez, pod = a; N = 10; bz = set(bez); w, bs, cash, out, zak, strata, brut = {}, {}, 1., [], 0, 0., 0.; ms = pd.period_range(*okr, freq='M'); mie = []
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; r = [t for t in KOL[n][d] if t not in bz]; prz = not rok or q == 0 or d.month == 1; r30 = set(r[:30])
        for t in list(w):
            zle = not FIN[i, t] or (prz and ((t not in r30) if wyj == 'rank' else (t not in WYJ[d])))
            if zle: x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if prz or len(w) < N:
            for t in [t for t in r[:30] if t not in w][:N - len(w)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = bs[t] = x; ob += x; zak += 1
        mie.append(len(w)); w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), zak / len(out) * 12, np.mean(mie)
def dod(r):
    c = np.r_[1, np.cumprod(1 + r)]; d = mx = 0
    for x in c < np.maximum.accumulate(c) - 1e-12: d = d + 1 if x else 0; mx = max(mx, d)
    return 100 * np.mean(c[24:] < c[:-24]), mx
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); AM = [m for m in rk if m.year >= 2011]; K = {n: {} for n in (*(f'{W} tyg.' for W in OKN), '30 tyg., tylko z 5-letnią historią', 'zgodne: stromość 5 lat', 'zgodne: równość 5 lat', 'zgodne: stromość 30 tyg.', 'średnia miejsc 30 tyg. i 5 lat')}; WY_ = {}; OP = []
    with np.errstate(all='ignore'):
        for m in AM:
            i = IDX.get_loc(m); P = np.array(rk[m]); l = linie5(Lw_[:, P], km[i]); so = lambda v, u=True: (lambda g: P[g][np.argsort(-v[g], kind='stable')].tolist())(np.isfinite(v) & u)
            for W in OKN: K[f'{W} tyg.'][m] = so(l[W][0])
            h = np.isfinite(l[260][0]); z = h & np.all([l[W][0] > 0 for W in (30, 52, 104, 260)], axis=0); ro = l[260][0] / np.maximum(l[260][1], .01); K['30 tyg., tylko z 5-letnią historią'][m] = so(l[30][0], h); K['zgodne: stromość 5 lat'][m] = so(l[260][0], z); K['zgodne: równość 5 lat'][m] = so(ro, z); K['zgodne: stromość 30 tyg.'][m] = so(l[30][0], z); q = lambda v: pd.Series(v).where(h).rank(pct=True).values; K['średnia miejsc 30 tyg. i 5 lat'][m] = so(q(l[30][0]) + q(l[260][0])); WY_[m] = set(P[~(l[104][0] <= 0)].tolist())
            if m.year:
                for lat in (1, 3, 5):
                    if m + 12 * lat > pd.Period('2026-11', 'M'): continue
                    R = np.where(FIN[i + 1:i + 1 + 12 * lat][:, P], RW[i + 1:i + 1 + 12 * lat][:, P], 0); y = np.prod(1 + R, 0) ** (1 / lat) - 1
                    for nz, v in (('stromość 5 lat', l[260][0]), ('równość 5 lat', ro), ('stromość 30 tyg.', np.where(h, l[30][0], np.nan)), ('stromość 2 lat', l[104][0])):
                        g = np.isfinite(v); p = np.ceil(pd.Series(v[g]).rank(pct=True).values * 5).astype(int); OP.append((nz, lat, m, *[y[g][p == j].mean() for j in range(1, 6)]))
    O = pd.DataFrame(OP, columns=['cecha', 'lat', 'm', 1, 2, 3, 4, 5]); print('średni zwrot roczny następnych 1 / 3 / 5 lat wg piątych części (1 = najsłabsze)'); t_ = O.groupby(['cecha', 'lat'])[[1, 2, 3, 4, 5]].mean() * 100; t_['t 5−1'] = [(lambda x, L: x.mean() / ((lambda u: (u @ u + 2 * sum((1 - j / (L + 1)) * (u[j:] @ u[:-j]) for j in range(1, L + 1))) / len(u))(x - x.mean()) / len(x)) ** .5)((g[5] - g[1]).values, 12 * k[1]) for k, g in O.groupby(['cecha', 'lat'])]; print(t_.round(1).to_string()); t_.round(2).to_csv('../wyniki/r288_piate.csv')
    V = [(f'{W} tyg.', 'rank', r) for r in (0, 1) for W in OKN] + [('30 tyg., tylko z 5-letnią historią', 'rank', 0), ('średnia miejsc 30 tyg. i 5 lat', 'rank', 0), ('średnia miejsc 30 tyg. i 5 lat', 'rank', 1)] + [(n, '2 lata', r) for r in (0, 1) for n in ('zgodne: stromość 5 lat', 'zgodne: równość 5 lat', 'zgodne: stromość 30 tyg.')]
    rng = np.random.default_rng(219); PL = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0].tolist()) for _ in range(40)]; s = SR.loc[T1[0]:T1[1]].values; pods = lambda x: ((1 + .81 * (np.prod(1 + x) - 1)) ** (12 / len(x)) - 1) * 100
    with mp.Pool(initializer=ini18, initargs=(K, WY_)) as p: R = p.map(bieg18, [(v, T1, (), 0) for v in V], 1); Q = p.map(bieg18, [(v, T1, (), 1) for v in V], 1); H_ = p.map(bieg18, [(v, T1, q, 1) for v in V for q in PL], 4)
    T = pd.DataFrame([dict(n=v[0], wyjscie='poza 30' if v[1] == 'rank' else 'linia 2 lat opada', przeglad='rok' if v[2] else 'mies.', CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), po_pod=cagr(q[0]), I=cagr(q[0][:89]), II=cagr(q[0][89:]), minus24=dod(r[0])[0], pod_szczytem=dod(r[0])[1], pol50=np.median([cagr(x[0]) for x in H_[40 * j:40 * j + 40]]), pol10=np.quantile([cagr(x[0]) for x in H_[40 * j:40 * j + 40]], .1), t_30=nw(r[0] - R[0][0]) if j else np.nan, zak=r[1], sp=r[2]) for j, (v, r, q) in enumerate(zip(V, R, Q))]); print('SPY', round(cagr(s), 1), round(dd(s)), 'po podatku', round(pods(s), 1), 'połowy', round(pods(s[:89]), 1), round(pods(s[89:]), 1), dod(s)); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r288_dlugo.csv', index=False)
