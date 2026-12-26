"""Etap 189: skan Finviz użytkownika (cap >= 10 mld, 1M > 0, 3M > 0, kurs > SMA200, beta < 2, sort 6M) wstecz."""
from d150_od_zera import *   # noqa: F403
from d161_etf_style import nw, cagr, dd, bez, okna
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
pd.set_option('display.width', 230); pd.set_option('display.max_columns', 40); RW = np.nan_to_num(Rx); sr_ = SR.values; SM = SMA.values; ALL = ('kap', 'm1', 'm3', 'sma', 'beta'); CE_ = {}
def cechy(m):
    if m in CE_: return CE_[m]
    i = IDX.get_loc(m); L = MAJ[m.year]; L = L[np.isfinite(Gx[i, L])]; a = max(0, i - 59); X, y = Rx[a:i + 1, L], sr_[a:i + 1][:, None]; ok = np.isfinite(X) & np.isfinite(y); n = ok.sum(0); Y = np.where(ok, y, 0); Z = np.where(ok, X, 0); my, mx = Y.sum(0) / np.maximum(n, 1), Z.sum(0) / np.maximum(n, 1); b = np.where(n >= 24, (np.where(ok, (X - mx) * (y - my), 0)).sum(0) / np.maximum(np.where(ok, (y - my) ** 2, 0).sum(0), 1e-9), 1.)
    if m.year >= 2012: j = IDX.get_loc(pd.Period(f'{m.year}-01', 'M')); k = np.array([KAP.get((m.year, TK[t]), 0) for t in L]) * np.exp(CUM[i, L] - CUM[j, L]) >= 1e10
    else: k = np.arange(len(L)) < 500
    CE_[m] = dict(b=np.where(n >= 24, b, np.nan), L=L, r6=np.nan_to_num(zwrot(i, L, 6), nan=-9), kap=k, m1=zwrot(i, L, 1) > 0, m3=zwrot(i, L, 3) > 0, sma=Gx[i, L] > SM[i, L], beta=b < 2); return CE_[m]
def lista(m, filtry): c = cechy(m); u = np.all([c[f] for f in filtry], axis=0) & (c['r6'] > -9); L, z = c['L'][u], c['r6'][u]; return L[np.argsort(-z, kind='stable')]
def bieg(filtry=ALL, N=20, fr=1, trzymaj=False, los=None, od='2012-02', do='2026-11', koszt=.001):
    M = pd.period_range(od, do, freq='M'); w = np.zeros(len(TK)); r = []; ob = 0; ile = []
    for q, m in enumerate(M):
        k = 0
        if q % fr == 0:
            L = lista(m - 1, filtry); ile.append(len(L)); L = los.permutation(L) if los is not None else L
            if trzymaj: z = [t for t in np.nonzero(w)[0] if t in set(L)]; wyb = z + [t for t in L if t not in set(z)][:N - len(z)]
            else: wyb = L[:N]
            v = np.zeros(len(TK)); v[np.array(wyb, int)] = 1 / N; o = np.abs(v - w).sum(); ob += o; k = koszt * o; w = v
        x = RW[IDX.get_loc(m)]; p = w @ x; r.append(p - k); w = w * (1 + x) / (1 + p)
    return pd.Series(r, M), ob / len(M) * 6, np.mean(ile)
