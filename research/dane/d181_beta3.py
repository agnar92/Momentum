"""Etap 194: beta > 3 z bliska - kto, kiedy, bez największych zwycięzców, szersza próba, portfel."""
from d179_beta_wyjscie import *   # noqa: F403
pd.set_option('display.max_rows', 200)
def tabela(M, kap):   # wszystkie spółki z betą > 2 i dodatnim 6 mies. wśród 100 najmocniejszych
    o = []
    for m in M:
        c = cechy(m); u = (c['kap'] if kap else True) & (c['r6'] > -9); L = c['L'][u]; L = L[np.argsort(-c['r6'][u], kind='stable')][:100]; i = IDX.get_loc(m); b = beta(i, L, 60); d = pd.DataFrame(dict(m=m, t=[TK[x] for x in L], L=L, poz=np.arange(len(L)), b=b))
        for h in (6, 12): d[f'f{h}'] = zysk(m, L, h); d[f's{h}'] = np.prod(1 + sr_[i + 1:i + h + 1]) - 1 if i + h < len(IDX) else np.nan
        k = min(i + 12, len(IDX) - 1); v = np.exp(CUM[i:k + 1, L] - CUM[i, L]); d['dd12'] = (v / np.maximum.accumulate(v, 0) - 1).min(0); d['dol12'] = v.min(0) - 1; o.append(d)
    return pd.concat(o, ignore_index=True)
def opis(g, n):
    x = g.dropna(subset=['f6']); y = g.dropna(subset=['f12']); e = x.f6 - x.s6; sp = e.groupby(x.t).sum().sort_values(ascending=False); w = dict(co=n, n=len(x), spolek=x.t.nunique(), sr6=100 * x.f6.mean(), med6=100 * x.f6.median(), nadSPY=100 * e.mean(), na_spolke=100 * e.groupby(x.t).mean().mean(), bije=100 * (e > 0).mean())
    for k in (1, 3, 5): w[f'bez{k}'] = 100 * e[~x.t.isin(sp.index[:k])].mean() if len(sp) > k else np.nan
    p = x.m < pd.Period('2019-07', 'M'); return w | dict(I=100 * e[p].mean(), II=100 * e[~p].mean(), plus50=100 * (y.f12 >= .5).mean(), minus30=100 * (y.f12 <= -.3).mean(), dd12=100 * y.dd12.median(), dd12_50=100 * (y.dd12 <= -.5).mean())
def portf(M, wyb, N, reszta):
    w = {}; r = np.empty(len(M)); gz = 0; il = []
    for q, m in enumerate(M):
        L = wyb(m - 1)[:N]; v = {t: 1 / N for t in L}; k = .001 * sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); x = RW[IDX.get_loc(m)]; wol = 1 - len(L) / N; g = sum(a * x[t] for t, a in v.items()) + (wol * sr_[IDX.get_loc(m)] if reszta else 0); r[q] = g - k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in v.items()}; il.append(len(L)); gz += wol
    return r, np.mean(il)
