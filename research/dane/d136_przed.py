"""Etap 180 B: cechy na 31 XII przed rokiem, w którym spółka urosła ≥ 50 % — AUC w każdym roku 2013–2026 (1000 największych)."""
from f180 import *   # noqa: F403
import multiprocessing as mp
from scipy.stats import rankdata
def rok(y):
    k = DNI.searchsorted(pd.Timestamp(y, 1, 1)) - 1; k1 = min(DNI.searchsorted(pd.Timestamp(y + 1, 1, 1)) - 1, len(DNI) - 1); w = []
    for t in LIS[y]:
        if t in IX and k > 0 and CV[k, IX[t]] == CV[k, IX[t]] and CV[k1, IX[t]] == CV[k1, IX[t]]: w.append(dict(rok=y, t=t, zw=CV[k1, IX[t]] / CV[k, IX[t]] - 1, **cechy(t, k)))
    return pd.DataFrame(w)
def auc(x, w):
    ok = np.isfinite(x); x, w = x[ok], w[ok]; n1 = w.sum(); n0 = len(w) - n1
    return (rankdata(x)[w].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 >= 5 and n0 >= 5 else np.nan
def auc_zm(x, w, d):
    s = q = 0
    for j in np.unique(d[np.isfinite(d)]):
        m = (d == j) & np.isfinite(x); n1 = w[m].sum(); n0 = m.sum() - n1
        if n1 and n0: a = (rankdata(x[m])[w[m]].sum() - n1 * (n1 + 1) / 2); s += a; q += n1 * n0
    return s / q if q else np.nan
if __name__ == '__main__':
    with mp.Pool() as p: X = pd.concat(p.map(rok, range(2013, 2027), 1))
    X.to_pickle(f'{E}/przed.pkl'); F = [c for c in X.columns if c not in ('rok', 't', 'zw')]; A, B = {}, {}
    for y, g in X.groupby('rok'):
        w = (g.zw >= .5).values; d = np.ceil(g.zmiennosc.rank(pct=True) * 10).values; A[y] = {f: auc(g[f].values.astype(float), w) for f in F}; B[y] = {f: auc_zm(g[f].values.astype(float), w, d) for f in F}
    A, B = pd.DataFrame(A), pd.DataFrame(B); w = X.groupby('rok').zw.agg([('n', 'size'), ('zwyc %', lambda x: 100 * (x >= .5).mean())]).round(1); print(w.T.to_string())
    def pod(M):
        h = M[[c for c in M if c < 2026]]; s = np.sign(M[2026] - .5); return pd.DataFrame(dict(a2026=M[2026], sr_13_25=h.mean(axis=1), zgodne=(np.sign(h - .5).eq(s, axis=0)).sum(axis=1), lat=h.notna().sum(axis=1)))
    Z = pod(A).join(pod(B), rsuffix='_przy_tej_samej_zm').sort_values('sr_13_25', ascending=False); print(Z.round(3).to_string()); Z.round(3).to_csv('../wyniki/r230_przed_ruchem.csv')