if __name__ == '__main__':
    s = SR.loc['2012-02':'2026-11']; e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); qq = e.QQQ.pct_change(fill_method=None).loc[s.index]; O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11'))
    def w(n, r, ob=0, ile=0): return dict(co=n, CAGR=cagr(r), DD=dd(r), Sh=r.mean() / r.std() * 12 ** .5, t=nw((r - s).values) if n != 'SPY' else 0, bez3=bez(r, s), okna36=okna(r, s, 36), **{a: cagr(r.loc[b:c]) - cagr(s.loc[b:c]) for a, b, c in O}, obrot=ob, przechodzi=ile, dzis=100 * (np.prod(1 + r) / np.maximum.accumulate(np.cumprod(1 + r)).iloc[-1] - 1))
    T = [w('SPY', s), w('QQQ', qq)]; RS = {}
    for N in (5, 10, 20):
        for n, a in (('co miesiąc', {}), ('co kwartał', dict(fr=3)), ('trzymaj dopóki przechodzi', dict(trzymaj=True))):
            for f, o in ((ALL, 'SKAN'), (('kap',), 'bez filtrów')):
                if f != ALL and a.get('trzymaj'): continue
                r, ob, c = bieg(f, N, **a); RS[o, N, n] = r; T.append(w(f'{o} {N}, {n}', r, ob, c))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r239_finviz.csv', index=False)
    F = []; NZ = dict(kap='≥ 10 mld', m1='1 mies. > 0', m3='3 mies. > 0', sma='> SMA200', beta='beta < 2')
    for n, f in [('wszystkie', ALL), *[(f'bez: {NZ[k]}', tuple(x for x in ALL if x != k)) for k in ALL], *[(f'tylko ≥ 10 mld i {NZ[k]}', ('kap', k)) for k in ALL[1:]], ('tylko ≥ 10 mld', ('kap',))]:
        rr = [bieg(f, N, fr)[0] for N in (5, 10, 20) for fr in (1, 3)]; F.append(dict(filtry=n, **{f'{N}/{fr}': cagr(x) for (N, fr), x in zip([(N, fr) for N in (5, 10, 20) for fr in (1, 3)], rr)}, mediana=np.median([cagr(x) for x in rr]), DD=np.median([dd(x) for x in rr]), Sh=np.median([x.mean() / x.std() * 12 ** .5 for x in rr])))
    F = pd.DataFrame(F); print(F.round(2).to_string(index=False)); F.round(3).to_csv('../wyniki/r239_filtry.csv', index=False)
    for N in (10, 20): v = [cagr(bieg(N=N, los=np.random.default_rng([N, z]))[0]) for z in range(150)]; print('losowe', N, 'z przechodzących: 10/50/90', np.quantile(v, [.1, .5, .9]).round(1), 'skan centyl', round(100 * np.mean(np.array(v) < cagr(RS['SKAN', N, 'co miesiąc']))))
    s8 = SR.loc['2008-02':'2012-01']; print('2008-11: SPY', round(cagr(s8), 1), round(dd(s8)), {f'{o} {N}': (round(cagr(x), 1), round(dd(x))) for o, f in (('skan', ALL), ('bez filtrów', ('kap',))) for N in (5, 10, 20) for x in [bieg(f, N, od='2008-02', do='2012-01')[0]]})
    y = [m.year for m in s.index]; print(pd.DataFrame({str(k): ((1 + v).groupby(y).prod() - 1) * 100 for k, v in (('SPY', s), ('QQQ', qq), *[(f'skan {N}', RS['SKAN', N, 'co miesiąc']) for N in (5, 10, 20)])}).round(1).T.to_string())
    x = pd.PeriodIndex([s.index[0] - 1, *s.index]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for n, r, c, lw in sorted([('Skan, 5 pierwszych', RS['SKAN', 5, 'co miesiąc'], 'tab:red', 1.4), ('Skan, 10 pierwszych', RS['SKAN', 10, 'co miesiąc'], 'tab:orange', 1.8), ('Skan, 20 pierwszych', RS['SKAN', 20, 'co miesiąc'], 'tab:blue', 2.4), ('20 najmocniejszych bez filtrów', RS['bez filtrów', 20, 'co miesiąc'], 'tab:cyan', 1.4), ('QQQ', qq, 'tab:purple', 1.4), ('S&P 500', s, 'gray', 2.6)], key=lambda q: -cagr(q[1])):
        v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=lw, label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ','))
        if n in ('Skan, 20 pierwszych', 'S&P 500', 'Skan, 5 pierwszych'): ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.6)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 30, 50])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Twój skan z Finviz wstecz, wymiana co miesiąc, II 2012 – XI 2026'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r239_finviz.png', dpi=130)
