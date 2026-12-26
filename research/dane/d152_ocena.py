"""Etap 182: ocena B (zwycięskie konie w teście), C (kiedy działa) i D (budowa portfela)."""
import os, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
E = os.environ['E181']; P = pd.read_pickle(f'{E}/panel182.pkl')[['m', 't', 'mom_sr', 'mom12_1', 'mom6', 'zm', 'f1', 'f3', 'f6', 'f12', 's1', 's3', 's6', 's12', 'q6', 'q3', 'q12']]; rng = np.random.default_rng(1); pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
def wczytaj(n): r = pd.read_pickle(f'{E}/pred_{n}.pkl'); r = r.pivot_table(index=['m', 't'], columns='met', values='p').reset_index(); r['średnia'] = r.groupby('m')[['drzewa', 'liniowa', 'siec']].rank(pct=True).mean(axis=1); return r
A = P.merge(wczytaj('wszystkie').rename(columns=lambda c: 'A_' + c if c not in ('m', 't') else c), on=['m', 't'], how='left').merge(wczytaj('pula_').rename(columns=lambda c: 'P_' + c if c not in ('m', 't') else c), on=['m', 't'], how='left'); A['losowo w puli'] = np.where(A.P_drzewa.notna(), rng.random(len(A)), np.nan); T = A[(A.m >= pd.Period('2013-01', 'M'))]
def mies(c, n, h=6, d=None):
    d = T if d is None else d; d = d[d[f'f{h}'].notna() & d[c].notna()]; q = d[d.groupby('m')[c].rank(ascending=False, method='first') <= n]; g = q.groupby('m'); return pd.DataFrame(dict(top=g[f'q{h}'].apply(lambda x: (x > .8).mean()), dol=g[f'q{h}'].apply(lambda x: (x <= .2).mean()), bije=(q[f'f{h}'] > q[f's{h}']).groupby(q.m).mean(), exs=(q[f'f{h}'] - q[f's{h}']).groupby(q.m).mean(), wyg=(q[f'f{h}'] >= .3).groupby(q.m).mean()))
def boot(e, bl=6, B=2000):
    e = e.dropna().values; k = len(e) // bl + 1; s = rng.integers(0, len(e) - bl + 1, (B, k)); b = np.array([e[(i[:, None] + np.arange(bl)).ravel()[:len(e)]].mean() for i in s]); return e.mean(), *np.quantile(b, [.025, .975])
if __name__ == '__main__':
    N_ = {'najprostsze: 12 mies. bez ostatniego': 'mom12_1', 'najprostsze: 6 mies.': 'mom6', 'średnia rang 3/6/9/12': 'mom_sr', 'od zera: liniowa': 'A_liniowa', 'od zera: drzewa': 'A_drzewa', 'od zera: sieć': 'A_siec', 'od zera: średnia 3 metod': 'A_średnia', 'wśród zwycięzców: liniowa': 'P_liniowa', 'wśród zwycięzców: drzewa': 'P_drzewa', 'wśród zwycięzców: sieć': 'P_siec', 'wśród zwycięzców: średnia': 'P_średnia', 'wśród zwycięzców: losowo': 'losowo w puli'}
    for n in (10, 20, 50):
        bz = mies('mom_sr', n); w = []
        for k, c in N_.items():
            z = mies(c, n); d = boot(z.top - bz.top); e = boot(z.exs - bz.exs); w.append(dict(metoda=k, zwyciezcy=100 * z.top.mean(), dol=100 * z.dol.mean(), bije_spy=100 * z.bije.mean(), plus30=100 * z.wyg.mean(), ponad_spy=100 * z.exs.mean(), do2019=100 * z.exs[z.index.year <= 2019].mean(), od2020=100 * z.exs[z.index.year > 2019].mean(), vs_mom_top=100 * d[0], t_d=100 * d[1], t_g=100 * d[2], vs_mom_zw=100 * e[0], z_d=100 * e[1], z_g=100 * e[2]))
        W = pd.DataFrame(w).round(1); print(f'\nTEST 2013–2026, {n} najwyżej ocenionych, 6 miesięcy (przypadek: 20 % / 20 %)'); print(W.to_string(index=False)); W.to_csv(f'../wyniki/r232_uczenie_{n}.csv', index=False)
    print('\nZwycięzcy wg roku (20 spółek):'); print(pd.DataFrame({k: (lambda z: 100 * z.top.groupby(z.index.year).mean())(mies(N_[k], 20)) for k in ('średnia rang 3/6/9/12', 'od zera: średnia 3 metod', 'wśród zwycięzców: średnia')}).round(0).T.to_string())
