"""Etap 182 B, przebieg 2: cel wprost - szansa na zwycięskiego konia / przegranego / zwrot (krocząco, test 2013–2026)."""
import sys, os, numpy as np, pandas as pd, warnings, multiprocessing as mp; warnings.filterwarnings('ignore'); os.environ.setdefault('OMP_NUM_THREADS', '1')
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from d151_uczenie import RAW, RYN, E
def zad(z):
    wer, met, y = z; P = pd.read_pickle(f'{E}/{"panel182" if wer == "wszystkie" else "pula182"}.pkl'); F = RAW + ['mom_sr'] + ([c for c in P if c.startswith('c_')] if wer != 'wszystkie' else []); lata = np.array([m.year for m in P.m]); tr = P[(P.m <= pd.Period(f'{y}-01', 'M') - 7) & P.f6.notna()]; te = P[lata == y]; c = (tr.f6 - tr.groupby('m').f6.transform('mean')).clip(-1, 1); cel = {'gora': (tr.q6 > .8).astype(int), 'dol': (tr.q6 <= .2).astype(int), 'zwrot': c}; o = te[['m', 't']].copy(); k = dict(max_iter=150, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=400 if wer == 'wszystkie' else 150, l2_regularization=20, max_features=.4, random_state=0)
    for n, v in cel.items():
        if met == 'drzewa': G = F + RYN; o[n] = HistGradientBoostingRegressor(**k).fit(tr[G], v).predict(te[G]) if n == 'zwrot' else HistGradientBoostingClassifier(**k).fit(tr[G], v).predict_proba(te[G])[:, 1]
        else:
            f = lambda d: np.hstack([d[F].fillna(.5).values - .5, (d[F].fillna(.5).values - .5) ** 2, (d[['mom_sr']].values - .5) * ((d[RYN].values - tr[RYN].mean().values) / tr[RYN].std().values).clip(-3, 3)]).astype('float64'); X = f(tr); o[n] = Ridge(alpha=3000).fit(X, v).predict(f(te)) if n == 'zwrot' else LogisticRegression(C=.01, max_iter=200).fit(X, v).predict_proba(f(te))[:, 1]
    return o.assign(wer=wer, met=met)
if __name__ == '__main__':
    with mp.Pool(4) as p: r = pd.concat(p.imap_unordered(zad, [(w, m, y) for y in range(2026, 2012, -1) for w in ('wszystkie', 'pula') for m in ('drzewa', 'liniowa')], 1)); r.to_pickle(f'{E}/pred2.pkl'); print('gotowe', len(r))
