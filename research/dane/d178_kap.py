"""Etap 192: przedziały kapitalizacji × momentum 6-9 × beta 5 lat."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
I = np.inf; USD = {'2–5 mld': (2, 5), '5–10 mld': (5, 10), 'mid 2–10 mld': (2, 10), '10–20 mld': (10, 20), '20–50 mld': (20, 50), '50–200 mld': (50, 200), 'large 10–200 mld': (10, 200), 'mega > 200 mld': (200, I), '≥ 10 mld': (10, I)}; MIEJ = {'miejsca 1–50': (1, 50), 'miejsca 51–100': (51, 100), 'miejsca 101–200': (101, 200), 'miejsca 201–500': (201, 500), 'miejsca 501–1000': (501, 1000), 'miejsca 1–500': (1, 500), 'miejsca 1–1000': (1, 1000)}
PR_ = {**{k: ('u', *v) for k, v in USD.items()}, **{k: ('m', *v) for k, v in MIEJ.items()}}; LB = {'bez limitu': 99, 'beta < 2': 2, 'beta < 1,2': 1.2}; MJ = (6, 7, 8, 9); MR_ = pd.period_range('2012-02', '2026-11', freq='M')
def dane2(m):
    i = IDX.get_loc(m); j = IDX.get_loc(pd.Period(f'{m.year}-01', 'M')); L = MAJ[m.year]; L = L[np.isfinite(Gx[i, L])]; k = np.array([KAP.get((m.year, TK[t]), np.nan) for t in L]) * np.exp(CUM[i, L] - CUM[j, L]) / 1e9; return m, (L, k, pd.Series(k).rank(ascending=False).values, {q: np.nan_to_num(zwrot(i, L, q), nan=-9) for q in MJ}, beta(i, L, 60))
def start2(d): global D2; D2 = d
def maska(m, p): L, k, r, z, b = D2[m]; t, a, c = p; return (k >= a) & (k < c) if t == 'u' else (r >= a) & (r <= c)
def b2(a):
    p, q, lb, kz = a; LI = []
    for m in MR_:
        L, k, r, z, b = D2[m - 1]; u = maska(m - 1, p) & (z[q] > -9)
        if lb < 99: u &= b < lb
        LI.append(L[u][np.argsort(-z[q][u], kind='stable')[:20]])
    o = []
    for N in NU:
        for fr, f in ST:
            w = {}; R_ = np.empty(len(MR_))
            for n, m in enumerate(MR_):
                x_ = RW[IDX.get_loc(m)]; c = 0
                if n == 0 or (n - f) % fr == 0: v = {t: 1 / N for t in LI[n][:N]}; c = kz * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); w = v
                g = sum(y * x_[t] for t, y in w.items()); R_[n] = g - c; w = {t: y * (1 + x_[t]) / (1 + g) for t, y in w.items()}
            o.append(R_)
    return np.array(o)
if __name__ == '__main__':
    with mp.Pool() as p: d2 = dict(p.map(dane2, [m - 1 for m in MR_], 4))
    start2(d2); print('liczebność w styczniu:'); print(pd.DataFrame({n: {y: int(maska(pd.Period(f'{y}-01', 'M'), v).sum()) for y in range(2012, 2027, 2)} for n, v in PR_.items() if v[0] == 'u'}).T.to_string()); print('najmniejsza na liście (mld):', {y: round(np.nanmin(d2[pd.Period(f'{y}-01', 'M')][1]), 1) for y in range(2012, 2027, 2)})
    A = [(PR_[n], q, lb, kz) for n in PR_ for lb in LB.values() for q in MJ for kz in (.001, .003)]
    with mp.Pool(initializer=start2, initargs=(d2,)) as p: W = dict(zip(A, p.map(b2, A, 4)))
    s = SR.loc[str(MR_[0]):str(MR_[-1])].values; H = 89; md = lambda f, X: float(np.median([f(x) for x in X])); sh = lambda x: x.mean() / x.std() * 12 ** .5; O = (('2012–16', 0, 59), ('2017–23', 59, 143), ('2024–26', 143, 178)); T = []; K = {}
    for n in PR_:
        pu = np.array([RW[IDX.get_loc(m), d2[m - 1][0][maska(m - 1, PR_[n])]].mean() for m in MR_]); K[n, 'pula'] = pu
        for bn, lb in LB.items():
            X = np.concatenate([W[PR_[n], q, lb, .001] for q in MJ]); X3 = np.concatenate([W[PR_[n], q, lb, .003] for q in MJ]); c = np.array([cagr(x) for x in X]); K[n, bn] = X.mean(0); T.append(dict(przedzial=n, beta=bn, CAGR=np.median(c), q10=np.quantile(c, .1), q90=np.quantile(c, .9), DD=md(dd, X), Sh=md(sh, X), bijeSPY=100 * np.mean(c > cagr(s)), koszt03=md(cagr, X3), pula=cagr(pu), pulaDD=dd(pu), nad_pula=np.median(c) - cagr(pu), t_pula=nw(X.mean(0) - pu), t_SPY=nw(X.mean(0) - s), pol1=md(lambda x: cagr(x[:H]), X), pol2=md(lambda x: cagr(x[H:]), X), **{o: md(lambda x: cagr(x[a:b]), X) - cagr(s[a:b]) for o, a, b in O}, **{f'N{N}': np.median(np.r_[tuple(c[12 * g + 4 * i:12 * g + 4 * i + 4] for g in range(4))]) for i, N in enumerate(NU)}))
    T = pd.DataFrame(T); print('SPY', round(cagr(s), 1), round(dd(s))); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r242_kapitalizacja.csv', index=False)
    x = pd.PeriodIndex([MR_[0] - 1, *MR_]).to_timestamp(how='end'); f, ax = plt.subplots(1, 2, figsize=(14, 7)); C = {'mid 2–10 mld': 'tab:orange', '10–20 mld': 'tab:green', '20–50 mld': 'tab:olive', '50–200 mld': 'tab:blue', 'mega > 200 mld': 'tab:purple'}
    for n, r, c in sorted([(n, K[n, 'beta < 2'], c) for n, c in C.items()] + [('S&P 500', s, 'gray')], key=lambda q: -cagr(q[1])): ax[0].plot(x, np.r_[1, np.cumprod(1 + r)], color=c, lw=2.6 if n == 'S&P 500' else 1.8, label=f'{n}: {cagr(r):.1f} %, spadek {dd(r):.0f} %'.replace('.', ','))
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 30])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].grid(alpha=.3); ax[0].set_title('Momentum 6–9 mies., beta < 2, wg wielkości spółki (średnia z ustawień)')
    t = T[T.beta == 'beta < 2'].set_index('przedzial').loc[list(C)]; y = np.arange(len(t)); ax[1].bar(y - .2, t.pula, .4, color='lightgray', label='wszystkie spółki z grupy, po równo'); ax[1].bar(y + .2, t.CAGR, .4, color=list(C.values()), label='najmocniejsze z grupy'); ax[1].axhline(cagr(s), color='k', ls='--', lw=1, label='S&P 500'); [ax[1].text(i + d, v + .3, f'{v:.1f}'.replace('.', ','), ha='center', fontsize=9) for i in range(len(t)) for d, v in ((-.2, t.pula.iloc[i]), (.2, t.CAGR.iloc[i]))]; ax[1].set_xticks(y, list(C)); ax[1].legend(fontsize=9); ax[1].set_title('Zysk rocznie, %: ile dokłada momentum w każdej grupie'); plt.tight_layout(); plt.savefig('../wyniki/r242_kapitalizacja.png', dpi=130)
