"""Etap 239: linia regresji 12 mies. cofnięta o miesiąc wobec momentum 12-1 i linii z 30 tygodni."""
from d242_dlugoterminowe import *   # noqa: F403
from d234_zmniejszanie import symul
def ini19(*a): global KOL2, RM; KOL2, RM = a
def b19(a): n, okr, bez, pod = a; r = symul(KOL2[n], RM, None, okr, {}, .001, bez, pod); return r[0], r[3]
def linia_(L, k, W): x = np.arange(W) - (W - 1) / 2; Y = L[k - W + 1:k + 1]; g = np.isfinite(Y); ok = (g.sum(0) >= .86 * W) & g[-1]; my = np.nanmean(Y, 0); return np.where(ok, np.nansum(x[:, None] * (Y - my), 0) / (x @ x), np.nan)
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); F = {f'linia {W} tyg.' + (', cofnięta o 4' if c else ''): (lambda L, k, W=W, c=c: linia_(L, k - c, W)) for c in (0, 4) for W in (30, 39, 48, 52)} | {n: (lambda L, k, a=a, c=c: L[k - c] - L[k - a]) for n, a, c in (('zwrot 12 mies.', 52, 0), ('zwrot 12-1', 52, 4), ('zwrot 6 mies.', 26, 0), ('zwrot 6-1', 26, 4))}; K = {n: {} for n in F}; O = []
    with np.errstate(all='ignore'):
        for m in rk:
            P = np.array(rk[m]); L = Lw_[:, P]; k = km[IDX.get_loc(m)]; V = {n: f(L, k) for n, f in F.items()}
            for n, v in V.items(): g = np.isfinite(v); K[n][m] = P[g][np.argsort(-v[g], kind='stable')].tolist()
            if m.year >= 2012: D = pd.DataFrame(V).rank(); O.append({(n, b): (D[n].corr(D[b]), len(set(K[n][m][:10]) & set(K[b][m][:10]))) for n in F for b in ('linia 30 tyg.', 'zwrot 12-1')})
    N_ = list(F); Rm = {m: np.nan_to_num(RW[IDX.get_loc(m)]) for m in IDX}; rng = np.random.default_rng(219); PL = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0].tolist()) for _ in range(40)]; s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=ini19, initargs=(K, Rm)) as p: f = lambda ok, pod=0: p.map(b19, [(n, ok, (), pod) for n in N_], 1); R, Q, R8 = f(T1), f(T1, 1), f(T8); H_ = p.map(b19, [(n, T1, q, 0) for n in N_ for q in PL], 4)
    sr = lambda n, b, j: np.mean([o[n, b][j] for o in O]); T = pd.DataFrame([dict(n=n, CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), po_pod=cagr(q[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), r21_23=cagr(r[0][107:143]), dd08=dd(z[0]), pol50=np.median([cagr(x[0]) for x in H_[40 * j:40 * j + 40]]), polSh=np.median([sh(x[0]) for x in H_[40 * j:40 * j + 40]]), t_30=nw(r[0] - R[0][0]) if j else np.nan, zak=r[1], kor30=sr(n, 'linia 30 tyg.', 0), wsp30=sr(n, 'linia 30 tyg.', 1), kor121=sr(n, 'zwrot 12-1', 0), wsp121=sr(n, 'zwrot 12-1', 1)) for j, (n, r, q, z) in enumerate(zip(N_, R, Q, R8))]); print('SPY', round(cagr(s), 1), round(sh(s), 2)); print(T.round(1).assign(Sh=T.Sh.round(2), polSh=T.polSh.round(2), kor30=T.kor30.round(2), kor121=T.kor121.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r289_linia_12_1.csv', index=False)
