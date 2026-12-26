"""Etap 175: ROIC + niski dług + wysoka marża, przegląd roczny i kwartalny. Protokół: etap 175."""
exec(open('d104_etap174.py').read().split("if __name__ == '__main__':")[0]); s_ = open('d100_koszyk_fcf.py').read(); exec(s_[s_.index('def sektor('):s_.index('SEK = ')])
U = pd.read_parquet('uniwersum174.parquet'); U = U[U.t.isin(A.columns)].drop_duplicates(['rok', 't']); C = pd.read_parquet('cechy175.parquet').drop_duplicates(['rok', 'm', 't']); C = {k: g.set_index('t') for k, g in C.groupby(['rok', 'm'])}; UY = {y: g.set_index('t').assign(sek=lambda x: x.sic.map(sektor)) for y, g in U.groupby('rok')}
RR = R.reindex(M); MD = pd.period_range('2012-01', '2026-10', freq='M'); ZN = {'roic': 1, 'dlug_akt': -1, 'm_op': 1, 'm_net': 1, 'm_fcf': 1}; TAB = {}
for m in MD:
    u = UY[m.year]; g = C[(m.year, m.month)]; x = u[['kap', 'sek', 'r2']].join(g[['roic', 'dlug_akt', 'de', 'm_op', 'm_net', 'm_fcf']]); x = x[A.loc[m].reindex(x.index).notna().values]
    for k, z in ZN.items(): x['X' + k] = (x[k] * z).rank(pct=True); x['S' + k] = (x[k] * z).groupby(x.sek).rank(pct=True)
    TAB[m] = x
def ocena_(x, c, sek=False): return x[[('S' if sek else 'X') + k for k in c]].mean(1, skipna=False).dropna()   # braki = odpada
W_ = {'A ROIC': ['roic'], 'B ROIC+niski dług': ['roic', 'dlug_akt'], 'C ROIC+marża': ['roic', 'm_op'], 'D ROIC+dług+marża': ['roic', 'dlug_akt', 'm_op'], 'E progi: D/E≤0,5, marża≥15 %': 'E'}
def wybor(m, c, N=20, big=False, sek=False, bez=(), trzym=(), buf=0):
    x = TAB[m]; x = x[~x.index.isin(bez)]
    if big: x = x[x.r2 <= 100]
    if c == 'E': o = x[(x.de <= .5) & (x.m_op >= .15)].roic.dropna()
    else: o = ocena_(x, c, sek)
    o = o.sort_values(ascending=False, kind='stable')
    if sek:
        l = []; ud = x.sek.value_counts(normalize=True)
        for q, p in ud.items(): l += list(o[x.sek.reindex(o.index) == q].index[:max(1, round(N * p))])
        return l
    if buf: zost = [t for t in trzym if t in o.index[:buf]]; return zost + [t for t in o.index if t not in zost][:N - len(zost)]
    return list(o.index[:N])
def bieg_(c, mies, wk=None, sklad=None, **kw):   # mies: miesiące decyzji (koniec), pierwszy zakup zawsze I 2012
    w = pd.Series(dtype=float); r = np.zeros(len(M)); ob = 0
    for i, m in enumerate(M):
        d = m - 1; k = 0
        if i == 0 or d.month in mies:
            l = wybor(d, c, trzym=list(w.index), **kw); n = pd.Series(1 / len(l), index=l); k = n.sub(w, fill_value=0).abs().sum(); ob += k; w = n
            if sklad is not None: sklad[d] = l
        q = RR.loc[m].reindex(w.index).fillna(0); r[i] = (w * q).sum() - .001 * k
        if wk is not None:
            for t, v in (w * q).items(): wk[t] = wk.get(t, 0) + v
        w = w * (1 + q); w /= w.sum()
    return r, ob / 2 / (len(M) / 12)
