"""Etap 204: spółki ≥ 10 mld USD wg kąta linii regresji z różnych okresów."""
import multiprocessing as mp
import d194_ranking_kata as Z
from d194_ranking_kata import *   # noqa: F403
UL = ((6, 6), (9, 6), (12, 6), (24, 12), (36, 12), (48, 12), (60, 12))
if __name__ == '__main__':
    MM = [m - 1 for m in M]; Z.Q = {}
    with mp.Pool() as p: LN = dict(p.map(lin, [(m, *u) for m in MM for u in UL], 16)); BT = dict(zip(MM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in MM])))
    R6_ = {}
    for m in MM: i = IDX.get_loc(m); R6_[m, 0, 0] = (np.nan_to_num(zwrot(i, np.arange(len(TK)), 6), nan=np.nan), np.zeros(len(TK)), None)
    LN |= R6_; PU = {('10mld', m): pula('10mld', m) for m in MM}; PU |= {('b2', m): PU['10mld', m][np.nan_to_num(BT[m][PU['10mld', m]], nan=9) < 2] for m in MM}; s = SR.loc['2012-02':'2026-11'].values; KL = [(p, *u, 'bez warunku', N, tr) for p in ('10mld', 'b2') for u in ((0, 0), *UL) for N in (10, 20) for tr in (0, 1)]
    with mp.Pool(initializer=st5, initargs=(LN, PU, {})) as p: R = p.map(bk5, [(*a, (), None) for a in KL], 2); B_ = p.map(bk5, [(*a, tuple(r[2]), None) for a, r in zip(KL, R)], 2)
    T = pd.DataFrame([dict(pula='≥ 10 mld' if a[0] == '10mld' else '≥ 10 mld, beta < 2', ranking=f'kąt {a[1]} mies.' if a[1] else 'wzrost 6 mies.', N=a[4], trzymaj='3N' if a[5] else 'co mies.', CAGR=cagr(r[0]), DD=dd(r[0]), Sharpe=r[0].mean() / r[0].std() * 12 ** .5, I=cagr(r[0][:89]), II=cagr(r[0][89:]), t_SPY=nw(r[0] - s), bez3=cagr(b[0]), top=' '.join(TK[t] for t in r[2][::-1])) for a, r, b in zip(KL, R, B_)]); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r254_kat_10mld.csv', index=False); print(T.groupby(['pula', 'ranking'], sort=False)[['CAGR', 'DD', 'Sharpe', 'I', 'II', 'bez3']].median().round(2).to_string())
    KR = {a: r[0] for a, r in zip(KL, R)}; x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); g = lambda W, mn: np.mean([KR['10mld', W, mn, 'bez warunku', N, t] for N in (10, 20) for t in (0, 1)], 0)
    for l, r, c in (('S&P 500', s, 'gray'), ('Zwykły wzrost z 6 miesięcy', g(0, 0), 'tab:blue'), ('Kąt linii z 6 miesięcy', g(6, 6), 'tab:green'), ('Kąt linii z 12 miesięcy', g(12, 6), 'tab:orange'), ('Kąt linii z 3 lat', g(36, 12), 'tab:pink'), ('Kąt linii z 5 lat', g(60, 12), 'tab:red')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.2)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.5, 1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); ax[0].legend(fontsize=9); ax[0].set_title('Spółki ≥ 10 mld USD z największym kątem linii regresji (średnia z 4 ustawień: 10 i 20 spółek)'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r254_kat_10mld.png', dpi=130)
