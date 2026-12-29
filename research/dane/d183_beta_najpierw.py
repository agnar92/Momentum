"""Etap 195: najpierw beta >= próg, potem sortowanie po 6 miesiącach; wolne miejsca w SPY."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
def dane3(m): c = cechy(m); L = c['L']; o = np.argsort(-c['r6'], kind='stable'); L, k, r = L[o], c['kap'][o], c['r6'][o]; return m, (L, k, r, beta(IDX.get_loc(m), L, 60))
def wyb(m, pr, war, kap): L, k, r, b = D3[m]; return L[(k if kap else True) & (b >= pr) & (r > war)]
def pf(M, pr, N, war=-9, kap=True, fr=1, st=0, bez_=(), sort=True):
    w = {}; sp = 1.; r = np.empty(len(M)); n = []; wk = {}
    for q, m in enumerate(M):
        i = IDX.get_loc(m); k = 0
        if q == 0 or (q - st) % fr == 0:
            L = wyb(m - 1, pr, war, kap); L = L[:N] if sort else L; mian = N if sort else max(len(L), 1); v = {t: 1 / mian for t in L if t not in bez_}; k = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); w = v; sp = 1 - sum(v.values()); n.append(len(L))
        x = RW[i]; g = sum(a * x[t] for t, a in w.items()) + sp * sr_[i]
        for t, a in w.items(): wk[t] = wk.get(t, 0) + a * (x[t] - sr_[i])
        r[q] = g - k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in w.items()}; sp *= (1 + sr_[i]) / (1 + g)
    return r, np.mean(n), wk
if __name__ == '__main__':
    with mp.Pool() as p: D3 = dict(p.map(dane3, pd.period_range('2008-01', '2026-10', freq='M'), 4))
    M = pd.period_range('2012-02', '2026-11', freq='M'); M8 = pd.period_range('2008-02', '2012-01', freq='M'); s = SR.loc['2012-02':'2026-11'].values; H = 89; e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); qq = e.QQQ.pct_change(fill_method=None).loc[M].values; T = []
    print('pula beta ≥ 3, ≥ 10 mld, styczeń:', {y: len(wyb(pd.Period(f'{y}-01', 'M'), 3, -9, True)) for y in range(2012, 2027)}); print('lista 1000:', {y: len(wyb(pd.Period(f'{y}-01', 'M'), 3, -9, False)) for y in range(2012, 2027)})
    def w(n, r, il=0, **k): return dict(co=n, w_puli=il, CAGR=cagr(r), DD=dd(r), Sh=r.mean() / r.std() * 12 ** .5, t=nw(r - s) if n != 'SPY' else 0, I=cagr(r[:H]), II=cagr(r[H:]), do2023=cagr(r[:143]), r2026=100 * (np.prod(1 + r[-11:]) - 1), **k)
    T += [w('SPY', s), w('QQQ', qq)]; KR = {}
    for kap, kn in ((True, '≥ 10 mld'), (False, 'lista 1000')):
        for pr in (1.5, 2, 2.5, 3, 3.5):
            for N in (3, 5, 10):
                for war, wn in ((-9, ''), (0, ', 6 m > 0'), (.2, ', 6 m > 20 %')):
                    if (pr != 3 or not kap) and (war == .2 or N == 3): continue
                    r, il, wk = pf(M, pr, N, war, kap); top = sorted(wk, key=wk.get)[-3:]; rk = [pf(M, pr, N, war, kap, 3, z)[0] for z in range(3)]; n = f'{kn}, beta ≥ {pr:g}, {N}{wn}'; KR[n] = r; T.append(w(n, r, il, kwart=np.median([cagr(x) for x in rk]), kwartDD=np.median([dd(x) for x in rk]), bez3sp=cagr(pf(M, pr, N, war, kap, bez_=top)[0]), top=' '.join(TK[t] for t in top[::-1]), c08=cagr(pf(M8, pr, N, war, kap)[0]), dd08=dd(pf(M8, pr, N, war, kap)[0])))
        r, il, _ = pf(M, 3, 0, -9, kap, sort=False); T.append(w(f'{kn}, beta ≥ 3, wszystkie po równo', r, il)); KR[f'wsz{kap}'] = r
    T = pd.DataFrame(T); print('SPY 2008–11', round(cagr(SR.loc[M8].values), 1), round(dd(SR.loc[M8].values))); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r245_beta_najpierw.csv', index=False)
    a = KR['≥ 10 mld, beta ≥ 3, 5']; y = np.array([m.year for m in M]); print('rok po roku', {int(z): (round(100 * (np.prod(1 + a[y == z]) - 1)), round(100 * (np.prod(1 + s[y == z]) - 1))) for z in np.unique(y)}); m = pd.Period('2026-10', 'M'); print('koniec X 2026:', [TK[t] for t in wyb(m, 3, -9, True)[:10]])
    x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); st = pd.read_csv('../wyniki/r244_miesiace.csv').wynik.values / 100
    for n, r, c in (('S&P 500', s, 'gray'), ('Najpierw pierwsza 20, potem beta ≥ 3 (poprzednia)', st, 'tab:orange'), ('Najpierw beta ≥ 3, potem 5 najmocniejszych', a, 'tab:red'), ('Jak wyżej, tylko gdy 6 mies. > 0', KR['≥ 10 mld, beta ≥ 3, 5, 6 m > 0'], 'tab:purple'), ('Wszystkie z betą ≥ 3 po równo, bez sortowania', KR['wszTrue'], 'tab:cyan')):
        v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.5, 1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); ax[0].legend(fontsize=9); ax[0].set_title('Spółki ≥ 10 mld USD z betą ≥ 3, wymiana co miesiąc, wolne miejsca w S&P 500'); ax[1].set_title('Spadek od szczytu, %'); [z.grid(alpha=.3) for z in ax]; plt.tight_layout(); plt.savefig('../wyniki/r245_beta_najpierw.png', dpi=130)
