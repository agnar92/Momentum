"""Etap 182 B, przebieg 2: ocena w teście i portfele; kalibracja szansy."""
from d153_kiedy_budowa import *   # noqa: F403
import d152_ocena as O
from d154_portfele_B import w2
if __name__ == '__main__':
    Q = pd.read_pickle(f'{E}/pred2.pkl'); Q['nazwa'] = Q.wer.map({'wszystkie': 'wszystkie', 'pula': 'zwycięzcy'}) + '/' + Q.met; Q['g-d'] = Q.gora - Q.dol; W = Q.pivot_table(index=['m', 't'], columns='nazwa', values=['gora', 'g-d', 'zwrot']); W.columns = [f'{b} {a}' for a, b in W.columns]; K = list(W.columns); A2 = O.T.merge(W.reset_index(), on=['m', 't'], how='left'); g = A2.groupby('m')
    A2['mom+gora'] = g['wszystkie/drzewa gora'].rank(pct=True) + g.mom6.rank(pct=True); A2['zgoda 4 zwrot'] = sum(g[k].rank(pct=True).fillna(0) for k in K if k.endswith('zwrot') and k.startswith('wszystkie')) + g.mom_sr.rank(pct=True); L_ = ['mom6', 'mom_sr', *K, 'mom+gora', 'zgoda 4 zwrot']; D = {m: x for m, x in A2.groupby('m')}
    for n in (10, 20):
        bz = O.mies('mom6', n, d=A2); w = []
        for c in L_: z = O.mies(c, n, d=A2); d = O.boot(z.top - bz.top); e = O.boot(z.exs - bz.exs); r, ob = portfel(c, n, 1, dane=D); p = w2(c, r, ob); w.append(dict(ocena=c, zwyciezcy=100 * z.top.mean(), dol=100 * z.dol.mean(), bije_spy=100 * z.bije.mean(), ponad_spy=100 * z.exs.mean(), do2019=100 * z.exs[z.index.year <= 2019].mean(), od2020=100 * z.exs[z.index.year > 2019].mean(), d_top=100 * d[0], od=100 * d[1], do=100 * d[2], d_zw=100 * e[0], z_od=100 * e[1], z_do=100 * e[2], CAGR=p['CAGR'], DD=p['DD'], Sh=p['Sharpe'], C1=p['do2019'], C2=p['od2020'], okna36=p['okna36']))
        T = pd.DataFrame(w).round(1); print(f'\nPRZEBIEG 2, test 2013–2026, {n} spółek; różnice vs najprostsze 6 mies.'); print(T.to_string(index=False)); T.to_csv(f'../wyniki/r232_uczenie2_{n}.csv', index=False)
    x = A2[A2.q6.notna()]; x['kub'] = pd.cut(x['wszystkie/drzewa gora'], [0, .1, .15, .2, .25, .3, .35, .4, 1]); print('\nKALIBRACJA: przewidziana szansa na konia -> rzeczywista'); print(x.groupby('kub', observed=True).agg(n=('q6', 'size'), przewidziana=('wszystkie/drzewa gora', 'mean'), rzeczywista=('q6', lambda q: (q > .8).mean()), dol=('q6', lambda q: (q <= .2).mean()), zwrot=('f6', 'mean')).round(3).to_string())