ROCZ, KW = {1}, {2, 5, 8, 11}
if __name__ == '__main__':
    pd.set_option('display.width', 230); O = lambda r: opis(r).iloc[0][['CAGR', 'h1', 'h2', 'DD', 'Sh', 't', 't2']].to_dict(); rows = []; S = {}; SK = {}
    for n, c in W_.items():
        for o, mm in (('rocznie', ROCZ), ('kwartalnie', KW)):
            wk = {}; sk = {}; r, ob = bieg_(c, mm, wk, sk); S[n, o] = r; SK[n, o] = sk; b3 = sorted(wk, key=wk.get)[-3:]
            rows.append(dict(wariant=n, przegląd=o, **O(r), obrót=round(ob * 100), bez3=round(cagr(bieg_(c, mm, bez=b3)[0][None])[0] * 100, 1), naj3=','.join(b3), min_spółek=min(map(len, sk.values()))))
    T = pd.DataFrame(rows); print('SPY', SP.to_dict()); print(T.to_string(index=False)); T.to_csv('../wyniki/r225_warianty.csv', index=False)
    tt = lambda e: round(e.mean() / e.std(ddof=1) * len(e) ** .5, 2)
    for n in W_: print(n, 'kwartalnie − rocznie t', tt(S[n, 'kwartalnie'] - S[n, 'rocznie']), '| vs A kwartalnie t', tt(S[n, 'kwartalnie'] - S['A ROIC', 'kwartalnie']) if n[0] != 'A' else '', '| vs A rocznie t', tt(S[n, 'rocznie'] - S['A ROIC', 'rocznie']) if n[0] != 'A' else '')
    D = W_['D ROIC+dług+marża']; rob = []
    for nz, c in (('A', ['roic']), ('D', D)):
        for op, kw in [('I/IV/VII/X', dict(mies={1, 4, 7, 10})), ('III/VI/IX/XII', dict(mies={3, 6, 9, 12})), ('co miesiąc', dict(mies=set(range(1, 13)))), ('N10', dict(N=10)), ('N30', dict(N=30)), ('ze 100', dict(big=True)), ('neutralnie sekt.', dict(sek=True)), ('bufor 40', dict(buf=40))]:
            kw = {'mies': KW, **kw}; r, ob = bieg_(c, **kw); rob.append(dict(w=nz, op=op, **O(r), obrót=round(ob * 100)))
    for op, c in (('marża netto', ['roic', 'dlug_akt', 'm_net']), ('marża FCF', ['roic', 'dlug_akt', 'm_fcf']), ('sam niski dług', ['dlug_akt']), ('sama marża op.', ['m_op']), ('dług+marża', ['dlug_akt', 'm_op'])): r, ob = bieg_(c, KW); rob.append(dict(w='kw', op=op, **O(r), obrót=round(ob * 100)))
    T2 = pd.DataFrame(rob); print(T2.to_string(index=False)); T2.to_csv('../wyniki/r225_odpornosc.csv', index=False)
    L = np.array([m.year for m in M]); print(pd.DataFrame({'A rocz': S['A ROIC', 'rocznie'], 'A kw': S['A ROIC', 'kwartalnie'], 'D rocz': S['D ROIC+dług+marża', 'rocznie'], 'D kw': S['D ROIC+dług+marża', 'kwartalnie'], 'SPY': spy}).add(1).groupby(L).prod().sub(1).mul(100).round(1).T.to_string())
    for n in ('A ROIC', 'D ROIC+dług+marża'): k = SK[n, 'kwartalnie']; print(n, list(k)[-1], k[list(k)[-1]], 'tech %', round(100 * np.mean([(TAB[m].sek.reindex(l) == 'technologia').mean() for m, l in k.items()])))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
    f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end')
    for n, q, kw in [('Sam ROIC, raz w roku', S['A ROIC', 'rocznie'], dict(color='tab:blue', lw=1.6)), ('Sam ROIC, co kwartał', S['A ROIC', 'kwartalnie'], dict(color='tab:blue', lw=1.6, ls='--')), ('ROIC + niski dług + marża, raz w roku', S['D ROIC+dług+marża', 'rocznie'], dict(color='tab:green', lw=2)), ('ROIC + niski dług + marża, co kwartał', S['D ROIC+dług+marża', 'kwartalnie'], dict(color='tab:green', lw=2, ls='--')), ('SPY', spy, dict(color='gray', lw=2.4))]:
        v = np.r_[1, np.cumprod(1 + q.astype(float))]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, label=f'{n}: {(v[-1] ** (12 / len(M)) - 1) * 100:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(x, h, **kw)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 16, 24])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('20 spółek z 500 największych po równo (II 2012 – XI 2026)'); ax[1].set_title('Obsunięcie od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r225_krzywe.png', dpi=130)
