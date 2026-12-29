"""Etap 206: ranking po kącie 9 mies. bez bety i z limitami bety."""
import multiprocessing as mp, inspect
import d198_wyjscia_kat as Z
from d198_wyjscia_kat import *   # noqa: F403
SRC = inspect.getsource(Z.bw); LIM = {'bez bety': 99, 'bez bety, ≥ 2 lata notowań': 8.5, '< 3': 3, '< 2,5': 2.5, '< 2': 2, '< 1,5': 1.5, '< 1,2': 1.2, '< 1': 1}
def go(a):
    od, do, W, N, o, lim, bz = a; ns = dict(vars(Z)); src = SRC.replace('bt[L] < 2', f'bt[L] < {lim}').replace('bt[t] >= 2', f'bt[t] >= {lim}').replace('LN[d, W, 6]; L = PU[d]', 'LN[d, W, 6]; L = PU[d]; L = L[~np.isin(L, BEZ)]').replace('g = e * sum(a_ * x[t] for t, a_ in w.items());', 'g = e * sum(a_ * x[t] for t, a_ in w.items()); [WK.__setitem__(t, WK.get(t, 0) + e * a_ * x[t]) for t, a_ in w.items()];'); ns['BEZ'] = np.array(list(bz), int); ns['WK'] = {}; exec(src, ns); r = ns['bw']((od, do, W, N, o, 0))[0]; return r, sorted(ns['WK'], key=ns['WK'].get)[::-1][:3]
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M')
    with mp.Pool() as p: LN = dict(p.map(lin, [(m, W, 6) for m in AM for W in KATY], 16)); BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}; U9 = [(W, N) for W in KATY for N in NN]; T1, T8 = ('2012-02', '2026-11'), ('2008-02', '2012-01'); OPT = {'bez': dict(K=3), 'z': dict(K=3, vt=.25)}; A = [(*T, W, N, o, l, ()) for T in (T1, T8) for l in LIM.values() for o in OPT.values() for W, N in U9]
    with mp.Pool(initializer=s6, initargs=(LN, PU, BT)) as p: R = p.map(go, A, 6); h = len(A) // 2; B_ = p.map(go, [(*a[:6], tuple(r[1])) for a, r in zip(A[:h], R[:h])], 6)
    s = SR.loc[T1[0]:T1[1]].values; H = 89; sh = lambda x: x.mean() / x.std() * 12 ** .5; md = lambda f, X: float(np.median([f(x) for x in X])); T = []; KR = {}; SER = {}; j = 0
    for l in LIM:
        for o in OPT:
            X = [r[0] for r in R[j:j + 9]]; X8 = [r[0] for r in R[h + j:h + j + 9]]; c = X[4]; KR[l, o] = c; SER[l, o] = X; T.append(dict(beta=l, cel_zm=o, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(sh, X), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), bez3=md(cagr, [b[0] for b in B_[j:j + 9]]), l12_16=md(lambda x: cagr(x[:59]), X), l17_23=md(lambda x: cagr(x[59:143]), X), l24_26=md(lambda x: cagr(x[143:]), X), c08=md(cagr, X8), dd08=md(dd, X8), N10=cagr(c), N10dd=dd(c), N10Sh=sh(c), N10bez3=cagr(B_[j + 4][0]), N10_2026=100 * (np.prod(1 + c[-11:]) - 1), top=' '.join(TK[t] for t in R[j + 4][1]))); j += 9
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r256_kat_beta.csv', index=False)
    for l in LIM:  # różnica do wersji bez bety (≥ 2 lata notowań): ile z 9 ustawień lepszych, t Neweya–Westa (6 mies.) średniej z 9
        for o in OPT:
            Xa, Xb = SER[l, o], SER['bez bety, ≥ 2 lata notowań', o]; q = np.mean(Xa, 0) - np.mean(Xb, 0); u = q - q.mean(); n = len(q); v_ = (u @ u + 2 * sum((1 - k / 7) * (u[k:] @ u[:-k]) for k in range(1, 7))) / n
            print(l, o, 'wyższy zysk', sum(cagr(a) > cagr(b) for a, b in zip(Xa, Xb)), '/9, płytszy spadek', sum(dd(a) > dd(b) for a, b in zip(Xa, Xb)), '/9, Sharpe', sum(sh(a) > sh(b) for a, b in zip(Xa, Xb)), f'/9, różnica {q.mean() * 1200:.1f} pp/rok, t', round(q.mean() / (v_ / n) ** .5, 2) if v_ else '-')
    L_ = pd.DataFrame({k: v for k, v in KR.items() if k[1] == 'z'}).groupby(np.array([m.year for m in pd.period_range(*T1, freq='M')])).apply(lambda q: 100 * ((1 + q).prod() - 1)).round(0); L_['SPY'] = pd.Series(s).groupby(np.array([m.year for m in pd.period_range(*T1, freq='M')])).apply(lambda q: 100 * ((1 + q).prod() - 1)).round(0); print(L_.to_string())
    M_ = pd.period_range(*T1, freq='M'); x = pd.PeriodIndex([M_[0] - 1, *M_]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in (('S&P 500', s, 'gray'), ('Bez bety', KR['bez bety', 'z'], 'tab:red'), ('Beta < 2', KR['< 2', 'z'], 'tab:blue'), ('Beta < 1,5', KR['< 1,5', 'z'], 'tab:green'), ('Beta < 1', KR['< 1', 'z'], 'tab:olive')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.2)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Kąt linii z 9 mies., 10 spółek, sprzedaż poza pierwszą 30, mniejsza pozycja przy wahaniach'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r256_kat_beta.png', dpi=130)
