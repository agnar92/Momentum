"""Etap 241: sprawdzanie tempa oknem przesuwanym, rosnącym o rok i na całej historii."""
from d242_dlugoterminowe import *   # noqa: F403
def lin(L, a, k):   # nachylenie i odchylenie na oknie [a, k] (a: jedna liczba albo tablica początków)
    x = np.arange(k + 1)[:, None].astype(float); g = np.isfinite(L[:k + 1]) & (x >= a); n = np.maximum(g.sum(0), 1); Y = np.where(g, L[:k + 1], 0); X = np.where(g, x, 0); mx, my = X.sum(0) / n, Y.sum(0) / n; sxx = (X ** 2).sum(0) - n * mx ** 2; b = ((X * Y).sum(0) - n * mx * my) / np.maximum(sxx, 1e-9); s2 = (Y ** 2).sum(0) / n - my ** 2 - b ** 2 * sxx / n; return np.where((g.sum(0) >= 247) & g[-1], b, np.nan), np.sqrt(np.maximum(s2, 0))
def ini21(*a): global RAN, L_, KM_, FU_; RAN, L_, KM_, FU_ = a
def jeden(t, a, k): y = L_[a:k + 1, t]; g = np.isfinite(y); x = np.nonzero(g)[0].astype(float); return np.polyfit(x, y[g], 1)[0] if g.sum() > 200 else np.nan
def bieg21(a):
    wyb, spos, tol, mr, pod = a; N = 10; w, bs, po, st, cash, out, zak, spr, oka, strata, brut = {}, {}, {}, {}, 1., [], 0, 0, 0, 0., 0.; ms = pd.period_range(*T1, freq='M')
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); k = KM_[i]; tot = cash + sum(w.values()); ob = 0.; prz = q == 0 or d.month == mr
        for t in list(w):
            zle = not FIN[i, t]
            if prz and q and not zle and tol is not None:
                te = FU_[d][t] if spos == 'cała' else jeden(t, po[t] if spos == 'rosnące' else k - 259, k); zle = not (te > 0 and te >= st[t] * (1 - tol)); oka += 1; spr += zle; st[t] = te
            if zle: x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if prz:
            for t in [t for t in RAN[wyb][d] if t not in w][:N - len(w)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = bs[t] = x; ob += x; zak += 1; po[t] = k - 259; st[t] = FU_[d][t] if spos == 'cała' else jeden(t, k - 259, k)
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), zak / len(out) * 12, spr / max(oka, 1)
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); km = [int(x) for x in km]; RA = {n: {} for n in ('strome 5 lat', 'równe 5 lat', 'strome cała', 'równe cała')}; FU = {}; O = []
    with np.errstate(all='ignore'):
        for m in [m for m in rk if m >= pd.Period('2012-01', 'M')]:
            i = IDX.get_loc(m); k = km[i]; P = np.array(rk[m]); L = Lw_[:, P]; b5, s5 = lin(L, k - 259, k); ok = np.isfinite(L[k - 259:k - 254]).any(0); b5 = np.where(ok, b5, np.nan); bf, sf = lin(L, 0, k); bf = np.where(ok, bf, np.nan); so = lambda v, u: (lambda g: P[g][np.argsort(-v[g], kind='stable')].tolist())(np.isfinite(v) & u); FU[m] = lin(Lw_, 0, k)[0]
            RA['strome 5 lat'][m] = so(b5, b5 > 0); RA['równe 5 lat'][m] = so(b5 / np.maximum(s5, .01), b5 > 0); RA['strome cała'][m] = so(bf, bf > 0); RA['równe cała'][m] = so(bf / np.maximum(sf, .01), bf > 0)
            c = {'przesuwane': (b5, lin(L, k - 311, k - 52)[0]), 'rosnące': (lin(L, k - 311, k)[0], lin(L, k - 311, k - 52)[0]), 'cała': (bf, lin(L, 0, k - 52)[0])}; h = ok & np.isfinite(L[max(k - 311, 0):k - 306]).any(0)
            for lat in (1, 3):
                if m + 12 * lat <= pd.Period('2026-11', 'M'):
                    r = np.prod(1 + np.where(FIN[i + 1:i + 1 + 12 * lat][:, P], RW[i + 1:i + 1 + 12 * lat][:, P], 0), 0) ** (1 / lat) - 1
                    for n, (x, y) in c.items(): g = h & np.isfinite(x) & np.isfinite(y); O.append((n, lat, r[g & (x >= y)].mean(), r[g & (x < y)].mean()))
    O = pd.DataFrame(O, columns=['spos', 'lat', 'up', 'dn'])
    for (n, lat), g in O.groupby(['spos', 'lat']): d = (g.up - g.dn).dropna().values; u = d - d.mean(); H = 12 * lat; v = (u @ u + 2 * sum((1 - j / (H + 1)) * (u[j:] @ u[:-j]) for j in range(1, H + 1))) / len(u); print(n, lat, 'lat: tempo ≥', round(100 * g.up.mean(), 1), '<', round(100 * g.dn.mean(), 1), 't', round(d.mean() / (v / len(u)) ** .5, 1))
    V = [(w, s, t) for w in ('strome 5 lat', 'równe 5 lat') for s in ('przesuwane', 'rosnące') for t in (0., .1, .25)] + [(w, 'cała', t) for w in ('strome cała', 'równe cała') for t in (None, 0., .1, .25)]; s = SR.loc[T1[0]:T1[1]].values; pods = lambda x: ((1 + .81 * (np.prod(1 + x) - 1)) ** (12 / len(x)) - 1) * 100
    with mp.Pool(initializer=ini21, initargs=(RA, Lw_, km, FU)) as p: R = p.map(bieg21, [(*v, mr, pod) for v in V for pod in (0, 1) for mr in range(1, 13)], 4)
    G = lambda j, pod: R[24 * j + 12 * pod:24 * j + 12 * pod + 12]; md = lambda f, X: np.median([f(x[0]) for x in X]); T = pd.DataFrame([dict(wybor=v[0], okno=v[1], tol='brak' if v[2] is None else int(100 * v[2]), CAGR=md(cagr, G(j, 0)), mn=min(cagr(x[0]) for x in G(j, 0)), mx=max(cagr(x[0]) for x in G(j, 0)), DD=md(dd, G(j, 0)), Sh=md(sh, G(j, 0)), po_pod=md(cagr, G(j, 1)), I=md(lambda x: cagr(x[:89]), G(j, 1)), II=md(lambda x: cagr(x[89:]), G(j, 1)), minus24=md(lambda x: dod(x)[0], G(j, 0)), zak=np.mean([x[1] for x in G(j, 0)]), sprzed=100 * np.mean([x[2] for x in G(j, 0)])) for j, v in enumerate(V)]); print('SPY', round(cagr(s), 1), round(dd(s)), 'po podatku', round(pods(s), 1), round(pods(s[:89]), 1), round(pods(s[89:]), 1)); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r291_okno.csv', index=False)
    j = list(TK).index('AVGO'); print('AVGO w styczniu: przesuwane / od 2017 rosnące / cała', {str(q): tuple(round(100 * float(x), 2) for x in (lin(Lw_[:, [j]], km[IDX.get_loc(q)] - 259, km[IDX.get_loc(q)])[0][0], lin(Lw_[:, [j]], km[IDX.get_loc(pd.Period('2017-01', 'M'))] - 259, km[IDX.get_loc(q)])[0][0], FU[q][j])) for q in FU if q.month == 1 and q.year >= 2017})
