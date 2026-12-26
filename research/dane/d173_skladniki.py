"""Etap 188, dopisek: który składnik jakości działa w momentum; wykres."""
from d172_jakosc_momentum import *   # noqa: F403
def skl(D):
    X = G_(D); d, b, q = J[D].reindex(X.t), DB[D].reindex(X.t), DQ[D].reindex(X.t); akt = q.akt.values.astype(float); acc = (b.ni0.values.astype(float) - d.ocf.values.astype(float)) / akt
    return pd.DataFrame({'L': X.L.values, 'ROE': pd.Series(z5(X.roe.values)).rank(pct=True), 'mały dług': pd.Series(z5(X.lev.values)).rank(pct=True), 'gotówka > zysk': pd.Series(z5(-acc)).rank(pct=True), 'zysk dodatni': pd.Series(np.where(b.ni0.values > 0, 1., .1))})
if __name__ == '__main__':
    mo = pd.read_pickle(f'{E}/wm187.pkl')[1]; R, _ = pd.read_pickle(f'{E}/wyn188.pkl'); Y = {D: skl(D) for D in DD_}; T = []; bz = [cagr(R['samo momentum (500)', *u]) for u in UST]
    for k in ('ROE', 'mały dług', 'gotówka > zysk', 'zysk dodatni'):
        for n, f in (('bez najgorszej 1/3', lambda y, k=k: y.L[y[k] > 1 / 3].values), ('sama najgorsza 1/3', lambda y, k=k: y.L[y[k] <= 1 / 3].values), ('sama najlepsza 1/3', lambda y, k=k: y.L[y[k] > 2 / 3].values)):
            r = [przebieg(lambda m: top_mom(f(Y[dzien(m)]), mo[m][u[0]]), u[1])[0] for u in UST]; T.append(dict(skladnik=k, pula=n, CAGR=np.median([cagr(x) for x in r]), DD=np.median([dd(x) for x in r]), lepsze=sum(cagr(x) > b for x, b in zip(r, bz)), t=nw(np.mean(r, 0) - np.mean([R['samo momentum (500)', *u] for u in UST], 0))))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r238_skladniki.csv', index=False)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
    sr = lambda n: np.mean([R[n, *u] for u in UST], axis=0); x = pd.PeriodIndex([MR[0] - 1, *MR]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); W = [('Samo momentum', sr('samo momentum (500)'), 'tab:blue', 2), ('Momentum bez najgorszej 1/3 jakości', sr('bez najgorszej 1/3 jakości'), 'tab:green', 2.4), ('Momentum tylko z najlepszej 1/3 jakości', sr('jakość S&P, górna 1/3'), 'tab:orange', 1.8), ('S&P 500', s.values, 'gray', 2.6), ('Momentum w „Jakościowych” z aplikacji', sr('aplikacja „Jakościowa”'), 'tab:purple', 1.6), ('Momentum w najgorszej 1/3 jakości', sr('najgorsza 1/3 jakości'), 'tab:red', 1.8)]
    for n, r, c, lw in sorted(W, key=lambda w: -cagr(w[1])):
        v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=lw, label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); print(n, round(cagr(r), 1), round(dd(r)), round(sh(r), 2) if 'sh' in globals() else '')
        if n in ('Samo momentum', 'S&P 500', 'Momentum tylko z najlepszej 1/3 jakości'): ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.6)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Momentum i jakość: 20 spółek z największych w USA, II 2012 – XI 2026 (średnia z 9 ustawień)'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r238_jakosc.png', dpi=130)
