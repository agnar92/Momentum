"""Etap 181 E: podokresy (mediana 200 losowych portfeli) i rankingowe CEM vs SPY."""
from d147_wczesnie import *   # noqa: F403
if __name__ == '__main__':
    ms = pd.period_range('2012-02', '2026-11', freq='M'); PO = {'2012–15': (2012, 2015), '2016–18': (2016, 2018), '2019': (2019, 2019), '2020': (2020, 2020), '2021': (2021, 2021), '2022–24': (2022, 2024), '2025–26': (2025, 2026)}; n = list(KM); w = []
    with mp.Pool() as p: X = pd.DataFrame(p.map(z3, [(k, s) for k in (n[0], n[2], n[5]) for s in range(200)], 8))
    f = lambda r: {o: 100 * (np.prod(1 + r[[a <= m.year <= b for m in ms]]) ** (12 / sum(a <= m.year <= b for m in ms)) - 1) for o, (a, b) in PO.items()}
    for k, g in X.groupby('n'): w.append(dict(portfel=k + ' (mediana)', **pd.DataFrame([f(r) for r in g.r]).median()))
    for l in ('100', '1000'): w.append(dict(portfel=f'CEM10 wg R6, lista {l}', **f(sym(lambda i: kand_pula(i, LI[l].get(IDX[i].year, np.array([], int)), 'R6'), 10, '2012-01', '2026-11')[0])))
    w.append(dict(portfel='SPY', **f(SR.loc['2012-02':'2026-11'].values))); T = pd.DataFrame(w).round(1); print(T.to_string(index=False)); T.to_csv('../wyniki/r231_podokresy.csv', index=False)
