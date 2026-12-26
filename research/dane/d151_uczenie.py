"""Etap 182 B: uczenie od zera (krocząco, test 2013–2026): surowa historia ceny i obrotu; drugi wariant tylko wśród zwycięzców z pełnym zestawem cech."""
import sys, os, numpy as np, pandas as pd, warnings, multiprocessing as mp; warnings.filterwarnings('ignore'); os.environ.setdefault('OMP_NUM_THREADS', '1')
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
E = os.environ['E181']; RAW = [f'zw{k}' for k in range(1, 25)] + [f'ob{k}' for k in range(1, 13)] + ['zm']; RYN = ['spy1', 'spy3', 'spy6', 'spy12', 'spy_zm', 'rozrzut', 'szerokosc']
def pula():
    """Górne 20 % wg średniej rang zwrotów 3/6/9/12 mies. + cechy etapu 181 (rangi w puli)."""
    import d144_momentum_cechy as D
    P = pd.read_pickle(f'{E}/panel182.pkl'); P = P[P.mom_sr >= P.groupby('m').mom_sr.transform(lambda x: x.quantile(.8))].reset_index(drop=True); X = {k: v.values for k, v in D.CECHY.items()}; ii = np.array([D.IDX.get_loc(m) for m in P.m]); jj = P.t.values
    for k, v in X.items(): P['c_' + k] = v[ii, jj]
    ro = {}; R6 = D.R6.values; KO = {t: i for i, t in enumerate(D.TK)}; T = np.array(D.TK)[jj]; r = []; f = []; s = []
    for m, i, t in zip(P.m, ii, T):
        l = D.rodzina(m.year).get(t); r.append(np.nanmean(R6[i, [KO[z] for z in l]]) if l is not None else np.nan); f.append(D.fund(t, m)); g = D.RAT.get(t); q = g[(g.m <= m) & (g.m > m - 4)] if g is not None else []; s.append((q.sue.iloc[-1], q.reakcja.iloc[-1]) if len(q) else (np.nan, np.nan))
    P['c_rodzina'] = r; P['c_yy'], P['c_acc'] = np.array(f, float).T; P['c_sue'], P['c_reakcja'] = np.array(s, float).T; c = [x for x in P if x.startswith('c_')]; P[c] = P.groupby('m')[c].rank(pct=True).astype('float32'); P.to_pickle(f'{E}/pula182.pkl'); print('pula', P.shape)
def zad(z):
    wer, met, y = z; P = pd.read_pickle(f'{E}/{"panel182" if wer == "wszystkie" else "pula182"}.pkl'); F = RAW + ([c for c in P if c.startswith('c_')] if wer != 'wszystkie' else []); lata = np.array([m.year for m in P.m]); pierwszy = pd.Period(f'{y}-01', 'M'); tr = P[(P.m <= pierwszy - 7) & P.f6.notna()]; te = P[lata == y]
    ytr = (tr.groupby('m').f6.rank(pct=True) - .5).values.astype('float32')
    if met == 'liniowa': X = tr[F].fillna(.5); mo = Ridge(alpha=3000).fit(X, ytr); p = mo.predict(te[F].fillna(.5))
    elif met == 'drzewa': G = F + RYN; mo = HistGradientBoostingRegressor(max_iter=250, learning_rate=.03, max_leaf_nodes=16, min_samples_leaf=400 if wer == 'wszystkie' else 150, l2_regularization=20, max_features=.4, random_state=0).fit(tr[G], ytr); p = mo.predict(te[G])
    else:
        G = F + RYN; mu, sd = tr[RYN].mean(), tr[RYN].std(); f = lambda d: np.hstack([(d[F].fillna(.5).values - .5) * 3.4, ((d[RYN] - mu) / sd).clip(-3, 3).values]).astype('float32'); X = f(tr); p = np.zeros(len(te))
        for s in range(3): p += MLPRegressor(hidden_layer_sizes=(24, 8), alpha=.05, learning_rate_init=1e-3, batch_size=1024, max_iter=8, random_state=s).fit(X, ytr).predict(f(te))
    return te[['m', 't']].assign(wer=wer, met=met, p=p)
if __name__ == '__main__':
    if sys.argv[1] == 'pula': pula()
    else:
        with mp.Pool(4) as p: r = pd.concat(p.imap_unordered(zad, [(sys.argv[1], m, y) for m in ('drzewa', 'siec', 'liniowa') for y in range(2026, 2012, -1)], 1)); r.to_pickle(f'{E}/pred_{sys.argv[1]}.pkl'); print('gotowe', len(r))
