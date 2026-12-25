"""Etap 180 C: co odróżnia zapłony, które trwały, od tych, które zgasły; model uczony 2013–2020, sprawdzony 2021–2025 i 2026; podtrzymanie."""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from scipy.stats import rankdata, spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import QuantileTransformer
E = os.environ['E180']; Z = pd.read_pickle(f'{E}/zaplony.pkl'); X_ = pd.read_parquet(f'{E}/teksty.parquet').drop(columns='poczatek') if os.path.exists(f'{E}/teksty.parquet') else None
if X_ is not None: Z = Z.merge(X_, on=['t', 'k'], how='left')
Z = Z[~(Z.zamroz < .007)].copy(); Z['m'] = pd.to_datetime(Z.data).dt.to_period('M'); rng = np.random.default_rng(3)
for a in ('wyniki', 'branża', 'wiadomość', 'brak'): Z['typ_' + a] = (Z.typ == a).astype(float)
WYJ = {'t', 'k', 'data', 'rok', 'typ', 'zamroz', 'zw6', 'ex6', 'ex3', 'ex1', 'm', 'p_ex', 'p_zw'}; F = [c for c in Z.columns if c not in WYJ and not c.startswith('p_')]; PF = [c for c in Z.columns if c.startswith('p_') and c not in WYJ]
O1, O2 = Z.rok <= 2020, Z.rok >= 2021
def ci(z, sel, y='ex6', B=1000):
    """Różnica średnich (wybrane − reszta) z bootstrapem po miesiącach."""
    ms = z.m.unique(); a = z.assign(s=sel.astype(float), v=z[y].clip(-1, 2)); g = a.assign(sv=a.s * a.v, r=1 - a.s, rv=(1 - a.s) * a.v).groupby('m')[['s', 'sv', 'r', 'rv']].sum().reindex(ms).values; f = lambda q: q[1] / q[0] - q[3] / q[2] if q[0] and q[2] else np.nan
    b = [f(g[rng.integers(0, len(g), len(g))].sum(0)) for _ in range(B)]; return f(g.sum(0)), *np.nanpercentile(b, [2.5, 97.5])
def op(z, y='zw6', x='ex6'): return f'n {len(z)}, trwa(≥+30 %) {100 * (z[y] >= .3).mean():.0f} %, gaśnie(≤−10 %) {100 * (z[y] <= -.1).mean():.0f} %, śr. ponad SPY {100 * z[x].clip(-1, 2).mean():+.1f} %, mediana {100 * z[x].median():+.1f} %'
if __name__ == '__main__':
    A = Z[Z.zw6.notna()]; print('WSZYSTKIE zapłony:', op(A)); print('do 2020:', op(A[O1])); print('2021+:', op(A[O2]))
    for a, g in A.groupby('typ'): print(' rodzaj', a, op(g), '| do 2020 %+.1f / 2021+ %+.1f' % (100 * g[g.rok <= 2020].ex6.clip(-1, 2).mean(), 100 * g[g.rok >= 2021].ex6.clip(-1, 2).mean()))
    w = []
    for f in F:
        x = A[f].astype(float); 
        if x.notna().sum() < 400: continue
        r = {}
        for n, o in (('1', O1), ('2', O2)):
            q = A[o & x.notna()]; r['ic' + n] = spearmanr(q[f], q.ex6)[0] if len(q) > 100 else np.nan; r['n' + n] = len(q)
        q = A[x.notna()]; hi = q[f] >= q[f].quantile(.8) if q[f].nunique() > 5 else q[f] == q[f].max(); lo = q[f] <= q[f].quantile(.2) if q[f].nunique() > 5 else ~hi
        if hi.sum() < 30: continue
        d = ci(q, hi); w.append(dict(cecha=f, **r, trwa_g=100 * (q.zw6[hi] >= .3).mean(), trwa_d=100 * (q.zw6[lo] >= .3).mean(), gasnie_g=100 * (q.zw6[hi] <= -.1).mean(), gasnie_d=100 * (q.zw6[lo] <= -.1).mean(), roznica=100 * d[0], ci_d=100 * d[1], ci_g=100 * d[2]))
    W = pd.DataFrame(w); W['zgodne'] = np.sign(W.ic1) == np.sign(W.ic2); W = W.sort_values('roznica', ascending=False); pd.set_option('display.width', 220); print(W.round(3).to_string(index=False)); W.round(3).to_csv('../wyniki/r230_zaplony_cechy.csv', index=False)
    Y = A.ex6.clip(-1, 1.5); tr = A[O1 & (A.k + 128 < A.k[A.rok >= 2021].min())]; te = A[O2]; y = tr.ex6.clip(-1, 1.5).rank(pct=True)
    M = {'liniowy': make_pipeline(SimpleImputer(strategy='median'), QuantileTransformer(n_quantiles=100), RidgeCV(alphas=np.logspace(0, 4, 9))), 'drzewa': HistGradientBoostingRegressor(max_iter=150, learning_rate=.03, max_leaf_nodes=8, min_samples_leaf=40, l2_regularization=5, random_state=0)}
    ok = [f for f in F if tr[f].notna().mean() > .3]; P = 0
    for n, mo in M.items():
        mo.fit(tr[ok].astype(float), y); p = mo.predict(te[ok].astype(float)); P = P + rankdata(p) / len(p)
        for nn, s in (('2021–25', te.rok <= 2025), ('2026', te.rok == 2026)): q = te[s]; ps = pd.Series(p, te.index)[s]; g = ps >= ps.quantile(.8); d = ci(q, g); print(f'MODEL {n} {nn}: górne 20 %:', op(q[g]), '| reszta:', op(q[~g]), '| różnica %.1f pp [%.1f; %.1f] IC %.3f' % (*(100 * v for v in d), spearmanr(ps, q.ex6)[0]))
    te = te.assign(p=P); te.to_pickle(f'{E}/te.pkl')
    B = Z[Z.p_ex.notna()]; print('\nPODTRZYMANIE (cechy z 63 sesji, wynik 63.–189.):', op(B, 'p_zw', 'p_ex')); w = []
    for f in PF:
        q = B[B[f].notna()]; hi = q[f] >= q[f].quantile(.8) if q[f].nunique() > 5 else q[f] == q[f].max(); d = ci(q, hi, "p_ex"); w.append(dict(cecha=f, n=len(q), ic1=spearmanr(q[f][q.rok <= 2020], q.p_ex[q.rok <= 2020])[0], ic2=spearmanr(q[f][q.rok >= 2021], q.p_ex[q.rok >= 2021])[0], trwa=100 * (q.p_zw[hi] >= .3).mean(), trwa_reszta=100 * (q.p_zw[~hi] >= .3).mean(), roznica=100 * d[0], ci_d=100 * d[1], ci_g=100 * d[2]))
    q = B[B.p_sue2.notna() & B.p_reak2.notna() & B.p_acc.notna()]; hi = (q.p_sue2 > 0) & (q.p_reak2 > 0) & (q.p_acc > 0); d = ci(q, hi, 'p_ex'); w.append(dict(cecha='drugi dobry raport: lepszy, kurs w górę, przychody szybciej', n=len(q), trwa=100 * (q.p_zw[hi] >= .3).mean(), trwa_reszta=100 * (q.p_zw[~hi] >= .3).mean(), roznica=100 * d[0], ci_d=100 * d[1], ci_g=100 * d[2]))
    W2 = pd.DataFrame(w).round(3); print(W2.to_string(index=False)); W2.to_csv('../wyniki/r230_podtrzymanie.csv', index=False)
