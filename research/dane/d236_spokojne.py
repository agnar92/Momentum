"""Etap 233: faworyzowanie spółek spokojniejszych niż zwykle (odchylenie od linii ÷ zwykłe ruchy spółki)."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
def spokoj(L, km, ms):   # {m: (nachylenie, {okno: odchylenie ÷ zwykła zmienność})}
    o = {}; x = (np.arange(30) - 14.5)[:, None]; dL = np.vstack([np.full((1, L.shape[1]), np.nan), np.diff(L, axis=0)])
    for m in ms:
        i = km[m]; Y = L[i - 29:i + 1]; b = np.nansum(x * (Y - np.nanmean(Y, 0)), 0) / (x[:, 0] @ x[:, 0]); s = np.nanstd(Y - np.nanmean(Y, 0) - x * b, 0); wo = np.nanstd(dL[i - 28:i + 1], 0); q = {}
        for W in (52, 74, 104): p = dL[max(0, i - 29 - W):i - 29]; q[W] = s / np.maximum(np.where(np.isfinite(p).sum(0) >= 40, np.nanstd(p, 0), wo), .004)
        o[m] = (b, q)
    return o
def rankingi(rk, C):   # wartość: (kolejność, z której liczy się „pierwsza 30”)
    o = {}
    def F(n, f, W=74): o[n] = {m: [int(t) for t in f(np.array(v, int), C[m][0][np.array(v, int)], C[m][1][W][np.array(v, int)])] for m, v in rk.items()}
    r_ = lambda a: np.argsort(np.argsort(a)); zak = lambda v, q, ok: np.r_[v[:30][ok[:30]], v[:30][~ok[:30]]]   # pierwsza 30 ta sama, spełniające najpierw
    F('baza: najbardziej strome', lambda v, b, q: v)
    for n in (15, 20, 30): F(f'najspokojniejsze z {n}', lambda v, b, q, n=n: np.r_[v[:n][np.argsort(q[:n], kind='stable')], v[n:30]])
    F('przy zakupie bez najnerwowszej 1/3', lambda v, b, q: zak(v, q, q <= np.quantile(q, 2 / 3) if len(q) else q > 0)); F('przy zakupie bez nerwowszej połowy', lambda v, b, q: zak(v, q, q <= np.median(q) if len(q) else q > 0)); F('zawsze bez najnerwowszej 1/3', lambda v, b, q: v[q <= np.quantile(q, 2 / 3)] if len(q) else v); F('zawsze bez nerwowszej połowy', lambda v, b, q: v[q <= np.median(q)] if len(q) else v)
    F('miejsca: stromość 75 %, spokój 25 %', lambda v, b, q: v[np.argsort(.75 * r_(-b) + .25 * r_(q), kind='stable')]); F('miejsca: po połowie', lambda v, b, q: v[np.argsort(r_(-b) + r_(q), kind='stable')]); F('kontrola: przy zakupie bez najspokojniejszej 1/3', lambda v, b, q: zak(v, q, q >= np.quantile(q, 1 / 3) if len(q) else q > 0))
    for W in (52, 104): F(f'przy zakupie bez najnerwowszej 1/3 (zwykłe ruchy z {W} tyg.)', lambda v, b, q: zak(v, q, q <= np.quantile(q, 2 / 3) if len(q) else q > 0), W)
    return o
def m24(r): c = np.r_[1, np.cumprod(1 + r)]; return 100 * np.mean(c[24:] < c[:-24])
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, _, KO, _ = Z4.gpw(); rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); K = {m: km[IDX.get_loc(m)] for m in rk}; gk = GP_['WIG20+40+80']
    with np.errstate(all='ignore'): CU, CG = spokoj(Lw_, K, rk), spokoj(zl['L'], zl['km'], zl['ms'])
    RU, RG = rankingi(rk, CU), rankingi(gk[0], CG); Ru = {m: np.nan_to_num(RW[IDX.get_loc(m)]) for m in IDX}; D_ = {('USA', n): (v, Ru, {}) for n, v in RU.items()} | {('GPW', n): (v, gk[1], {}) for n, v in RG.items()}
    for kr, C, v in (('USA', CU, rk), ('GPW', CG, gk[0])): print(kr, 'nerwowa 1/3 w pierwszej 10 / 30, %', [round(100 * np.mean([np.mean(C[m][1][74][np.array(x[:n], int)] > np.quantile(C[m][1][74][np.array(x, int)], 2 / 3)) for m, x in v.items() if len(x) > 40])) for n in (10, 30)], 'kwantyle miary w puli', np.quantile(np.concatenate([C[m][1][74][np.array(x, int)] for m, x in v.items() if m.year >= 2012]), [1 / 3, 2 / 3]).round(2))
    with mp.Pool(initializer=Z4.ini16, initargs=(D_,)) as p:
        for kr, okr, o8, k, nt in (('USA', T1, T8, .001, len(TK)), ('GPW', ('2010-02', '2026-11'), ('2007-02', '2009-12'), .003, len(KO))):
            N_ = list(RU); g = np.random.default_rng(219); PL = [tuple(np.nonzero(g.random(nt) < .5)[0].tolist()) for _ in range(40)]; f = lambda ok, po=0, bz=None: p.map(Z4.jed, [((kr, n), ok, {}, k, bz[j] if bz else (), po) for j, n in enumerate(N_)], 1); R, R8, RP = f(okr), f(o8), f(okr, 1); H_ = p.map(Z4.jed, [((kr, n), okr, {}, k, q, 0) for n in N_ for q in PL], 4); h = len(R[0][0]) // 2; hh = lambda j: [x[0] for x in H_[40 * j:40 * j + 40]]
            T = pd.DataFrame([dict(n=n, CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:h]), II=cagr(r[0][h:]), r21_23=cagr(r[0][-71:-35]), minus24=m24(r[0]), dd08=dd(z[0]), po_pod=cagr(q[0]), pol50=np.median([cagr(x) for x in hh(j)]), polSh=np.median([sh(x) for x in hh(j)]), lepsze=100 * np.mean([sh(a) > sh(b) for a, b in zip(hh(j), hh(0))]), t=nw(r[0] - R[0][0]) if j else np.nan, zak=r[3]) for j, (n, r, z, q) in enumerate(zip(N_, R, R8, RP))]); print(kr); print(T.round(1).assign(Sh=T.Sh.round(2), polSh=T.polSh.round(2)).to_string(index=False)); T.round(3).to_csv(f'../wyniki/r283_spokojne_{kr.lower()}.csv', index=False)
