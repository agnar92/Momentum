"""Etap 190: sortowanie po 6 miesiącach z różnymi limitami bety."""
import multiprocessing as mp
from d174_finviz import *   # noqa: F403
I = np.inf; BE = {'bez limitu': None, 'beta < 2': (-I, 2), 'beta < 1,5': (-I, 1.5), 'beta < 1,2': (-I, 1.2), 'beta < 1': (-I, 1), 'beta < 0,8': (-I, .8), 'beta 0,5–1,5': (.5, 1.5), 'beta 1–2': (1, 2), 'beta > 1': (1, I), 'beta > 1,2': (1.2, I), 'beta > 1,5': (1.5, I), 'beta > 2': (2, I)}
US = [(N, fr, p) for N in (5, 10, 20) for fr, p in ((1, 0), (3, 0), (3, 1), (3, 2))]
def pul(m, b, los=None):
    c = cechy(m); u = c['kap'] & (c['r6'] > -9); v = u if b is None else u & (c['b'] >= b[0]) & (c['b'] < b[1])
    if los is not None: j = np.nonzero(u)[0]; v = np.zeros(len(u), bool); v[np.random.default_rng([los, m.ordinal]).choice(j, int((u & (c['b'] >= b[0]) & (c['b'] < b[1])).sum()), replace=False)] = True
    L, z = c['L'][v], c['r6'][v]; return L[np.argsort(-z, kind='stable')]
def przeb(a):
    b, od, do, los = a; M = pd.period_range(od, do, freq='M'); LI = [pul(m - 1, b, los) for m in M]; o = []
    for N, fr, p in US:
        w = np.zeros(len(TK)); r = np.empty(len(M))
        for q, m in enumerate(M):
            k = 0
            if q == 0 or (q - p) % fr == 0: v = np.zeros(len(TK)); v[LI[q][:N]] = 1 / N; k = .001 * np.abs(v - w).sum(); w = v
            x = RW[IDX.get_loc(m)]; g = w @ x; r[q] = g - k; w = w * (1 + x) / (1 + g)
        o.append(r)
    return o, np.mean([len(x) for x in LI])
if __name__ == '__main__':
    A = [(b, '2012-02', '2026-11', None) for b in BE.values()] + [(b, '2008-02', '2012-01', None) for b in BE.values()]; NP = ['beta < 1,5', 'beta < 1', 'beta > 1', 'beta > 1,5']; AP = [(BE[n], '2012-02', '2026-11', z) for n in NP for z in range(60)]
    with mp.Pool() as p: W = p.map(przeb, A + AP, 2)
    s = SR.loc['2012-02':'2026-11']; s8 = SR.loc['2008-02':'2012-01']; se = lambda r: pd.Series(r, s.index); O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11')); T = []; med = lambda f, X: np.median([f(x) for x in X]); n0 = len(BE); X0 = W[0][0]
    for i, n in enumerate(BE):
        X, ile = W[i]; c = np.array([cagr(x) for x in X]); w = dict(beta=n, pula=ile, CAGR=np.median(c), min=c.min(), max=c.max(), DD=med(dd, X), Sh=med(lambda x: x.mean() / x.std() * 12 ** .5, X), bije_SPY=int((c > cagr(s)).sum()), bije_bez=int((c > [cagr(x) for x in X0]).sum()), t_SPY=nw(np.mean(X, 0) - s.values), t_bez=nw(np.mean(X, 0) - np.mean(X0, 0)) if i else np.nan, bez3=med(lambda x: bez(se(x), s), X), **{o: med(lambda x: cagr(se(x).loc[a:b]), X) - cagr(s.loc[a:b]) for o, a, b in O}, N5=np.median(c[:4]), N10=np.median(c[4:8]), N20=np.median(c[8:]), CAGR08=med(cagr, W[n0 + i][0]), DD08=med(dd, W[n0 + i][0]))
        if n in NP: j = 2 * n0 + 60 * NP.index(n); w['plac_CAGR'] = 100 * np.mean([med(cagr, x[0]) < w['CAGR'] for x in W[j:j + 60]]); w['plac_DD'] = 100 * np.mean([med(dd, x[0]) < w['DD'] for x in W[j:j + 60]])
        T.append(w)
    T = pd.DataFrame(T); print('SPY', round(cagr(s), 1), round(dd(s)), '2008-11', round(cagr(s8), 1), round(dd(s8))); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r240_beta.csv', index=False)
    print('spadki wg liczby spółek (5/10/20):', {n: [round(med(dd, W[i][0][a:a + 4])) for a in (0, 4, 8)] for i, n in enumerate(BE)})
    x = pd.PeriodIndex([s.index[0] - 1, *s.index]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); K = {'bez limitu': 'tab:cyan', 'beta < 2': 'tab:blue', 'beta < 1,5': 'tab:green', 'beta < 1': 'tab:olive', 'beta > 1,5': 'tab:red'}; P = [(n, np.mean(W[list(BE).index(n)][0], 0), c) for n, c in K.items()] + [('S&P 500', s.values, 'gray')]
    for n, r, c in sorted(P, key=lambda q: -cagr(q[1])):
        v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2.6 if n == 'S&P 500' else 1.8, label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); print(n, round(cagr(r), 1), round(dd(r)))
        if n in ('S&P 500', 'beta < 1', 'beta > 1,5'): ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.6)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 30, 50])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Najmocniejsze z 6 miesięcy, spółki ≥ 10 mld USD, różna beta (średnia z 12 ustawień), II 2012 – XI 2026'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r240_beta.png', dpi=130)
