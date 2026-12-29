"""Etap 197: K spółek o najwyższej becie, z nich N o największym wzroście z 6 mies."""
import multiprocessing as mp
from d183_beta_najpierw import *   # noqa: F403
def pula(d, K):
    L, k, r, b = d; u = np.nonzero(k & (r > -9) & np.isfinite(b))[0]; j = np.sort(u[np.argsort(-b[u], kind='stable')[:K]]); return L[j], r[j], b[j]   # kolejność wg 6 mies. zachowana
def bk(M, K, N, fr=1, st=0, plus=False, los=None, bez_=()):
    w = {}; sp = 0.; r = np.empty(len(M)); wk = {}
    for q, m in enumerate(M):
        i = IDX.get_loc(m); k = 0
        if q == 0 or (q - st) % fr == 0:
            L, z, _ = PU[K, m - 1]; u = [t for t, a in zip(L, z) if t not in bez_ and (a > 0 or not plus)]
            if los is not None: u = list(los.permutation(u))
            u = u[:N] if N else u; n = N if plus else len(u); v = {t: 1 / n for t in u}; k = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); w = v; sp = 1 - sum(v.values())
        x = RW[i]; g = sum(a * x[t] for t, a in w.items()) + sp * sr_[i]
        for t, a in w.items(): wk[t] = wk.get(t, 0) + a * x[t]
        r[q] = g - k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in w.items()}; sp *= (1 + sr_[i]) / (1 + g)
    return r, wk
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M')
    with mp.Pool() as p: D3 = dict(p.map(dane3, AM, 4))
    KS = (10, 20, 30, 50, 100, 200); PU = {(K, m): pula(D3[m], K) for K in KS for m in AM}; M = pd.period_range('2012-02', '2026-11', freq='M'); M8 = pd.period_range('2008-02', '2012-01', freq='M'); s = SR.loc['2012-02':'2026-11'].values; H = 89; T = []; KR = {}; rng = np.random.default_rng(197)
    print('najniższa beta w puli (mediana / dziś):', {K: (round(np.median([PU[K, m - 1][2].min() for m in M]), 2), round(PU[K, AM[-1]][2].min(), 2)) for K in KS}); print('SPY', round(cagr(s), 1), round(dd(s)))
    for K in KS:
        for N in (5, 10):
            if N >= K: continue
            r, wk = bk(M, K, N); top = sorted(wk, key=wk.get)[-3:]; kw = [bk(M, K, N, 3, z)[0] for z in range(3)]; rp = bk(M, K, N, plus=True)[0]; al = bk(M, K, 0)[0]; r8 = bk(M8, K, N)[0]; lo = [cagr(bk(M, K, N, los=rng)[0]) for _ in range(60)]; KR[K, N] = r
            T.append(dict(K=K, N=N, CAGR=cagr(r), DD=dd(r), Sh=r.mean() / r.std() * 12 ** .5, t=nw(r - s), I=cagr(r[:H]), II=cagr(r[H:]), r2026=100 * (np.prod(1 + r[-11:]) - 1), okna36=okna(pd.Series(r), pd.Series(s), 36), kwart=np.median([cagr(x) for x in kw]), kwDD=np.median([dd(x) for x in kw]), tylko_plus=cagr(rp), plusDD=dd(rp), cala_pula=cagr(al), pulaDD=dd(al), losowe=np.median(lo), centyl=100 * np.mean(np.array(lo) < cagr(r)), bez3=cagr(bk(M, K, N, bez_=set(top))[0]), top=' '.join(TK[t] for t in top[::-1]), c08=cagr(r8), dd08=dd(r8)))
    T = pd.DataFrame(T); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r247_najwyzsza_beta.csv', index=False); m = AM[-1]; print('koniec X, K=50:', [TK[t] for t in PU[50, m][0][:5]])
    x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in [('S&P 500', s, 'gray')] + [(f'5 najmocniejszych z {K} o najwyższej becie', KR[K, 5], c) for K, c in ((10, 'tab:red'), (20, 'tab:orange'), (50, 'tab:blue'), (100, 'tab:green'))]: v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.2)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.5, 1, 2, 3, 5, 8, 12, 20, 40, 80])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); ax[0].legend(fontsize=9); ax[0].set_title('Najpierw najwyższa beta, potem 5 z największym wzrostem z 6 mies. (≥ 10 mld USD, co miesiąc)'); ax[1].set_title('Spadek od szczytu, %'); [z.grid(alpha=.3) for z in ax]; plt.tight_layout(); plt.savefig('../wyniki/r247_najwyzsza_beta.png', dpi=130)
