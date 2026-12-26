"""Etap 175: ROIC, dług, marże z ostatnich 12 miesięcy na koniec każdego miesiąca (PIT) -> cechy175.parquet."""
import numpy as np, pandas as pd, multiprocessing as mp, warnings; warnings.filterwarnings('ignore')
import d102_sec_wszystko as Q
X = pd.read_parquet('uniwersum174.parquet'); d = pd.read_parquet('sec_kwartalne175.parquet'); BIL = {'akt', 'eq', 'cash', 'inw', 'dlt', 'dkr'}; DN = pd.Timedelta(days=1)
by = {c: g for c, g in d.groupby('cik')}; ZAD = [(t, c, sorted(g.rok)) for (t, c), g in X.groupby(['t', 'cik'])]
def ltm(g, e0):   # g: k jeden, kolumny s, e (dni), val, pr – wiersze unikalne (s, e)
    n = g[:, 1] - g[:, 0]; E = np.abs(g[:, 1] - e0) <= 10; a = g[E & (n >= 340) & (n <= 390)]
    if len(a): return a[0, 2]
    y = g[E & (n < 340)]
    for r in y[np.argsort(-(y[:, 1] - y[:, 0]))]:
        L = r[1] - r[0]; f = g[(np.abs(g[:, 1] - r[0]) <= 10) & (n >= 340) & (n <= 390)]; p = g[(np.abs(g[:, 1] - r[1] + 365) <= 12) & (np.abs(n - L) <= 12)]
        if len(f) and len(p): return f[0, 2] + r[2] - p[0, 2]
    s, e = 0., e0   # 4 osobne kwartały
    for _ in range(4):
        q = g[(np.abs(g[:, 1] - e) <= 10) & (n >= 75) & (n <= 105)]
        if not len(q): return np.nan
        s += q[0, 2]; e = q[0, 0]
    return s
def licz(z):
    t, cik, lata = z; cs = Q.DOD.get(t) or [int(cik)]; G = [by[c] for c in cs if c in by]
    if not G: return []
    g = pd.concat(G); B = pd.Timestamp('2000-01-01'); tab = {}
    g = pd.DataFrame(dict(k=g.k.values, pr=g.pr.values, s=((g.start - B) / DN).values, e=((g.end - B) / DN).values, v=g.val.values, f=((g.filed - B) / DN).values)); out = []; ost = None; w = None
    for y in lata:
        for m in range(1, 13):
            D = pd.Period(f'{y}-{m:02d}', 'M'); dn = (D.to_timestamp(how='end').normalize() - B) / DN; h = g[g.f <= dn]
            if len(h) == 0: continue
            if len(h) != ost:
                ost = len(h); h = h[h.e > dn - 1000].sort_values(['pr', 'f'], ascending=[True, False]).drop_duplicates(['k', 's', 'e']); K = {k: x[['s', 'e', 'v', 'pr']].values for k, x in h.groupby('k')}; w = None
                if 'akt' in K and 'ni' in K:
                    e0 = K['ni'][:, 1].max(); F = {k: ltm(K[k][K[k][:, 0] == K[k][:, 0]], e0) if k in K else np.nan for k in ('rev', 'ebit', 'ni', 'ocf', 'capex', 'pod', 'przed', 'int')}
                    def b(k, stare=10):
                        if k not in K: return np.nan
                        x = K[k][(K[k][:, 1] >= e0 - stare) & (K[k][:, 1] <= e0 + 10)]; return x[np.lexsort((x[:, 3], -x[:, 1]))][0, 2] if len(x) else np.nan
                    akt, eq, ca, iw, dl, dk = b('akt'), b('eq'), b('cash'), b('inw'), b('dlt', 375), b('dkr', 100); dlug = np.nansum([dl, dk]); 
                    if dlug == 0 and F['int'] > .003 * akt: dlug = np.nan
                    p = F['pod'] / F['przed'] if F['przed'] > 0 and F['pod'] == F['pod'] else .21; p = min(max(p, 0), .35); inv = eq + dlug - np.nansum([ca, iw]); div = lambda a, c: a / c if c > 0 else np.nan
                    w = dict(e0=e0, roic=div(F['ebit'] * (1 - p), inv), dlug_akt=div(dlug, akt), de=dlug / eq if eq > 0 else (99. if eq <= 0 else np.nan), m_op=div(F['ebit'], F['rev']), m_net=div(F['ni'], F['rev']), m_fcf=div(F['ocf'] - (F['capex']), F['rev']))
            if w and dn - w['e0'] <= 480: out.append(dict(rok=y, m=m, t=t, wiek=dn - w['e0'], **w))
    return out
if __name__ == '__main__':
    with mp.Pool() as p: r = [x for l in p.imap_unordered(licz, ZAD, 8) for x in l]
    c = pd.DataFrame(r).drop(columns='e0'); c.to_parquet('cechy175.parquet', index=False); print(len(c)); a = c[c.m == 1].groupby('rok').count(); print(a.T.to_string())
    print(c[c.m == 5].groupby('rok').wiek.median().to_dict())
    o = pd.read_parquet('cechy174.parquet'); z = c[c.m == 1].merge(o, on=['rok', 't'], suffixes=('', '_r')); print('korelacja rang z roczną: roic', z.roic.corr(z.roic_r, method='spearman'), 'marża', z.m_op.corr(z.marza_oper, method='spearman'), 'dług', z.dlug_akt.corr(z.dlug_aktywa, method='spearman'))
    print(c[(c.t.isin(['AAPL', 'NVDA', 'MSFT'])) & (c.rok == 2024) & c.m.isin([2, 5, 8, 11])].round(3).to_string())
