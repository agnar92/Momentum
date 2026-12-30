"""Etap 218: niezależny audyt listy (linia z 7 miesięcznych zamknięć, tylko pandas, surowe dane EODHD i SEC, bez kursów tygodniowych)."""
import numpy as np, pandas as pd, sys, warnings  # noqa: E401
warnings.filterwarnings('ignore')
U = pd.read_parquet('uniwersum178.parquet', columns=['rok', 't', 'kap', 'cena']); x = pd.read_parquet('ceny_m.parquet'); spy = x[x.t == 'SPY']; x = x[x.t.isin(set(U.t))]; f = lambda x: x.assign(m=pd.to_datetime(x.data).dt.to_period('M')).drop_duplicates(['t', 'm'], keep='last')
x = f(x); A = x.pivot(index='m', columns='t', values='adj'); A = A.where(A > 0); R = A.pct_change(fill_method=None); R = R.where((R < 4) & (R > -.98)); OST = A.apply(lambda s: s.last_valid_index()); S_ = f(spy).set_index('m').adj.reindex(A.index); SP = S_.pct_change() if S_.notna().sum() > 100 else None
if SP is None: q = pd.read_csv('spy_miesieczne_2004.csv', index_col=0).iloc[:, 0]; q.index = pd.PeriodIndex(q.index, freq='M'); SP = q.pct_change().reindex(A.index)
KJ = {r: g.set_index('t').kap for r, g in U.groupby('rok')}
def sygnal(d, W=7):   # wszystko, co znane na koniec miesiąca d
    Y = np.log(A.loc[d - W + 1:d]); Y = Y.dropna(axis=1); z = np.arange(W) - (W - 1) / 2; k = pd.Series(z @ Y.values / (z @ z), Y.columns); kj = KJ[d.year]; kap = kj * (A.loc[d] / A.loc[pd.Period(f'{d.year}-01', 'M')]).reindex(kj.index); P = kap[kap >= 1e10].index.intersection(k.index)
    r = R.loc[d - 59:d, P]; s = SP.loc[d - 59:d]; n = r.notna().sum(); b = r.apply(lambda c: c.cov(s)) / s.var(); return k[P[(n >= 24) & (b < 2)]].sort_values(ascending=False)
MM = pd.period_range('2012-02', '2026-11', freq='M'); SG = {m: sygnal(m - 1) for m in [*MM, MM[-1] + 1] if (m - 1).year in KJ and m - 1 >= pd.Period('2012-01', 'M') and m - 1 in A.index}
def test(sig, N=10, K=3, bez=(), koszt=.001, zapis=None):
    w, o = {}, []
    for m in MM:
        s = sig(m); s = s[~s.index.isin(bez)]; top = set(s.index[:K * N]); st = dict(w); w = {t: 1 for t in w if t in top}
        for t in s.index:
            if len(w) >= N: break
            w.setdefault(t, 1)
        w = {t: 1 / N for t in w}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); r = R.loc[m].reindex(list(w)).fillna(0); g = sum(a * r[t] for t, a in w.items())
        if zapis is not None: zapis += [(m, t, w[t] * r[t], r[t]) for t in w]
        o.append(g - koszt * ob); w = {t: a * (1 + r[t]) / (1 + g) for t, a in w.items()}
    return np.array(o)
cagr = lambda x: 100 * (np.prod(1 + x) ** (12 / len(x)) - 1); dd = lambda x: 100 * ((v := np.r_[1, np.cumprod(1 + x)]) / np.maximum.accumulate(v) - 1).min(); op = lambda n, x: print(f'{n:46s} {cagr(x):6.1f} / {dd(x):4.0f}  Sharpe {x.mean() / x.std() * 12 ** .5:.2f}  połowy {cagr(x[:89]):.1f} / {cagr(x[89:]):.1f}', flush=True)
if __name__ == '__main__':
    s = SP.loc[MM].values; op('SPY', s); op('cała pula po równo', np.array([R.loc[m].reindex(SG[m].index).fillna(0).mean() for m in MM])); Z = []; G = test(lambda m: SG[m], zapis=Z); op('10 spółek, linia 7 mies.', G)
    for N in (5, 20, 30, 50): op(f'{N} spółek', test(lambda m: SG[m], N))
    op('opóźnienie o miesiąc', test(lambda m: SG.get(m - 1, SG[m]))); op('PODGLĄD o miesiąc (musi być absurdalny)', test(lambda m: SG[m + 1] if m + 1 in SG else SG[m])); op('odwrócony ranking', test(lambda m: SG[m][::-1])); op('koszt 0,5 %', test(lambda m: SG[m], koszt=.005))
    L = []
    for z in range(30): rng = np.random.default_rng(z); P = {m: SG[m].sample(frac=1, random_state=rng.integers(1e9)) for m in MM}; L.append(cagr(test(lambda m: P[m], K=1)))
    print('30 losowych rankingów, 10/50/90 %:', np.quantile(L, [.1, .5, .9]).round(1), 'najlepszy', max(L).__round__(1)); Z = pd.DataFrame(Z, columns=['m', 't', 'wk', 'r']); w = Z.groupby('t').wk.sum().sort_values(ascending=False); print('spółek trzymanych', Z.t.nunique(), '; wkład, pp:', (100 * w.head(12)).round().to_dict())
    for k in (1, 3, 5, 10): op(f'bez {k} najlepszych', test(lambda m: SG[m], bez=set(w.index[:k])))
    print('największe miesięczne zwroty', [(str(a.m), a.t, round(100 * a.r)) for a in Z.nlargest(8, 'r').itertuples()], 'najgorsze', [(str(a.m), a.t, round(100 * a.r)) for a in Z.nsmallest(5, 'r').itertuples()])
    T = pd.read_parquet('tygodniowe178.parquet'); T['m'] = (T.data - pd.Timedelta(days=2)).dt.to_period('M'); y = T.drop_duplicates(['t', 'm'], keep='last').pivot(index='m', columns='t', values='adj').pct_change(fill_method=None); Z['y'] = [y.at[a.m, a.t] if a.t in y and a.m in y.index else np.nan for a in Z.itertuples()]; q = Z.dropna(); print('EODHD wobec Yahoo:', len(q), 'z', len(Z), 'miesięcy, korelacja', round(q.r.corr(q.y), 3), ', średni zwrot', round(100 * q.r.mean(), 2), 'i', round(100 * q.y.mean(), 2), '%, spółki wycofane później w portfelu', int((OST[Z.t.unique()] < pd.Period('2026-09', 'M')).sum()))
    rng = np.random.default_rng(1); n = len(G); b = [np.concatenate([(np.arange(12) + z) % n for z in rng.integers(0, n, n // 12 + 1)])[:n] for _ in range(4000)]; print('przedział 90 % (bootstrap): zysk', np.quantile([cagr(G[i]) for i in b], [.05, .5, .95]).round(1), 'nadwyżka nad SPY', np.quantile([cagr(G[i]) - cagr(s[i]) for i in b], [.05, .5, .95]).round(1)); print('rok po roku', {y_: round(100 * (np.prod(1 + G[[m.year == y_ for m in MM]]) - 1)) for y_ in range(2012, 2027)})
