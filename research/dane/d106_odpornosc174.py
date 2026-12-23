"""Etap 174, część 3: neutralność sektorowa, bez największych zwycięzców, inny miesiąc przeglądu, wykres."""
exec(open('d104_etap174.py').read().split("if __name__ == '__main__':")[0]); pd.set_option('display.width', 230); pd.set_option('display.max_rows', 100)
s_ = open('d100_koszyk_fcf.py').read(); exec(s_[s_.index('def sektor('):s_.index('SEK = ')])
U4 = pd.read_parquet('uniwersum174.parquet'); SIC = {(r.rok, r.t): sektor(r.sic) for r in U4.itertuples()}
for y, D in DANE.items():
    D['sek'] = np.array([SIC[(y, t)] for t in D['g'].t]); raw = pd.DataFrame({c: D['g'][c] * (-1 if c in MINUS else 1) for c in CECHY}); D['XS'] = raw.groupby(D['sek']).rank(pct=True)
def sek_top(S, D, N=20):   # po równo wg udziału sektora w liczbie spółek uniwersum (najlepsze w każdym sektorze)
    W = np.zeros(S.shape, np.float32)
    for q in np.unique(D['sek']):
        m = D['sek'] == q; n = max(1, round(N * m.mean())); sub = np.where(np.isfinite(S[:, m]), S[:, m], -1) + np.arange(m.sum()) * -1e-7; ix = np.argsort(-sub, 1)[:, :n]; w = np.zeros(sub.shape, np.float32); np.put_along_axis(w, ix, m.mean() / n, 1); W[:, m] = w
    return W / W.sum(1, keepdims=True)
ew = bieg(lambda y, D: np.full((1, len(D['g'])), 1 / len(D['g'])))[0]
r = bieg(lambda y, D: sek_top(D['XS'][CECHY].values.T, D)); o = opis(r).set_axis(CECHY); e = r - ew[None]; te = lambda m: e[:, m].mean(1) / e[:, m].std(1, ddof=1) * m.sum() ** .5
o['tEW'] = te(np.ones(len(M), bool)); o['tEW1'] = te(H1); o['tEW2'] = te(H2); o = o.sort_values('tEW', ascending=False); o.round(2).to_csv('../wyniki/r224_neutralne_sektorowo.csv')
print('SEKTOROWO NEUTRALNE top 20 (t vs 500 równo; EW CAGR', round(cagr(ew[None])[0] * 100, 1), ')'); print(o[['CAGR', 'h1', 'h2', 'DD', 'Sh', 't', 'tEW', 'tEW1', 'tEW2']].round(1).iloc[list(range(18)) + list(range(-6, 0))].to_string())
Z = {'ROIC': ['roic'], 'koszty sprzedaży i zarządu ÷ zysk brutto': ['sga_gp'], 'gotówka netto ÷ kapitalizacja': ['gotowka_netto_kap'], 'B+R ÷ przychody': ['rd_przych'], 'ROIC + wypłaty + mniej akcji (wybrany z 2012–18)': ['roic', 'stopa_wyplat', 'zm_akcji1'], 'gotówka + mniej akcji (z 2012–18)': ['gotowka_akt', 'zm_akcji1'],
     'ROIC + B+R + wypłaty (po fakcie)': ['roic', 'rd_przych', 'stopa_wyplat'], 'ROIC + niskie koszty + mniej akcji': ['roic', 'sga_gp', 'zm_akcji1']}
