"""Etap 261: R² niezależne od stażu: szansa R²/(1−R²) rośnie ok. proporcjonalnie do długości (trend ~ n², błądzenie kursu wokół prostej ~ n), więc przeliczamy ją na 10 lat: q = R²/(1−R²) × 120/n."""
import json
import numpy as np
import pandas as pd
D = json.load(open('../../docs/data/na_lata.json'))
def r2(c, okno=None):
    y = np.array([np.nan if v is None else np.log(v) for v in c]); y = y[np.argmax(np.isfinite(y)):]; y = y[-(okno + 1):] if okno else y; g = np.isfinite(y); x = np.arange(len(y))[g]
    return (np.corrcoef(x, y[g])[0, 1] ** 2, len(y) - 1) if len(y) > 36 else (np.nan, 0)
def p(r, n): q = r / (1 - r) * 120 / n; return q / (1 + q)
def p2(r, n): q = r / (1 - r) * (120 / n) ** 2; return q / (1 + q)
for rk in ('USA', 'GPW'):
    H = {k: v['c'] for k, v in D['h'].items() if k.startswith(rk)}; R = pd.DataFrame([(k, *r2(c)) for k, c in H.items()], columns=['t', 'r', 'n']).dropna(); R['p'] = p(R.r, R.n); R['p2'] = p2(R.r, R.n)
    print(rk, len(R), 'związek ze stażem (Spearman): zwykłe', round(R.r.corr(R.n, 'spearman'), 2), 'przeliczone', round(R.p.corr(R.n, 'spearman'), 2), 'kwadrat', round(R.p2.corr(R.n, 'spearman'), 2)); R['g'] = pd.cut(R.n / 12, [0, 7, 12, 20, 30, 99]); print(R.groupby('g', observed=True)[['r', 'p', 'p2']].median().round(2).assign(ile=R.groupby('g', observed=True).size()))
    S = [k for k, c in H.items() if r2(c)[1] >= 240]; print('te same spółki z ≥ 20 lat,', len(S)); print(pd.DataFrame({L: {'zwykłe': np.median([r2(H[k], 12 * L)[0] for k in S]), 'przeliczone': np.median([p(*r2(H[k], 12 * L)) for k in S]), 'kwadrat': np.median([p2(*r2(H[k], 12 * L)) for k in S])} for L in (4, 5, 7, 10, 15, 20)}).round(2))
    for t in ('AAPL', 'MSFT', 'AVGO', 'NVDA', 'PLTR', 'TSLA', 'APP', 'GEV', 'KO', 'ALE', 'XTB', 'PKO', 'LPP'):
        q = R[R.t == f'{rk}:{t}']
        if len(q): print(t, round(q.n.iloc[0] / 12), q.r.round(2).iloc[0], q.p.round(2).iloc[0], end=' | ')
    print()
