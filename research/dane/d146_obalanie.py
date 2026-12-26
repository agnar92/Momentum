"""Etap 181 D: próba obalenia wejść z wolumenem (W3, W5)."""
from d145_momentum_portfele import *   # noqa: F403
n12 = szczyt.astype(float); OB = (DV / DV.rolling(12).mean()).values; nad = Gv > Sv; POP = np.vstack([np.zeros((1, NT), bool), ~nad[:-1] & np.isfinite(Sv[:-1])]); LI['500'] = {y: np.array([KOL[t] for t in l[:500] if t in KOL]) for y, l in {**{y: list(g.sort_values('kap', ascending=False).t) for y, g in U.groupby('rok')}, **W}.items()}
def masz(typ, prog, przerwa=6):
    M = (szczyt.values & ~(n12.shift(1).rolling(przerwa).max() > 0).values if typ == 'W3' else nad & POP) & (OB >= prog); return M & ~(pd.DataFrame(M).astype(float).shift(1).rolling(6).max() > 0).values
def kan(M, l, los=None):
    rng = np.random.default_rng(los) if los is not None else None
    def f(i): L = LI[l].get(IDX[i].year, np.array([], int)); c = L[M[i, L]]; return rng.permutation(c) if rng else c[np.argsort(-R3.values[i, c])]
    return f
def zad2(z):
    typ, pr, pz, N, l, s = z; M = S1v if typ == 'R6' else masz(typ, pr, pz); f = (lambda i: kand_pula(i, LI[l].get(IDX[i].year, np.array([], int)), 'R6')) if typ == 'R6' else kan(M, l, s); w = wiersz(typ, f, N); r, t, _ = sym(f, N, '2012-01', '2026-11'); o = np.sort(t[:, 0])[::-1]; w.update(obrot=pr, przerwa=pz, lista=l, los=s, sr_bez5=100 * o[5:].mean()); w['mediana_tr'] = 100 * np.median(o); return w
if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); q = [('R6', 0, 0, N, l, None) for N in (10, 20) for l in ('1000', '500')] + [('W3', p, z, N, l, None) for p in (1., 1.25, 1.5, 2., 2.5) for z in (3, 6, 9) for N in (10, 20) for l in ('1000', '500')] + [('W5', p, 6, N, l, None) for p in (1., 1.25, 1.5, 2., 2.5) for N in (10, 20) for l in ('1000', '500')] + [(t, 1.5, 6, 10, '1000', s) for t in ('W3', 'W5') for s in range(200)]
    with mp.Pool() as p: X = pd.DataFrame(p.map(zad2, q, 4))
    D = X[X.los.isna()].sort_values(['lista', 'N', 'wariant', 'przerwa', 'obrot']); K = ['lista', 'N', 'wariant', 'przerwa', 'obrot', 'CAGR', 'DD', 'Sharpe', '12–18', 'Sh 12–18', '19–26', 'Sh 19–26', '08–11', 'transakcji', 'zyskowne', 'falszywe', 'sr_trans', 'mediana_tr', 'sr_bez5', 'inwest']; print(D[K].round(2).to_string(index=False)); D[K].round(3).to_csv('../wyniki/r231_obalanie.csv', index=False)
    for t in ('W3', 'W5'):
        g = D[(D.wariant == t) & (D.obrot >= 1.25)]; b = D[D.wariant == 'R6'].set_index(['lista', 'N']); j = [b.loc[(a, n)] for a, n in zip(g.lista, g.N)]; print(t, 'siatka: bije bazę Sharpe w obu okresach %.0f %%, CAGR w obu %.0f %%, w 08–11 %.0f %%; bije SPY CAGR w obu okresach %.0f %%' % tuple(100 * np.mean(v) for v in ([x['Sh 12–18'] > y['Sh 12–18'] and x['Sh 19–26'] > y['Sh 19–26'] for (_, x), y in zip(g.iterrows(), j)], [x['12–18'] > y['12–18'] and x['19–26'] > y['19–26'] for (_, x), y in zip(g.iterrows(), j)], [x['08–11'] > y['08–11'] for (_, x), y in zip(g.iterrows(), j)], (g['12–18'] > 12) & (g['19–26'] > 16.2))))
        r = X[(X.wariant == t) & X.los.notna()]; print('  losowa kolejność:', {c: [round(r[c].quantile(a), 2) for a in (.05, .5, .95)] for c in ('CAGR', 'DD', 'Sharpe', '12–18', '19–26', '08–11')}, '| bije SPY w obu okresach %.0f %%' % (100 * ((r['12–18'] > 12) & (r['19–26'] > 16.2)).mean()))
    M = masz('W3', 1.5); f = kan(M, '1000'); import collections; print('liczba sygnałów W3 rocznie', collections.Counter(IDX[i].year for i in range(len(IDX)) if IDX[i].year >= 2012 for t in LI['1000'][IDX[i].year] if M[i, t]))