if __name__ == '__main__':
    P = tabela(MM, True); G = P[(P.poz < 20) & (P.b >= 3)]; E = []
    for t, g in G.groupby('t'):
        o = g.m.astype('int64').values; e = np.cumsum(np.r_[1, np.diff(o) >= 6])
        for k in np.unique(e): h = g[e == k]; a = h.iloc[0]; E.append(dict(t=t, od=str(a.m), mies=len(h), beta=a.b, f6=100 * a.f6, f12=100 * a.f12, spy12=100 * a.s12, dd12=100 * a.dd12))
    E = pd.DataFrame(E).sort_values('od'); print('1. EPIZODY', len(E), 'spółek', G.t.nunique()); print(E.round(1).to_string(index=False)); E.round(2).to_csv('../wyniki/r244_epizody.csv', index=False); print('przypadki wg roku', G.groupby(G.m.dt.year).size().to_dict()); print('pierwsze wejścia: śr. 6 mies.', round(E.f6.mean(), 1), 'mediana', round(E.f6.median(), 1), '12:', round(E.f12.mean(), 1), round(E.f12.median(), 1), 'SPY12', round(E.spy12.mean(), 1), 'na plusie po 12', round(100 * (E.f12.dropna() > 0).mean()))
    Pw = tabela(MM, False); P8 = tabela(pd.period_range('2008-01', '2011-12', freq='M'), True); T = []
    for n, z in (('≥ 10 mld', P), ('lista 1000', Pw)):
        for k in (20, 50, 100):
            for a, b in ((-9, 2), (2, 3), (2.5, 99), (3, 99), (3.5, 99)): T.append(opis(z[(z.poz < k) & (z.b >= a) & (z.b < b)], f'{n}, {k} najm., beta ' + (f'< {b}' if a < 0 else f'{a}–{b}' if b < 99 else f'> {a}')))
    for a, b in ((-9, 2), (2, 3), (3, 99)): T.append(opis(P8[(P8.poz < 100) & (P8.b >= a) & (P8.b < b)], f'2008–2011, 100 najm., beta {a}–{b}'))
    T = pd.DataFrame(T); print('\n2-4.'); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r244_beta3.csv', index=False)
    rng = np.random.default_rng(194); print('\nbootstrap po spółkach, 6 mies., nadwyżka: 5 / 50 / 95')
    for n, z, k in (('≥ 10 mld, 20', P, 20), ('≥ 10 mld, 50', P, 50), ('≥ 10 mld, 100', P, 100), ('lista 1000, 100', Pw, 100)):
        x = z[z.poz < k].dropna(subset=['f6']); x = x.assign(e=x.f6 - x.s6, r=x.f6 - x[x.b < 3].groupby('m').f6.mean().reindex(x.m).values); g = x[x.b >= 3].groupby('t')[['e', 'r']].agg(['sum', 'size']); B = []
        for _ in range(4000): j = rng.integers(0, len(g), len(g)); q = g.values[j].sum(0); B.append((q[0] / q[1], q[2] / q[3]))
        print(n, 'vs SPY', (100 * np.quantile([b[0] for b in B], [.05, .5, .95])).round(1), 'vs reszta listy', (100 * np.quantile([b[1] for b in B], [.05, .5, .95])).round(1))
    s = SR.loc['2012-02':'2026-11'].values; H = 89; T = []; X = {m: g for m, g in P.groupby('m')}; KR = {}
    def dod(n, r, il=0): KR[n] = r; T.append(dict(portfel=n, spolek=il, CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, I=cagr(r[:H]), II=cagr(r[H:]), do2023=cagr(r[:143]), bez3=bez(pd.Series(r), pd.Series(s)), dzis=100 * (np.prod(1 + r) / np.maximum.accumulate(np.cumprod(1 + r))[-1] - 1)))
    dod('SPY', s)
    for k in (20, 50, 100):
        for N in (5, 10):
            for rz in (0, 1): r, il = portf(MR_, lambda m: X[m][(X[m].poz < k) & (X[m].b >= 3)].L.values, N, rz); dod(f'beta > 3 z {k} najm., do {N}, wolne w {"SPY" if rz else "gotówce"}', r, il)
    for n, f in (('beta < 2, 10 najm.', lambda g: g.b < 2), ('beta 2–3, 10 najm.', lambda g: (g.b >= 2) & (g.b < 3)), ('bez limitu, 10 najm.', lambda g: g.poz >= 0)): r, il = portf(MR_, lambda m: X[m][f(X[m])].L.values, 10, 0); dod(n, r, il)
    T = pd.DataFrame(T); print('\n5. PORTFELE'); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r244_portfele.csv', index=False)
    x = pd.PeriodIndex([MR_[0] - 1, *MR_]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for n, l, c in (('SPY', 'S&P 500', 'gray'), ('beta < 2, 10 najm.', '10 najmocniejszych z betą < 2', 'tab:blue'), ('beta > 3 z 100 najm., do 10, wolne w SPY', 'do 10 spółek z betą > 3 (reszta w S&P 500)', 'tab:red'), ('beta > 3 z 20 najm., do 5, wolne w SPY', 'do 5 spółek z betą > 3 z pierwszej 20 (reszta w S&P 500)', 'tab:orange')): v = np.r_[1, np.cumprod(1 + KR[n])]; ax[0].plot(x, v, color=c, lw=2, label=f'{l}: {cagr(KR[n]):.1f} % rocznie, spadek {dd(KR[n]):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([.5, 1, 2, 3, 5, 8, 12, 20, 30, 50])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); ax[0].legend(fontsize=9); ax[0].set_title('Spółki z betą > 3 wśród najmocniejszych z 6 miesięcy (≥ 10 mld USD), II 2012 – XI 2026, wymiana co miesiąc'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r244_beta3.png', dpi=130)
