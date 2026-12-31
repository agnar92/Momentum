"""Etap 232: czy faworyzować równy wzrost (R², odchylenie od linii wobec zwykłych ruchów spółki)."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
def cechy(L, km, ms):   # {m: nachylenie, R², odchylenie, zwykła zmienność spółki (74 tyg. przed oknem), zmienność w oknie}
    o = {}; x = (np.arange(30) - 14.5)[:, None]; dL = np.vstack([np.full((1, L.shape[1]), np.nan), np.diff(L, axis=0)])
    for m in ms:
        i = km[m]; Y = L[i - 29:i + 1]; b = np.nansum(x * (Y - np.nanmean(Y, 0)), 0) / (x[:, 0] @ x[:, 0]); e = Y - np.nanmean(Y, 0) - x * b; p = dL[max(0, i - 103):i - 29]; n = np.isfinite(p).sum(0); s = np.nanstd(e, 0); wo = np.nanstd(dL[i - 28:i + 1], 0); o[m] = dict(b=b, r2=1 - np.nanvar(e, 0) / np.maximum(np.nanvar(Y, 0), 1e-12), s=s, zw=np.where(n >= 40, np.nanstd(p, 0), wo), wo=wo)
    return o
def rankingi(rk, C, rng):
    o = {}; F = lambda n, f: o.__setitem__(n, {m: [int(t) for t in f(np.array(v, int), {k: a[np.array(v, int)] for k, a in C[m].items()})] for m, v in rk.items()}); top = lambda k: lambda v, c: v[:30][np.argsort(k(c)[:30], kind='stable')]; r_ = lambda a: np.argsort(np.argsort(-a))
    F('baza: najbardziej strome', lambda v, c: v); F('z 30: najrówniejsze (R²)', top(lambda c: -c['r2'])); F('z 30: najrówniejsze wobec zwykłych ruchów', top(lambda c: c['s'] / c['zw'])); F('z 30: najrówniejsze wobec ruchów w oknie', top(lambda c: c['s'] / c['wo'])); F('z 30: najmniej równe (R²)', top(lambda c: c['r2'])); F('z 30: najmniej równe wobec zwykłych ruchów', top(lambda c: -c['s'] / c['zw']))
    for g in (.6, .8, .9): F(f'tylko R² ≥ {g}', lambda v, c, g=g: v[c['r2'] >= g])
    F('średnia miejsc: stromość i R²', lambda v, c: v[np.argsort(r_(c['b']) + r_(c['r2']), kind='stable')]); F('stromość × R²', lambda v, c: v[np.argsort(-c['b'] * c['r2'], kind='stable')]); F('stromość ÷ zwykła zmienność', lambda v, c: v[np.argsort(-c['b'] / c['zw'], kind='stable')])
    for z in range(20): F(f'los{z}', lambda v, c: rng.permutation(v[:30]))
    return o
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, _, KO, _ = Z4.gpw(); rng = np.random.default_rng(232); rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); K = {m: km[IDX.get_loc(m)] for m in rk}
    with np.errstate(all='ignore'): CU, CG = cechy(Lw_, K, rk), cechy(zl['L'], zl['km'], zl['ms'])
    gk = GP_['WIG20+40+80']; RU, RG = rankingi(rk, CU, rng), rankingi(gk[0], CG, rng); Ru = {m: np.nan_to_num(RW[IDX.get_loc(m)]) for m in IDX}; D_ = {('USA', n): (v, Ru, {}) for n, v in RU.items()} | {('GPW', n): (v, gk[1], {}) for n, v in RG.items()}; ST = {'USA': (T1, T8, .001, len(TK)), 'GPW': (('2010-02', '2026-11'), ('2007-02', '2009-12'), .003, len(KO))}
    for kr, C, v, R in (('USA', CU, rk, Ru), ('GPW', CG, gk[0], gk[1])):
        W = {'R²': [], 'zwykłe ruchy': []}
        for m in v:
            if m < pd.Period(ST[kr][0][0], 'M') - 1 or m + 1 not in R or len(v[m]) < 30: continue
            t = np.array(v[m][:30], int); r = R[m + 1][t]
            for n, k in (('R²', -C[m]['r2'][t]), ('zwykłe ruchy', (C[m]['s'] / C[m]['zw'])[t])): q = np.argsort(k); W[n].append((r[q[:10]].mean(), r[q[10:20]].mean(), r[q[20:]].mean()))
        for n, a in W.items(): a = np.array(a); d = a[:, 0] - a[:, 2]; print(kr, n, 'zwrot nast. mies. (% × 12): równe / środek / nierówne', (a.mean(0) * 1200).round(1), 't różnicy', round(nw(d), 1))
        t = np.concatenate([C[m]['r2'][np.array(v[m][:30], int)] for m in v]); print(kr, 'R² w pierwszej 30, kwartyle', np.quantile(t, [.1, .25, .5, .75]).round(2), 'korelacja R² ze stromością w puli', round(np.mean([pd.Series(C[m]['r2'][np.array(v[m], int)]).corr(pd.Series(C[m]['b'][np.array(v[m], int)]), method='spearman') for m in v]), 2))
    with mp.Pool(initializer=Z4.ini16, initargs=(D_,)) as p:
        for kr, (okr, o8, k, nt) in ST.items():
            N_ = [n for n in RU if not n.startswith('los')]; g = np.random.default_rng(219); PL = [tuple(np.nonzero(g.random(nt) < .5)[0].tolist()) for _ in range(20)]; f = lambda ok, bz=(): p.map(Z4.jed, [((kr, n), ok, {}, k, bz, 0) for n in N_], 1); R, R8 = f(okr), f(o8); H_ = p.map(Z4.jed, [((kr, n), okr, {}, k, q, 0) for n in N_ for q in PL], 4); LO = [cagr(x[0]) for x in p.map(Z4.jed, [((kr, f'los{z}'), okr, {}, k, (), 0) for z in range(20)], 2)]; h = len(R[0][0]) // 2
            T = pd.DataFrame([dict(n=n, CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:h]), II=cagr(r[0][h:]), r21_23=cagr(r[0][-71:-35]), dd08=dd(z[0]), pol50=np.median([cagr(x[0]) for x in H_[20 * j:20 * j + 20]]), polSh=np.median([sh(x[0]) for x in H_[20 * j:20 * j + 20]]), t=nw(r[0] - R[0][0]) if j else np.nan, zak=r[3]) for j, (n, r, z) in enumerate(zip(N_, R, R8))]); print(kr); print(T.round(1).assign(Sh=T.Sh.round(2), polSh=T.polSh.round(2)).to_string(index=False)); print('losowe 10 z 30:', np.quantile(LO, [.1, .5, .9]).round(1)); T.round(3).to_csv(f'../wyniki/r282_rownosc_{kr.lower()}.csv', index=False)
