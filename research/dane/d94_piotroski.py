"""Etap 170: top 10 wg F-score Piotroskiego (PIT) vs CEM10, koszyk, SPY. Protokół: etap 170."""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import d86_sp500_kontrolna as d
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[(U.r2 <= 500) & (U.rok >= 2012)]
ciks = set(U.cik)
S = pd.read_parquet('sec_pelne.parquet'); S = S[S.cik.isin(ciks) & S.form.isin(['10-K', '10-K/A', '10-KT'])]
F = pd.read_parquet('fundamenty.parquet'); F = F[F.cik.isin(ciks) & F.k.isin(['gp', 'koszt'])]; F['start'] = None
S = pd.concat([S[['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']], F[['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']]])
O = pd.read_parquet('sec_ocf_cont.parquet'); O = O[O.cik.isin(ciks)].assign(k='ocf', tag='NetCashProvidedByUsedInOperatingActivitiesContinuingOperations')   # luka: patrz d95
S = pd.concat([S, O[['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']]])
for c in ('start', 'end', 'filed'): S[c] = pd.to_datetime(S[c], errors='coerce')
dl = (S.end - S.start).dt.days; FLOW = {'ni', 'ocf', 'rev'}
S = S[~S.k.isin(FLOW) | dl.between(340, 390)]
TAGS = dict(ni=['NetIncomeLoss', 'ProfitLoss'], rev=['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet'],
            ocf=['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
            dlt=['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], koszt=['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
pr = {(k, t): i for k, l in TAGS.items() for i, t in enumerate(l)}; S['pr'] = [pr.get(x, 0) for x in zip(S.k, S.tag)]
byc = {c: g.sort_values(['filed']) for c, g in S.groupby('cik')}
AK = pd.read_parquet('akcje_sec.parquet'); AK = AK[AK.zrodlo == 'dei']; AK['end'] = pd.to_datetime(AK.end); AKD = {c: g.sort_values('end') for c, g in AK.groupby('cik')}
SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: g for t, g in SP.groupby('t')}
def shares(c, t, end, D):
    a = AKD.get(c)
    if a is None: return np.nan
    a = a[a.end <= D]
    if not len(a): return np.nan
    diff = (a.end - (end + pd.Timedelta(days=60))).abs()
    if diff.min().days > 150: return np.nan
    r = a.loc[[diff.idxmin()]].iloc[0]; v = r.val; s = SPL.get(t)
    if s is not None: v *= np.prod(s[(s.data > r.end) & (s.data <= D)].mnoznik.values)
    return v
def fscore(c, t, D):
    g = byc.get(c)
    if g is None: return np.nan, 0
    g = g[g.filed <= D]
    if not len(g): return np.nan, 0
    V = {}
    for k, gk in g.groupby('k'):
        last = gk.drop_duplicates(['end', 'pr'], keep='last').sort_values(['end', 'pr']).drop_duplicates('end', keep='first'); V[k] = last.set_index('end').val
    if 'akt' not in V or 'ni' not in V: return np.nan, 0
    ends = V['ni'].index[(V['ni'].index <= D)]
    if not len(ends) or (D - ends.max()).days > 480: return np.nan, 0
    e0 = ends.max()
    def at(k, back):
        s = V.get(k)
        if s is None: return np.nan
        tgt = e0 - pd.DateOffset(years=back); diff = np.abs((s.index - tgt).days)
        return float(s.iloc[diff.argmin()]) if diff.min() <= 20 else np.nan
    A0, A1, A2 = at('akt', 0), at('akt', 1), at('akt', 2); ni0, ni1 = at('ni', 0), at('ni', 1); cf = at('ocf', 0); rv0, rv1 = at('rev', 0), at('rev', 1)
    gm = lambda b, rv: (at('gp', b) if np.isfinite(at('gp', b)) else rv - at('koszt', b)) / rv if rv and rv > 0 else np.nan
    g0, g1 = gm(0, rv0), gm(1, rv1); l0, l1 = at('dlt', 0), at('dlt', 1); l0 = 0 if np.isnan(l0) else l0; l1 = 0 if np.isnan(l1) else l1
    cr = lambda b: at('ao', b) / at('zkr', b) if at('zkr', b) else np.nan
    s0, s1 = shares(c, t, e0, D), shares(c, t, e0 - pd.DateOffset(years=1), D)
    T = [(ni0 / A1 > 0, [ni0, A1]), (cf > 0, [cf]), (ni0 / A1 > ni1 / A2, [ni0, ni1, A1, A2]), (cf > ni0, [cf, ni0]), (l0 / A0 <= l1 / A1 + 1e-9, [A0, A1]),
         (cr(0) > cr(1), [cr(0), cr(1)]), (s0 <= s1 * 1.005, [s0, s1]), (g0 > g1, [g0, g1]), (rv0 / A1 > rv1 / A2, [rv0, rv1, A1, A2])]
    ok = [all(np.isfinite(x) for x in need) for _, need in T]
    n = sum(ok); return (sum(bool(v) for (v, _), o in zip(T, ok) if o) if n >= 8 else np.nan), n
rows = []
for r in U.itertuples():
    D = pd.Timestamp(r.rok, 1, 31); f, n = fscore(r.cik, r.t, D); rows.append((r.rok, r.t, r.cik, r.kap, r.r2, f, n))
FS = pd.DataFrame(rows, columns=['rok', 't', 'cik', 'kap', 'r2', 'F', 'n']); FS.to_parquet('piotroski.parquet', index=False)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0); A = A.where(~(A.pct_change() > 4))
A = A.loc[A.index >= pd.Period('2010-01', 'M'), [t for t in sorted(set(FS.t)) if t in A.columns and '-' not in t and '_old' not in t]]
FS = FS[FS.t.isin(A.columns)]; FS = FS[[pd.notna(A.at[pd.Period(f'{y}-01', 'M'), t]) if pd.Period(f'{y}-01', 'M') in A.index else False for y, t in zip(FS.rok, FS.t)]]
print('pokrycie F (top 500), rocznie:', FS.groupby('rok').F.apply(lambda x: f'{x.notna().sum()}/{len(x)}').to_dict())
print('rozkład F:', FS.F.value_counts().sort_index().to_dict())
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); SPY = sp.set_index(sp.Date.dt.to_period('M')).SPY.reindex(A.index)
months = [m for m in A.index if pd.Period('2012-02', 'M') <= m <= pd.Period('2026-11', 'M') and pd.notna(SPY.get(m))]
R = A.pct_change(fill_method=None)
def portf(pick, cost=0.001):
    out = []; w = pd.Series(dtype=float); cur = None
    for m in months:
        y = m.year if m.month >= 2 else m.year - 1
        c = 0.0
        if y != cur:
            cur = y; l = pick(y); new = pd.Series(1.0 / len(l), index=l) if len(l) else pd.Series(dtype=float); ix = w.index.union(new.index)
            c = cost * float((new.reindex(ix).fillna(0) - w.reindex(ix).fillna(0)).abs().sum()); w = new
        r = R.loc[m, w.index].fillna(0); ret = float((w * r).sum()); out.append(ret - c)
        if len(w): w = w * (1 + r) / (1 + ret)
    return pd.Series(out, index=months)