sc = lambda D, c, col='X': D[col][c].fillna(.5).values.mean(1)[None].astype(np.float32)
OFF = {k: przygotuj(k) for k in (3, 6, 9)}; rows = []; KR = {}
for n, c in Z.items():
    b = bieg(lambda y, D: topn(sc(D, c), 20)); KR[n] = b[0]; a = opis(b).iloc[0]; bez = set()
    for _ in range(3):   # usuń kolejno spółkę o największym wkładzie
        wk = {}
        for y, D in DANE.items():
            S = sc(D, c); S[:, D['g'].t.isin(bez).values] = np.nan; w = topn(S, 20)[0]
            for i in np.nonzero(w)[0]: wk[D['g'].t[i]] = wk.get(D['g'].t[i], 0) + w[i] * (D['G'][-1, i] - 1)
        bez.add(max(wk, key=wk.get))
        def wb(y, D, B=set(bez)): S = sc(D, c); S[:, D['g'].t.isin(B).values] = np.nan; return topn(S, 20)
        if _ == 0: bez1 = cagr(bieg(wb))[0] * 100
    bez3 = cagr(bieg(wb))[0] * 100; off = [round(cagr(bieg(lambda y, D: topn(sc(D, c), 20), dane=dn)[:, k:])[0] * 100, 1) for k, dn in OFF.items()]
    sn = opis(bieg(lambda y, D: sek_top(sc(D, c, 'XS'), D))).iloc[0]; k2 = opis(bieg(lambda y, D: topn(sc(D, c), 20, D['big']))).iloc[0]; beta = np.cov(b[0], spy)[0, 1] / np.var(spy, ddof=1); yr = pd.Series(1 + b[0]).groupby(np.array([m.year for m in M])).prod(); ys = pd.Series(1 + spy).groupby(np.array([m.year for m in M])).prod()
    tech = np.mean([(topn(sc(D, c), 20)[0] * (D['sek'] == 'technologia')).sum() for D in DANE.values()]); rows.append((n, a.CAGR, a.h1, a.h2, a.DD, a.Sh, a.t, round(beta, 2), f'{int((yr > ys).sum())}/15', round(tech * 100), round(bez1, 1), round(bez3, 1), ','.join(sorted(bez)), off, sn.CAGR, sn.h1, sn.h2, k2.CAGR))
print(pd.DataFrame(rows, columns=['zestaw', 'CAGR', 'h1', 'h2', 'DD', 'Sh', 't', 'beta', 'lata>SPY', '%tech', 'bez1', 'bez3', 'usunięte', 'IV/VII/X', 'sekt.neutr', 'sn_h1', 'sn_h2', 'ze100']).to_string(index=False)); pd.DataFrame(rows).to_csv('../wyniki/r224_odpornosc.csv', index=False)
print('SPY z tych samych okresów (IV/VII/X):', [round(cagr(spy[None, k:])[0] * 100, 1) for k in OFF]); T_ = bieg(lambda y, D: ((D['sek'] == 'technologia') / (D['sek'] == 'technologia').sum())[None]); print('cała technologia równo', opis(T_).iloc[0].to_dict())
for n in list(Z)[4:5]: print('skład I 2026', n, DANE[2026]['g'].t[topn(sc(DANE[2026], Z[n]), 20)[0] > 0].tolist())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end')
for n, q, kw in [('ROIC + wypłaty + mniej akcji', KR['ROIC + wypłaty + mniej akcji (wybrany z 2012–18)'], dict(color='tab:green', lw=2.4)), ('Sam ROIC', KR['ROIC'], dict(color='tab:blue', lw=1.4)), ('Sam niski udział kosztów w zysku brutto', KR['koszty sprzedaży i zarządu ÷ zysk brutto'], dict(color='tab:orange', lw=1.4)), ('500 spółek po równo', ew, dict(color='black', lw=1, ls='--')), ('SPY', spy, dict(color='gray', lw=2.4))]:
    v = np.r_[1, np.cumprod(1 + q.astype(float))]; ax[0].plot(x, v, label=f'{n}: {(v[-1] ** (12 / len(M)) - 1) * 100:.1f} % rocznie'.replace('.', ','), **kw); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 16])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); [a.axvline(pd.Timestamp('2019-01-31'), color='tab:red', ls=':', lw=1) for a in ax]
ax[0].text(pd.Timestamp('2019-03-10'), 1.05, 'sprawdzian →', color='tab:red', fontsize=9); ax[0].legend(fontsize=9); ax[0].set_title('Koszyki 20 spółek z 500 największych, wybór co styczeń (II 2012 – XI 2026)'); ax[1].set_title('Obsunięcie od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r224_krzywe.png', dpi=130)
