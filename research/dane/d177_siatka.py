"""Etap 191: siatka momentum (6-12, z ostatnim miesiącem i bez) × okno bety (5/3/1 rok) × limit."""
import multiprocessing as mp
from d174_finviz import *   # noqa: F403
OK_ = {60: 24, 36: 24, 12: 12}; LIM = (2, 1.5, 1.2, 1); MO = [(j, 0) for j in range(6, 13)] + [(j, 1) for j in range(6, 13)]; BE = [(None, None)] + [(o, l) for o in OK_ for l in LIM]; nm = lambda j, p: f'{j}−1' if p else f'{j}'; NU = (5, 10, 20); ST = ((1, 0), (3, 0), (3, 1), (3, 2))
def beta(i, L, o):
    a = max(0, i - o + 1); X, y = Rx[a:i + 1, L], sr_[a:i + 1][:, None]; ok = np.isfinite(X) & np.isfinite(y); n = np.maximum(ok.sum(0), 1); Y, Z = np.where(ok, y, 0), np.where(ok, X, 0); my, mx = Y.sum(0) / n, Z.sum(0) / n; return np.where(ok.sum(0) >= OK_[o], np.where(ok, (Z - mx) * (Y - my), 0).sum(0) / np.maximum(np.where(ok, (Y - my) ** 2, 0).sum(0), 1e-9), np.nan)
def dane(m):
    c = cechy(m); L = c['L'][c['kap']]; i = IDX.get_loc(m); return m, (L, {(j, p): np.nan_to_num(zwrot(i, L, j - p, p), nan=-9) for j, p in MO}, {o: beta(i, L, o) for o in OK_})
def start(d): global DA; DA = d
def bieg_(a):
    (mo, be, od, do) = a; M = pd.period_range(od, do, freq='M'); LI = []
    for m in M:
        L, z, b = DA[m - 1]; z = z[mo]; u = z > -9
        if be[0]: u = u & (b[be[0]] < be[1])
        LI.append(L[u][np.argsort(-z[u], kind='stable')[:20]])
    o = []
    for N in NU:
        for fr, p in ST:
            w = {}; r = np.empty(len(M))
            for q, m in enumerate(M):
                x_ = RW[IDX.get_loc(m)]; k = 0
                if q == 0 or (q - p) % fr == 0: v = {t: 1 / N for t in LI[q][:N]}; k = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); w = v
                g = sum(y * x_[t] for t, y in w.items()); r[q] = g - k; w = {t: y * (1 + x_[t]) / (1 + g) for t, y in w.items()}
            o.append(r)
    return np.array(o)
