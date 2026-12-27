"""Etap 194, dopisek: pełny dziennik portfela „do 5 spółek z betą > 3 z pierwszej 20, reszta w SPY” (te same reguły co d181)."""
from d181_beta3 import *   # noqa: F403
NZ = lambda t: 'XYZ' if t == 'SQ' else t   # Block zmienił symbol SQ -> XYZ
if __name__ == '__main__':
    P = tabela(MM, True); X = {m: g.set_index('t') for m, g in P.groupby('m')}; s = SR.loc['2012-02':'2026-11']; V = 100000.; w = {}; otw = {}; TR = []; MS_ = []; ob = 0
    for m in MR_:
        d = m - 1; g = X[d]; c = g[(g.poz < 20) & (g.b >= 3)].head(5); cel = {t: int(r.L) for t, r in c.iterrows()}; i = IDX.get_loc(m); zn = {NZ(t) for t in cel}
        for t in [t for t in otw if t not in zn]:
            o = otw.pop(t); h = o['sym']; pw = 'nie ma jej w pierwszej 100 lub < 10 mld' if h not in g.index else f'miejsce {int(g.poz[h]) + 1}' if g.poz[h] >= 20 else f'beta {g.b[h]:.1f}'.replace('.', ','); TR.append(dict(o, sprzedaz=str(d), powod=pw))
        for t in cel:
            if NZ(t) not in otw: r = g.loc[t]; otw[NZ(t)] = dict(spolka=NZ(t), kupno=str(d), miejsce=int(r.poz) + 1, beta=r.b, mies=0, zysk=1., spy=1., wklad=0., sym=t)
            otw[NZ(t)]['sym'] = t
        nw_ = {NZ(t): .2 for t in cel}; k = .001 * sum(abs(nw_.get(t, 0) - w.get(t, 0)) for t in set(nw_) | set(w)); x = {NZ(t): RW[i, L] for t, L in cel.items()}; ws = 1 - .2 * len(x); r = sum(.2 * a for a in x.values()) + ws * s[m]; V0 = V; V *= 1 + r - k; w = {t: .2 * (1 + a) / (1 + r) for t, a in x.items()}
        for t, a in x.items(): o = otw[t]; o['mies'] += 1; o['zysk'] *= 1 + a; o['spy'] *= 1 + s[m]; o['wklad'] += V0 * .2 * (a - s[m])
        MS_.append(dict(miesiac=str(m), spolki=' '.join(x) or '–', w_SPY=100 * ws, wynik=100 * (r - k), SPY=100 * s[m], wartosc=V))
    for o in otw.values(): TR.append(dict(o, sprzedaz='nadal', powod=''))
    T = pd.DataFrame(TR).drop(columns='sym'); T['zysk'] = 100 * (T.zysk - 1); T['spy'] = 100 * (T.spy - 1); M = pd.DataFrame(MS_); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r244_transakcje.csv', index=False); M.round(2).to_csv('../wyniki/r244_miesiace.csv', index=False)
    n = M.spolki.map(lambda z: 0 if z == '–' else len(z.split())); print('liczba spółek naraz: miesięcy', n.value_counts().sort_index().to_dict(), 'ostatnie 8:'); print(M.tail(8).round(1).to_string(index=False)); y = M.assign(r=M.miesiac.str[:4]).groupby('r'); print(pd.DataFrame(dict(portfel=y.wynik.apply(lambda z: (np.prod(1 + z / 100) - 1) * 100), SPY=y.SPY.apply(lambda z: (np.prod(1 + z / 100) - 1) * 100), mies_ze_spolka=y.spolki.apply(lambda z: (z != '–').sum()))).round(1).to_string())
    print('końcowa', round(V), 'SPY', round(1e5 * np.prod(1 + s.values)), 'CAGR', cagr(M.wynik.values / 100), 'suma wkładu', T.wklad.sum(), 'na plusie', (T.zysk > 0).sum(), len(T), 'lepsze od SPY', (T.zysk > T.spy).sum(), 'mediana', T.zysk.median(), 'śr. mies.', T.mies.mean()); q = T.groupby('spolka').wklad.sum().sort_values(); print(q.tail(6).round().to_dict(), q.head(5).round().to_dict())
    for bz in (('BE',), ('BE', 'CVNA'), ('BE', 'CVNA', 'MSTR'), ('BE', 'CVNA', 'MSTR', 'W', 'OVV')):   # ich 20 % zostaje w SPY
        r = []
        for m in MR_: g = X[m - 1]; c = g[(g.poz < 20) & (g.b >= 3)].head(5); x = [RW[IDX.get_loc(m), L] for t, L in c.L.items() if NZ(t) not in bz]; r.append(.2 * sum(x) + (1 - .2 * len(x)) * s[m])
        print('bez', bz, round(cagr(np.array(r)), 1), round(dd(np.array(r))))
    f, ax = plt.subplots(2, 1, figsize=(12, 11), sharex=True, height_ratios=[2, 3]); xx = pd.PeriodIndex([MR_[0] - 1, *MR_]).to_timestamp(how='end'); ax[0].plot(xx, np.r_[1e5, M.wartosc] / 1e3, color='tab:orange', lw=2.2, label=f'Strategia: {V / 1e3:.0f} tys. USD'); ve = 1e2 * np.r_[1, np.cumprod(1 + s.values)]; ax[0].plot(xx, ve, color='gray', lw=2.2, label=f'S&P 500: {ve[-1]:.0f} tys. USD'); ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([100, 200, 400, 800, 1600])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}')); ax[0].legend(); ax[0].grid(alpha=.3); ax[0].set_title('100 tys. USD na start (II 2012), tys. USD')
    k = list(dict.fromkeys(T.sort_values('kupno').spolka)); te = lambda z: pd.Period('2026-11' if z == 'nadal' else z, 'M').to_timestamp(how='end')
    for r in T.itertuples(): a, b, j = te(r.kupno), te(r.sprzedaz), k.index(r.spolka); ax[1].barh(j, (b - a).days, left=a, height=.7, color='tab:green' if r.zysk > 0 else 'tab:red')
    for n_, g in T.groupby('spolka'): ax[1].text(te(g.sprzedaz.max()) + pd.Timedelta(days=25), k.index(n_), ', '.join(f'{z:+.0f} %' for z in g.sort_values('kupno').zysk), va='center', fontsize=8)
    ax[1].set_yticks(range(len(k)), k, fontsize=9); ax[1].invert_yaxis(); ax[1].grid(alpha=.3); ax[1].set_title('Kiedy była w portfelu i z jakim wynikiem (reszta pieniędzy w S&P 500)'); ax[1].set_xlim(xx[0], xx[-1] + pd.Timedelta(days=260)); plt.tight_layout(); plt.savefig('../wyniki/r244_dziennik.png', dpi=130)
