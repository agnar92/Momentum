"""Etap 177: kontrole samego testu (dopisane po protokole): pokrycie cech, sygnał z przyszłości, losowe cechy i losowe portfele, moc; krzywe."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
exec(open('d124_test.py').read().split("if __name__ == '__main__':")[0])
rng = np.random.default_rng(1); SG, rodzina = sygnaly()
ile = {n: int(np.median([np.isfinite(sygnal(SG[n], x)).sum() for x in MM])) for n in rodzina}; print('spółek na miesiąc (mediana):', 'min', min(ile.values()), sorted(ile.items(), key=lambda z: z[1])[:6], 'mediana', int(np.median(list(ile.values()))))
baza = SG['ep']; kol = baza.columns
# sygnał z przyszłości: zwrot kolejnych 3 miesięcy po decyzji + duży szum - test MUSI to wykryć
przysz = (1 + R).rolling(3).apply(np.prod, raw=True).shift(-3).reindex(index=baza.index, columns=kol)
T = (przysz.rank(axis=1, pct=True) * .1 + pd.DataFrame(rng.random(baza.shape), index=baza.index, columns=kol) * .9).where(baza.notna()); s, t, _ = t_nw(regresja(T)); print(f'sygnał z przyszłości (10 %) : {s:.1f} %/rok, t {t:.1f}')
# losowe cechy, trwałe jak fundamenty (stała liczba na spółkę + mały szum co kwartał)
tt = []
for i in range(200):
    st = rng.random(len(kol)); T = pd.DataFrame(st[None] + .2 * rng.random(baza.shape), index=baza.index, columns=kol).where(baza.notna()).rank(axis=1, pct=True); tt.append(t_nw(regresja(T))[1])
tt = np.array(tt); print(f'200 losowych cech: średnie t {tt.mean():.2f}, odch. {tt.std():.2f}, |t|>2: {100 * (np.abs(tt) > 2).mean():.0f} %')
spy = SPY.reindex(MIES).values; S0 = opis(spy); bij = []; c = []
for i in range(1000):
    r = np.zeros(len(MIES)); st = rng.random(len(TK))
    for j, x in enumerate(MM):
        if j % 12 == 0: st = rng.random(len(TK))
        o = x['ix'][np.argsort(st[x['ix']])[:20]]; r[j] = np.nan_to_num(RM[j, o]).mean()
    o_ = opis(r); bij.append(o_['h1'] > S0['h1'] and o_['h2'] > S0['h2']); c.append(o_['CAGR'])
print(f"losowe 20 spółek (co rok, bez kosztów): mediana CAGR {np.median(c):.1f} %, 95. percentyl {np.percentile(c, 95):.1f}, bije SPY w obu okresach {100 * np.mean(bij):.0f} %")
X = pd.read_csv('../wyniki/r227_cechy.csv', index_col=0); f = X[X.grupa == 'test']; se = (f.cały / f.t_cały).abs().median(); se1 = (f.wybór / f.t_wybór).abs().median()
print(f'typowy błąd współczynnika: cały okres {se:.1f} pp/rok, okres wyboru {se1:.1f} pp/rok; cech {len(f)}, z dodatnim wynikiem w obu okresach {((f.wybór > 0) & (f.sprawdzian > 0)).sum()}')
print('przy t≥2 w całym okresie potrzeba różnicy ok.', round(2 * se, 1), 'pp/rok; po poprawce na', len(f), 'testów w okresie wyboru (t≥3) ok.', round(3 * se1, 1), 'pp/rok')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
fig, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([MIES[0] - 1, *MIES]).to_timestamp(how='end')
for n, q, kw in [('20 najwyższy ROIC', portfel(SG['roic'], 'top20'), dict(color='tab:blue', lw=1.7)), ('20: ROIC + wypłaty + mniej akcji', portfel(SG['Z ROIC + wypłaty + mniej akcji'], 'top20'), dict(color='tab:green', lw=1.7)),
                 ('20 największy skup akcji', portfel(SG['stopa_skupu'], 'top20'), dict(color='tab:orange', lw=1.5)), ('wszystkie 500 wg kapitalizacji', portfel(pd.DataFrame(), 'q5k'), dict(color='black', lw=1.2, ls='--')), ('S&P 500 (SPY)', spy, dict(color='gray', lw=2.6))]:
    v = np.r_[1, np.cumprod(1 + q)]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, label=f'{n}: {(v[-1] ** (12 / len(MIES)) - 1) * 100:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(x, h, **kw)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9)
ax[0].set_title('II 2012 – XI 2026, po równo, koszt 0,1 %'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r227_krzywe.png', dpi=130)