def top(uni, N=10, asc=False):
    def f(y):
        g = FS[(FS.rok == y) & (FS.r2 <= uni) & FS.F.notna()].sort_values(['F', 'kap'], ascending=[asc, False]); return list(g.t[:N])
    return f
pick = lambda uni, lo: (lambda y: list(FS[(FS.rok == y) & (FS.r2 <= uni) & (FS.F >= lo)].t))
C = {}
for u in (100, 500):
    C[f'F-score top 10 (z {u})'] = portf(top(u)); C[f'F ≥ 8 wszystkie (z {u})'] = portf(pick(u, 8)); C[f'F-score 10 najniższych (z {u})'] = portf(top(u, asc=True))
    C[f'Koszyk top {u} (równe wagi)'] = portf(lambda y, u=u: list(FS[(FS.rok == y) & (FS.r2 <= u)].t))
L = {int(y): [t for t in g[g.r2 <= 100].t if t in A.columns] for y, g in U.groupby('rok')}
Aspy = A.copy(); Aspy['SPY'] = SPY; d.A, d.tk, d.ix, d.IDX, d.R1 = Aspy, list(A.columns), Aspy.index, 'SPY', Aspy.pct_change()
C['CEM10 (z 100)'] = d.cem10(L, a=str(months[0]), b=str(months[-1])).reindex(months); C['SPY'] = SPY.pct_change().reindex(months)
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
T = []
for k, r in C.items():
    a, x, z = d.stat(r), d.stat(h1(r)), d.stat(h2(r)); T.append((k, a[0], a[1], a[2], x[0], z[0], x[2], z[2]))
T = pd.DataFrame(T, columns=['portfel', 'CAGR', 'DD', 'Sharpe', 'CAGR_12_18', 'CAGR_19_26', 'Sh_12_18', 'Sh_19_26']); print(T.round(2).to_string(index=False))
T.round(3).to_csv('/home/user/Momentum/research/wyniki/r220_piotroski.csv', index=False)
rng = np.random.default_rng(1)
for h in (12, 36):
    rows = {}
    for y in range(2012, 2027):
        a = pd.Period(f'{y}-01', 'M'); b = a + h
        if b > months[-1]: continue
        g = FS[(FS.rok == y) & FS.F.notna()]; last = A.loc[a:b, g.t].ffill().iloc[-1]; ret = (last / A.loc[a, g.t] - 1) * 100
        hi = ret[(g.F >= 7).values]; lo = ret[(g.F < 7).values]; rows[y] = (hi.median() - lo.median(), np.corrcoef(g.F.rank(), ret.rank())[0, 1], len(hi))
    X = pd.DataFrame(rows, index=['nadw', 'ic', 'n']).T; bs = [X.nadw.sample(len(X), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(5000)]
    print(f'grupa F≥7 vs reszta, {h} m: {X.nadw.mean():+.1f} pp [{np.percentile(bs, 2.5):+.1f}; {np.percentile(bs, 97.5):+.1f}], IC {X.ic.mean():+.3f}, n F≥7 śr. {X.n.mean():.0f}, lata {len(X)}, I poł. {X[X.index <= 2018].nadw.mean():+.1f}, II {X[X.index >= 2019].nadw.mean():+.1f}')
for u in (100, 500):
    print(u, 'wybór 2026:', top(u)(2026), list(FS[(FS.rok == 2026) & FS.t.isin(top(u)(2026))].F))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
for k, kw in [('CEM10 (z 100)', dict(color='tab:red')), ('F-score top 10 (z 100)', dict(color='tab:blue', lw=2)), ('F-score top 10 (z 500)', dict(color='tab:green', lw=2)), ('Koszyk top 100 (równe wagi)', dict(color='k', ls='--')), ('SPY', dict(color='gray', lw=2))]:
    r = C[k].fillna(0); e = (1 + r).cumprod(); x = e.index.to_timestamp(); ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=8); ax[0].set_title('F-score Piotroskiego top 10 vs CEM10, koszyk i SPY (II 2012 – XI 2026)'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3); plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r220_piotroski.png', dpi=110)
