"""Etap 199: X-1 w rankingu a odrzucanie spółek po skoku w ostatnim miesiącu."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
MOM_ = {'6': (6, 0), '6−1': (5, 1), '7−1': (6, 1), '9−1': (8, 1), '12': (12, 0), '12−1': (11, 1)}; M = pd.period_range('2012-02', '2026-11', freq='M')
def dn(m):
    c = cechy(m); L = c['L'][c['kap']]; i = IDX.get_loc(m); return m, (L, {k: np.nan_to_num(zwrot(i, L, *v), nan=-9) for k, v in MOM_.items()}, Rx[i, L], beta(i, L, 60))
def st1(d): global DN; DN = d
def bn(a):
    k, sk, b2, N, K = a; w = {}; r = np.empty(len(M))
    for n, m in enumerate(M):
        L, z, x1, b = DN[m - 1]; u = z[k] > -9
        if sk: u = u & (np.nan_to_num(x1) <= .15)
        if b2: u = u & (np.nan_to_num(b, nan=9) < 2)
        P_ = L[u][np.argsort(-z[k][u], kind='stable')]; top = set(P_[:K * N]); c = [t for t in w if t in top]; c += [t for t in P_[:N * 2] if t not in set(c)][:N - len(c)]; v = {t: 1 / N for t in c}; ko = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); x = RW[IDX.get_loc(m)]; g = sum(a_ * x[t] for t, a_ in v.items()); r[n] = g - ko; w = {t: a_ * (1 + x[t]) / (1 + g) for t, a_ in v.items()}
    return r
if __name__ == '__main__':
    with mp.Pool() as p: d = dict(p.map(dn, [m - 1 for m in M], 4))
    KL = [(k, s, b) for k in MOM_ for s, b in ((0, 0), (1, 0), (0, 1), (1, 1))]; US = [(N, K) for N in (5, 10, 20) for K in (1, 3)]
    with mp.Pool(initializer=st1, initargs=(d,)) as p: R = p.map(bn, [(*a, *u) for a in KL for u in US], 4)
    md = lambda f, X: float(np.median([f(x) for x in X])); T = [dict(ranking=k, bez_skoku=s, beta2=b, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(lambda x: x.mean() / x.std() * 12 ** .5, X), I=md(lambda x: cagr(x[:89]), X), II=md(lambda x: cagr(x[89:]), X)) for j, (k, s, b) in enumerate(KL) for X in [R[j * 6:j * 6 + 6]]]; T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r249_minus1.csv', index=False)
    for k in MOM_:
        o = []
        for m in M[:-2]:
            L, z, x1, b = d[m - 1]; i = IDX.get_loc(m - 1); j = np.argsort(-z[k], kind='stable')[:20]; o.append(pd.DataFrame(dict(m=m, s=x1[j] > .15, f1=RW[i + 1, L[j]], f3=np.expm1(CUM[i + 3, L[j]] - CUM[i, L[j]]))))
        o = pd.concat(o); print(k, 'po skoku %', round(100 * o.s.mean()), 'nast. mies. skok/reszta', (100 * o.groupby('s').f1.mean()).round(2).to_dict(), 'mediana', (100 * o.groupby('s').f1.median()).round(2).to_dict(), '3 mies.', (100 * o.groupby('s').f3.mean()).round(1).to_dict(), 'odch. mies.', (100 * o.groupby('s').f1.std()).round(1).to_dict(), 'spadek > 15 % w mies.', (100 * o.groupby('s').f1.apply(lambda q: (q < -.15).mean())).round(1).to_dict())
