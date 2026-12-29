"""Etap 198, dopisek: ostatni miesiąc i obrót na stałych progach, połączenia, bez 3 najlepszych spółek."""
import multiprocessing as mp
from d186_zamiast_bety import *   # noqa: F403
def bs(a):
    (od, do, N, K, o, bez_) = a; MM_ = pd.period_range(od, do, freq='M'); w = {}; r = np.empty(len(MM_)); wk = {}
    for n, m in enumerate(MM_):
        L, M, v, b = D9[m - 1]; i = IDX.get_loc(m); ok = np.array([t not in bez_ for t in L])
        if o.get('b2'): ok &= np.nan_to_num(b, nan=9) < 2
        f = np.ones(len(L), bool)
        if 'mc' in o: f &= -M['mały ostatni miesiąc'] <= o['mc']
        if 'ob' in o: f &= np.nan_to_num(M['rosnący obrót'], nan=9) >= o['ob']
        if not o.get('kup'): ok &= f; f = np.ones(len(L), bool)
        P_ = L[ok]; top = set(P_[:K * N]); cel = [t for t in w if t in top]; cel += [t for t in L[ok & f] if t not in set(cel)][:N - len(cel)]; e = 1.
        if 'vt' in o and cel: e = min(1., o['vt'] / max(np.mean([RW[i - 6:i, t] for t in cel], 0).std() * 12 ** .5, .01))
        c = {t: e / N for t in cel}; k = .001 * sum(abs(c.get(t, 0) - w.get(t, 0)) for t in set(c) | set(w)); xr = RW[i]; g = sum(a * xr[t] for t, a in c.items()); r[n] = g - k
        for t, a in c.items(): wk[t] = wk.get(t, 0) + a * xr[t]
        w = {t: a * (1 + xr[t]) / (1 + g) for t, a in c.items()}
    return r, sorted(wk, key=wk.get)[-3:]
def s9(d): global D9; D9 = d
if __name__ == '__main__':
    with mp.Pool() as p: dm = dict(p.map(miary, pd.period_range('2008-01', '2026-10', freq='M'), 4))
    V = {'nic': {}, 'beta < 2': dict(b2=1)}
    for x in (.1, .15, .2, .3): V[f'ost. mies. ≤ {x:.0%}'] = dict(mc=x); V[f'ost. mies. ≤ {x:.0%}, tylko zakup'] = dict(mc=x, kup=1)
    for x in (1., 1.1, 1.2): V[f'obrót ≥ {x}'] = dict(ob=x); V[f'obrót ≥ {x}, tylko zakup'] = dict(ob=x, kup=1)
    V |= {'≤ 15 % + beta < 2': dict(mc=.15, b2=1), '≤ 15 % + obrót ≥ 1,1': dict(mc=.15, ob=1.1), '≤ 15 % + obrót ≥ 1,1 + beta < 2': dict(mc=.15, ob=1.1, b2=1), 'cel zmienności 20 %': dict(vt=.2), 'cel zmienności 25 %': dict(vt=.25), 'cel zmienności 30 %': dict(vt=.3), '≤ 15 % + cel zm. 25 %': dict(mc=.15, vt=.25), 'beta < 2 + cel zm. 25 %': dict(b2=1, vt=.25)}
    T1, T8 = ('2012-02', '2026-11'), ('2008-02', '2012-01'); A = [(*T, N, K, o, ()) for T in (T1, T8) for o in V.values() for N, K in US6]
    with mp.Pool(initializer=s9, initargs=(dm,)) as p: R = p.map(bs, A, 4); B_ = p.map(bs, [(*a[:5], tuple(R[j][1])) for j, a in enumerate(A[:len(V) * 6])], 4)
    s = SR.loc['2012-02':'2026-11'].values; H = 89; md = lambda f, X: float(np.median([f(x) for x in X])); sh = lambda x: x.mean() / x.std() * 12 ** .5; X0 = [r[0] for r in R[:6]]; T = []; KR = {}
    for j, n in enumerate(V):
        X = [r[0] for r in R[j * 6:j * 6 + 6]]; X8 = [r[0] for r in R[(len(V) + j) * 6:(len(V) + j) * 6 + 6]]; KR[n] = X; T.append(dict(co=n, CAGR=md(cagr, X), DD=md(dd, X), Sh=md(sh, X), plytszy=sum(dd(a) > dd(b) for a, b in zip(X, X0)), lepszy_Sh=sum(sh(a) > sh(b) for a, b in zip(X, X0)), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), DD1=md(lambda x: dd(x[:H]), X), DD2=md(lambda x: dd(x[H:]), X), do2023=md(lambda x: cagr(x[:143]), X), r2026=md(lambda x: 100 * (np.prod(1 + x[-11:]) - 1), X), t=md(lambda x: nw(x - s), X), bez3=md(cagr, [b[0] for b in B_[j * 6:j * 6 + 6]]), N10K3=cagr(X[3]), N10K3dd=dd(X[3]), c08=md(cagr, X8), dd08=md(dd, X8)))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r248_skok.csv', index=False); m = pd.Period('2026-10', 'M')
    x = pd.PeriodIndex([pd.Period('2012-01', 'M'), *pd.period_range(*T1, freq='M')]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in [('S&P 500', s, 'gray')] + [(l, np.mean(KR[n], 0), c) for l, n, c in (('Bez filtra', 'nic', 'tab:cyan'), ('Beta < 2 (obecnie)', 'beta < 2', 'tab:blue'), ('Bez spółek po skoku > 15 % w ostatnim miesiącu', 'ost. mies. ≤ 15%', 'tab:green'), ('Rosnący obrót (≥ 1,1)', 'obrót ≥ 1.1', 'tab:orange'))]: v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + ': ' + f'{cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.2)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Co zamiast bety? Najmocniejsze z 6 mies., ≥ 10 mld USD (średnia z 6 ustawień), II 2012 – XI 2026'); ax[1].set_title('Spadek od szczytu, %'); [z.grid(alpha=.3) for z in ax]; plt.tight_layout(); plt.savefig('../wyniki/r248_zamiast_bety.png', dpi=130)
