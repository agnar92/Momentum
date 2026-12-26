"""Etap 182 E: jak długo trzymać (bufor rankingu) - mediana z siatki okien; krzywe; bieżący ranking."""
from d153_kiedy_budowa import *   # noqa: F403
import multiprocessing as mp
RK = {}
def rk(m, J):
    if (m, J) not in RK:
        i = IDX.get_loc(m); L = PI[m].t.values if m in PI else MAJ[m.year]; z = pd.DataFrame({j: zwrot(i, L, j) for j in ((3, 6, 9, 12) if J == 'śr' else (J,))}).rank(pct=True).mean(axis=1).fillna(0).values; o = np.argsort(-z, kind='stable'); RK[m, J] = L[o]
    return RK[m, J]
def bufor(J, N, K, koszt=.001):
    """N miejsc; sprzedaż dopiero, gdy spółka wypadnie z K×N pierwszych (lub zniknie); nowa pozycja = średnia wartość miejsca, bez wyrównywania pozostałych."""
    v = {}; got = 1.; r = []; ob = 0; cz = []
    for m in MR:
        i = IDX.get_loc(m); R_ = rk(m - 1, J); zost = set(R_[:K * N]); W0 = got + sum(v.values())
        for t in [t for t in v if t not in zost]: x = v.pop(t); got += x * (1 - koszt); ob += x / W0; cz.append(1)
        for t in R_:
            if len(v) >= N: break
            if t not in v: q = got / (N - len(v)); got -= q; v[t] = q * (1 - koszt); ob += q / W0
        for t in v: v[t] *= 1 + RZ[i, t]
        r.append((got + sum(v.values())) / W0 - 1)
    return np.array(r), ob / len(MR) * 12, len(MR) * N / max(len(cz), 1)
def z_(a): r, o, c = bufor(*a); return dict(J=str(a[0]), N=a[1], K=a[2], trzymanie=c, r=r, **{k: v for k, v in w_('', r, o).items() if k != 'portfel'})
if __name__ == '__main__':
    with mp.Pool() as p: X = pd.DataFrame(p.map(z_, [(J, N, K) for J in (3, 4, 5, 6, 7, 8, 9, 10, 12, 'śr') for N in (10, 20, 30) for K in (1, 2, 5, 10, 20)], 4))
    k = ['trzymanie', 'CAGR', 'DD', 'Sharpe', 'CAGR1', 'Sh1', 'CAGR2', 'DD2', 'Sh2', 'okna12_2', 'okna36_2', 'obrot']; print('MEDIANA z 10 okien; K×N = próg wypadnięcia'); print(X.groupby(['N', 'K'])[k].median().round(2).to_string()); print('po samym K (30 ustawień):'); print(X.groupby('K')[k].median().round(2).to_string()); print('odsetek ustawień lepszych od SPY: ', {K: (round(100 * (g.CAGR1 > st(sr[Z1])[0]).mean()), round(100 * (g.CAGR2 > st(sr[~Z1])[0]).mean())) for K, g in X.groupby('K')}); X.drop(columns='r').round(3).to_csv('../wyniki/r232_kiedy_zsiasc.csv', index=False); print('wg okna J (N=20):'); print(X[(X.N == 20)].pivot(index='J', columns='K', values='CAGR2').round(1).to_string())
    m = pd.Period('2026-10', 'M'); L = rk(m, 'śr'); L6 = rk(m, 6); print('ranking koniec X 2026, 20 najsilniejszych (śr. 3/6/9/12):', [TK[t] for t in L[:20]]); print({t: (int(np.where(L == KO[t])[0][0]) + 1, int(np.where(L6 == KO[t])[0][0]) + 1) for t in ('PANW', 'AVGO', 'MRNA', 'SNDK', 'MU') if KO[t] in L})
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
    f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([MR[0] - 1, *MR]).to_timestamp(how='end'); bz = X[X.K == 5]; E_ = np.cumprod(1 + np.stack(bz.r.values), 1); r = bz[(bz.J == 'śr') & (bz.N == 20)].r.iloc[0]; ax[0].fill_between(x[1:], np.quantile(E_, .1, 0), np.quantile(E_, .9, 0), color='tab:blue', alpha=.14, label='80 % z 30 ustawień (okno 3–12 mies., 10–30 spółek)')
    for n, q, kw in (('20 najsilniejszych, trzymane dopóki w pierwszej setce', r, dict(color='tab:blue', lw=2)), ('S&P 500 (SPY)', sr, dict(color='gray', lw=2.6))): v = np.r_[1, np.cumprod(1 + q)]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, label=f'{n}: {st(q)[0]:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(x, h, **kw)
    ax[0].axvline(pd.Timestamp('2017-01-31'), color='k', lw=.8, ls=':'); ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.5, 1, 2, 3, 5, 8, 12, 20])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Momentum bez założeń, USA, 1000 największych, ze spółkami wycofanymi (II 2008 – XI 2026)'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r232_krzywe.png', dpi=130)
