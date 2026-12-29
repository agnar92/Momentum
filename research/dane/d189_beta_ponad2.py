"""Etap 200: X-1 z betą powyżej progu; wolne miejsca w SPY."""
import multiprocessing as mp
from d188_minus1 import *   # noqa: F403
def s2(d): global D2_; D2_ = d
def b4(a):
    k, lo, hi, N, K, bz = a; w = {}; sp = 0.; r = np.empty(len(M)); wk = {}; il = []
    for n, m in enumerate(M):
        L, z, x1, b = D2_[m - 1]; u = (z[k] > -9) & (b >= lo) & (b < hi) & ~np.isin(L, bz); P_ = L[u][np.argsort(-z[k][u], kind='stable')]; top = set(P_[:K * N]) if N else set(); c = [t for t in w if t in top]; c += [t for t in P_[:2 * N] if t not in set(c)][:N - len(c)]; c = c if N else list(P_); q = N or max(len(c), 1); v = {t: 1 / q for t in c}; ko = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); i = IDX.get_loc(m); x = RW[i]; sp = 1 - sum(v.values()); g = sum(a_ * x[t] for t, a_ in v.items()) + sp * sr_[i]; r[n] = g - ko; il.append(len(P_))
        for t, a_ in v.items(): wk[t] = wk.get(t, 0) + a_ * (x[t] - sr_[i])
        w = {t: a_ * (1 + x[t]) / (1 + g) for t, a_ in v.items()}
    return r, sorted(wk, key=wk.get)[-3:], np.mean(il)
if __name__ == '__main__':
    with mp.Pool() as p: d = dict(p.map(dn, [m - 1 for m in M], 4))
    KL = [(k, lo, hi) for lo, hi in ((-9, 2), (1.5, 99), (2, 99), (2.5, 99), (3, 99)) for k in ('6', '6−1', '7−1', '12', '12−1')]; US = [(N, K) for N in (5, 10) for K in (1, 3)]; A = [(*a, *u, ()) for a in KL for u in US]
    with mp.Pool(initializer=s2, initargs=(d,)) as p: R = p.map(b4, A, 4); B_ = p.map(b4, [(*a[:5], tuple(r[1])) for a, r in zip(A, R)], 4); W0 = p.map(b4, [('6', lo, 99, 0, 1, ()) for lo in (2, 3)])
    md = lambda f, X: float(np.median([f(x) for x in X])); T = []
    for j, (k, lo, hi) in enumerate(KL): X = [r[0] for r in R[4 * j:4 * j + 4]]; T.append(dict(beta='< 2' if lo < 0 else f'≥ {lo}', ranking=k, pula=R[4 * j][2], CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(lambda x: x.mean() / x.std() * 12 ** .5, X), I=md(lambda x: cagr(x[:89]), X), II=md(lambda x: cagr(x[89:]), X), do2023=md(lambda x: cagr(x[:143]), X), r2026=md(lambda x: 100 * (np.prod(1 + x[-11:]) - 1), X), bez3=md(cagr, [b[0] for b in B_[4 * j:4 * j + 4]]), N5K3=cagr(X[1]), N5K3dd=dd(X[1])))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r250_beta_ponad2.csv', index=False); print('cała pula ≥2 / ≥3 po równo', [(round(cagr(w[0]), 1), round(dd(w[0]))) for w in W0])
    L, z, x1, b = d[M[-1] - 1]; u = b >= 2; [print(k, [(TK[t], round(100 * np.expm1(q)), round(e, 1)) for t, q, e in sorted(zip(L[u], z[k][u], b[u]), key=lambda y: -y[1])[:6]]) for k in ('6−1', '12−1')]