if __name__ == '__main__':
    MM = pd.period_range('2008-01', '2026-10', freq='M')
    with mp.Pool() as p: da = dict(p.map(dane, MM, 4))
    KO_ = [(m, b) for m in MO for b in BE]; A = [(m, b, '2012-02', '2026-11') for m, b in KO_] + [(m, b, '2008-02', '2012-01') for m, b in KO_]
    with mp.Pool(initializer=start, initargs=(da,)) as p: W = p.map(bieg_, A, 4)
    n = len(KO_); s = SR.loc['2012-02':'2026-11'].values; H = 89; T = []; md = lambda f, X: float(np.median([f(x) for x in X])); sh = lambda x: x.mean() / x.std() * 12 ** .5
    for i, (m, b) in enumerate(KO_): X = W[i]; c = [cagr(x) for x in X]; T.append(dict(mom=nm(*m), skip=m[1], J=m[0], okno=b[0] or 0, limit=b[1] or 9, CAGR=np.median(c), DD=md(dd, X), Sh=md(sh, X), bije=int(sum(x > cagr(s) for x in c)), pol1=md(lambda x: cagr(x[:H]), X), pol2=md(lambda x: cagr(x[H:]), X), do23=md(lambda x: cagr(x[:143]), X), n20=np.median(c[8:]), DD20=md(dd, X[8:]), c08=md(cagr, W[n + i]), dd08=md(dd, W[n + i]), t=nw(X.mean(0) - s)))
    T = pd.DataFrame(T); T.round(3).to_csv('../wyniki/r241_siatka.csv', index=False); print('SPY', round(cagr(s), 1), 'połowy', round(cagr(s[:H]), 1), round(cagr(s[H:]), 1), 'do 2023', round(cagr(s[:143]), 1)); T['b'] = [f'{o // 12} l <{x:g}' if o else 'bez' for o, x in zip(T.okno, T.limit)]; od = list(dict.fromkeys(T.mom)); ob = list(dict.fromkeys(T.b))
    for k in ('CAGR', 'DD', 'Sh'): print('\n' + k); print(T.pivot(index='mom', columns='b', values=k).loc[od, ob].round(1 if k != 'Sh' else 2).to_string())
    kol = ['CAGR', 'DD', 'Sh', 'bije', 'pol1', 'pol2', 'do23', 'n20', 'DD20', 'c08', 'dd08']; print('\nMOMENTUM (mediana po 13 betach)'); print(T.groupby('mom', sort=False)[kol].median().round(2).to_string()); print('\nBETA (mediana po 14 momentum)'); print(T.groupby('b', sort=False)[kol].median().round(2).to_string()); print('\nz ostatnim / bez:'); print(T.groupby('skip')[kol].median().round(2).to_string())
    g = T.nlargest(10, 'pol1'); print('\ntrwałość: korelacja rang połów', round(T.pol1.rank().corr(T.pol2.rank()), 2), 'tylko momentum bez bety', round(T[T.okno == 0].pol1.rank().corr(T[T.okno == 0].pol2.rank()), 2), '10 najlepszych 1. połowy: potem', round(g.pol2.median(), 1), 'wszystkie', round(T.pol2.median(), 1), list(zip(g.mom, g.b))); g = T.nlargest(10, 'CAGR'); print('najlepsze całość', [(a, b, round(c, 1), round(d)) for a, b, c, d in zip(g.mom, g.b, g.CAGR, g.DD)]); print('zakres t', T.t.min().round(1), T.t.max().round(1))
    for o in OK_:
        co = []
        for m in pd.period_range('2012-01', '2025-10', freq='M')[::3]: L, _, b = da[m]; i = IDX.get_loc(m) + 12; f = beta(i, L, 12); u = np.isfinite(f) & np.isfinite(b[o]); co.append(pd.Series(b[o][u]).rank().corr(pd.Series(f[u]).rank()))
        print('beta', o, 'mies. -> beta następnych 12 mies., kor. rang', round(np.mean(co), 2))
    import matplotlib.colors as mc; f, ax = plt.subplots(1, 2, figsize=(14, 7), sharey=True)
    for a, k, tt, cm in ((ax[0], 'CAGR', 'Zysk rocznie, % (S&P 500: 14,2)', 'RdYlGn'), (ax[1], 'DD', 'Największy spadek, % (S&P 500: −24)', 'RdYlGn')):
        Z = T.pivot(index='mom', columns='b', values=k).loc[od, ob]; a.imshow(Z, cmap=cm, aspect='auto', norm=mc.TwoSlopeNorm(14.2, 8, 26) if k == 'CAGR' else None); a.set_xticks(range(len(ob)), [x.replace('.', ',') for x in ob], rotation=60); a.set_yticks(range(len(od)), od); a.set_title(tt); [a.text(j, i, f'{Z.iloc[i, j]:.0f}', ha='center', va='center', fontsize=9) for i in range(len(od)) for j in range(len(ob))]
    ax[0].set_ylabel('momentum w miesiącach („−1” = bez ostatniego miesiąca)'); f.suptitle('Najmocniejsze spółki ≥ 10 mld USD: okres momentum × beta (z ilu lat, limit), II 2012 – XI 2026, mediana 12 ustawień'); plt.tight_layout(); plt.savefig('../wyniki/r241_siatka.png', dpi=130)
