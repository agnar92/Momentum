"""Etap 196: 5 spółek wg samej bety; beta < 1,5 i 5 najmocniejszych z 6 mies."""
import multiprocessing as mp
from d183_beta_najpierw import *   # noqa: F403
def szereg(d, pr, sort):   # kolejność spółek po filtrze
    L, k, r, b = d; u = k & (r > -9)
    if sort == '6m': return L[u & (b < pr)] if pr < 99 else L[u]
    if sort == 'beta': u = u & np.isfinite(b); return L[u][np.argsort(-b[u], kind='stable')]
    if sort == '-beta': u = u & np.isfinite(b); return L[u][np.argsort(b[u], kind='stable')]
    n = int(sort); q, bb = L[u][:n], np.nan_to_num(b[u][:n], nan=-9); return q[np.argsort(-bb, kind='stable')]
def bg(M, pr, sort, N, fr=1, st=0, do=None, bez_=()):
    w = {}; r = np.empty(len(M)); wk = {}; tr = 0
    for q, m in enumerate(M):
        i = IDX.get_loc(m); k = 0
        if q == 0 or (q - st) % fr == 0:
            L = [t for t in szereg(D3[m - 1], pr, sort) if t not in bez_]
            if do: z = [t for t in w if t in set(L[:do])]; L = z + [t for t in L if t not in set(z)][:N - len(z)]
            elif N: L = L[:N]
            v = {t: 1 / len(L) for t in L}; k = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); tr += len(set(v) - set(w)); w = v
        x = RW[i]; g = sum(a * x[t] for t, a in w.items())
        for t, a in w.items(): wk[t] = wk.get(t, 0) + a * x[t]
        r[q] = g - k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in w.items()}
    return r, wk, tr
if __name__ == '__main__':
    with mp.Pool() as p: D3 = dict(p.map(dane3, pd.period_range('2008-01', '2026-10', freq='M'), 4))
    M = pd.period_range('2012-02', '2026-11', freq='M'); M8 = pd.period_range('2008-02', '2012-01', freq='M'); s = SR.loc['2012-02':'2026-11'].values; H = 89; T = []; KR = {}
    def w(n, r, **k): return dict(co=n, CAGR=cagr(r), DD=dd(r), Sh=r.mean() / r.std() * 12 ** .5, t=nw(r - s) if n != 'SPY' else 0, I=cagr(r[:H]), II=cagr(r[H:]), l17_23=cagr(r[59:143]), do2023=cagr(r[:143]), r2026=100 * (np.prod(1 + r[-11:]) - 1), okna36=okna(pd.Series(r), pd.Series(s), 36), **k)
    T.append(w('SPY', s))
    W = [('A 5 najwyższych bet', 99, 'beta', 5, None), ('A 10 najwyższych bet', 99, 'beta', 10, None), ('A 20 najwyższych bet', 99, 'beta', 20, None), ('A 5 najniższych bet', 99, '-beta', 5, None), ('A 5 najwyższych bet z pierwszej 20 (6 m)', 99, '20', 5, None), ('A 5 najwyższych bet z pierwszej 50 (6 m)', 99, '50', 5, None)]
    for pr, pn in ((1.5, 'beta < 1,5'), (2, 'beta < 2'), (99, 'bez limitu')):
        for N in (5, 10, 20): W.append((f'B {pn}, {N} najm.', pr, '6m', N, None))
        W += [(f'B {pn}, 5 najm., trzymaj w pierwszych {d}', pr, '6m', 5, d) for d in (15, 30)]
    W.append(('B beta < 1,5, wszystkie po równo', 1.5, '6m', 0, None))
    for n, pr, so, N, d in W:
        r, wk, tr = bg(M, pr, so, N, do=d); top = sorted(wk, key=wk.get)[-3:]; kw = [bg(M, pr, so, N, 3, z, d)[0] for z in range(3)] if not d else []; r8 = bg(M8, pr, so, N, do=d)[0]; KR[n] = r; T.append(w(n, r, kwart=np.median([cagr(x) for x in kw]) if kw else np.nan, kwDD=np.median([dd(x) for x in kw]) if kw else np.nan, bez3=cagr(bg(M, pr, so, N, do=d, bez_=set(top))[0]), top=' '.join(TK[t] for t in top[::-1]), kupna_rok=tr / len(M) * 12, c08=cagr(r8), dd08=dd(r8)))
    T = pd.DataFrame(T); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r246_piec.csv', index=False); y = np.array([m.year for m in M]); f_ = lambda r: {int(z): round(100 * (np.prod(1 + r[y == z]) - 1)) for z in np.unique(y)}
    for n in ('B beta < 1,5, 5 najm.', 'B beta < 1,5, 5 najm., trzymaj w pierwszych 30', 'A 5 najwyższych bet'): print(n, f_(KR[n]))
    print('SPY', f_(s)); m = pd.Period('2026-10', 'M'); print('koniec X:', [TK[t] for t in szereg(D3[m], 1.5, '6m')[:5]])
    x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in (('S&P 500', s, 'gray'), ('Beta < 1,5, 5 najmocniejszych, wymiana co miesiąc', KR['B beta < 1,5, 5 najm.'], 'tab:blue'), ('Beta < 1,5, 5 najmocniejszych, trzymane w pierwszych 30', KR['B beta < 1,5, 5 najm., trzymaj w pierwszych 30'], 'tab:green'), ('5 spółek z najwyższą betą (bez momentum)', KR['A 5 najwyższych bet'], 'tab:red')):
        v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.25, .5, 1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); ax[0].legend(fontsize=9); ax[0].set_title('5 spółek ≥ 10 mld USD: według bety i według 6 miesięcy przy becie < 1,5'); ax[1].set_title('Spadek od szczytu, %'); [z.grid(alpha=.3) for z in ax]; plt.tight_layout(); plt.savefig('../wyniki/r246_piec.png', dpi=130)
