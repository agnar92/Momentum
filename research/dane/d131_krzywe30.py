"""Etap 179, dodatek po protokole: krzywe S1 / S8 / S13 (trzymanie 2 mies., połowa wymieniana co miesiąc) i co dalej po +30 % w 2 miesiące."""
import multiprocessing as mp, numpy as np, pandas as pd
from d130_ruch30 import *   # noqa: F403
MS = pd.period_range('2012-01', '2026-10', freq='M')
def f(m):
    x, S = przekroj(m); r2 = (G.loc[m, x.index] / G.loc[m - 2, x.index] - 1); d = {n: list(s.index[s]) for n, s in S.items() if n[:3] in ('S1_', 'S8_', 'S13')}; d['po30'] = list(r2.index[r2 >= .3]); d['po30_przych'] = [t for t in d['po30'] if x.yy[t] >= .2 and x.yy[t] > x.yp[t]]; d['po30_bez'] = [t for t in d['po30'] if t not in d['po30_przych']]
    out = {}
    if m <= pd.Period('2026-09', 'M'):
        for k in ('po30', 'po30_przych', 'po30_bez'):
            z = x.f2.reindex(d[k]).dropna()
            if len(z): out[k] = (len(z), (z >= .3).sum(), (z <= -.2).sum(), z.mean() - x.f2.mean())
    return m, d, out
if __name__ == '__main__':
    with mp.Pool() as p: W = p.map(f, list(MS), 4)
    sk = {m: d for m, d, _ in W}
    for k in ('po30', 'po30_przych', 'po30_bez'):
        l = np.array([o[k] for *_, o in W if k in o]); sr, t, _ = t_nw(l[:, 3], 2); h = len(l) // 2; print(k, f'przypadków {l[:, 0].sum():.0f}; kolejne +30 % {100 * l[:, 1].sum() / l[:, 0].sum():.1f} %, −20 % {100 * l[:, 2].sum() / l[:, 0].sum():.1f} %; ponad rynek {100 * l[:, 3].mean():+.2f} pp (t {t:.1f}); połowy {100 * l[:h, 3].mean():+.2f} / {100 * l[h:, 3].mean():+.2f}')
    M2 = pd.period_range('2012-03', '2026-11', freq='M'); spy = SPY.pct_change().reindex(M2).values; kr = {}
    def cg(r): return (np.prod(1 + r) ** (12 / len(r)) - 1) * 100
    def bieg(k):
        r = np.zeros(len(M2)); pop = pd.Series(dtype=float); ob = []
        for i, m in enumerate(M2):
            w = pd.Series(dtype=float)
            for d in (m - 1, m - 2):
                l = sk[d][k]
                if l: w = w.add(pd.Series(.5 / len(l), index=l), fill_value=0)   # pusty miesiąc = gotówka
            o = w.sub(pop, fill_value=0).abs().sum(); ob.append(o); q = R.loc[m].reindex(w.index).fillna(0); r[i] = (w * q).sum() - .001 * o; pop = w * (1 + q)
        return r, np.mean(ob) * 6
    for n, k in (('Momentum jak CEM5 (R6 > 30 %)', 'S1_momentum'), ('Momentum + przyspieszające przychody', 'S8_momentum_i_przych'), ('Dobra reakcja na wyniki + przychody', 'S13_reakcja_i_przych')): kr[n] = bieg(k)
    kr['S&P 500 (SPY)'] = (spy, 0); H = M2 <= pd.Period('2019-06', 'M'); wy = []
    for n, (r, o) in kr.items():
        e = np.cumprod(1 + r); wy.append(dict(portfel=n, CAGR=cg(r), h1=cg(r[H]), h2=cg(r[~H]), DD=(e / np.maximum(np.maximum.accumulate(e), 1) - 1).min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5, obrót_rok=o))
    T = pd.DataFrame(wy).round(2); print(T.to_string(index=False)); T.to_csv('../wyniki/r229_portfele.csv', index=False); print('puste miesiące', {k: sum(not sk[m][k] for m in MS) for k in ('S1_momentum', 'S8_momentum_i_przych', 'S13_reakcja_i_przych')}); print('S8 na X 2026:', sk[MS[-1]]['S8_momentum_i_przych']); print('S13:', sk[MS[-1]]['S13_reakcja_i_przych'])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
    fg, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); xx = pd.PeriodIndex([M2[0] - 1, *M2]).to_timestamp(how='end')
    for (n, (r, _)), kw in zip(kr.items(), (dict(color='tab:orange', lw=1.4), dict(color='tab:blue', lw=2.1), dict(color='tab:green', lw=1.5), dict(color='gray', lw=2.6))):
        v = np.r_[1, np.cumprod(1 + r)]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(xx, v, label=f'{n}: {cg(r):.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(xx, h, **kw)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 30])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Wszystkie spółki z sygnałem po równo, trzymane 2 miesiące, koszt 0,1 % (III 2012 – XI 2026)'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r229_krzywe.png', dpi=130)
