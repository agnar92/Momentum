"""Etap 171: Conservative Formula, G-score, gross profitability — top 10 vs CEM10, koszyk, SPY. Protokół: etap 171."""
import sys; sys.path.insert(0, '.')
src = open('d94_piotroski.py').read(); exec(src[:src.index('rows = []')])
X = pd.read_parquet('sec_rd_adv.parquet'); K = F = None
F = pd.read_parquet('fundamenty.parquet'); F = F[F.cik.isin(ciks) & (F.k == 'capex')].assign(start=None)
E = pd.concat([X[['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']], F[['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']]])
for c in ('start', 'end', 'filed'): E[c] = pd.to_datetime(E[c], errors='coerce')
TAGS.update(rd=['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'], adv=['AdvertisingExpense', 'MarketingAndAdvertisingExpense'], capex=['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'])
pr = {(k, t): i for k, l in TAGS.items() for i, t in enumerate(l)}; E['pr'] = [pr.get(x, 0) for x in zip(E.k, E.tag)]
S = pd.concat([S, E]); byc = {c: g.sort_values('filed') for c, g in S.groupby('cik')}
def roczne(c, D):
    g = byc.get(c)
    if g is None: return None
    g = g[g.filed <= D]; V = {}
    for k, gk in g.groupby('k'):
        last = gk.drop_duplicates(['end', 'pr'], keep='last').sort_values(['end', 'pr']).drop_duplicates('end', keep='first'); V[k] = last.set_index('end').val
    if 'akt' not in V or 'ni' not in V: return None
    e = V['ni'].index[V['ni'].index <= D]
    if not len(e) or (D - e.max()).days > 480: return None
    return V, e.max()
def at(V, e0, k, back):
    s = V.get(k)
    if s is None: return np.nan
    diff = np.abs((s.index - (e0 - pd.DateOffset(years=back))).days)
    return float(s.iloc[diff.argmin()]) if len(diff) and diff.min() <= 20 else np.nan
sic = U.drop_duplicates(['rok', 'cik']).set_index(['rok', 'cik']).sic
import os
if os.path.exists('/tmp/g171.parquet'): G = pd.read_parquet('/tmp/g171.parquet')
else:
    rows = []
    for r in U.itertuples():
        o = roczne(r.cik, pd.Timestamp(r.rok, 1, 31)); w = dict(rok=r.rok, t=r.t, cik=r.cik, kap=r.kap, r2=r.r2, br=str(r.sic)[:2])
        if o:
            V, e0 = o; a0, a1 = at(V, e0, 'akt', 0), at(V, e0, 'akt', 1); avg = (a0 + a1) / 2; ni, cfo = at(V, e0, 'ni', 0), at(V, e0, 'ocf', 0)
            rv = at(V, e0, 'rev', 0); gp = at(V, e0, 'gp', 0); gp = gp if np.isfinite(gp) else rv - at(V, e0, 'koszt', 0)
            if a0 > 0: w['gpa'] = gp / a0
            roas = [at(V, e0, 'ni', i) / at(V, e0, 'akt', i + 1) for i in range(5)]; gs = [at(V, e0, 'rev', i) / at(V, e0, 'rev', i + 1) - 1 if at(V, e0, 'rev', i + 1) > 0 else np.nan for i in range(5)]
            roas = [x for x in roas if np.isfinite(x)]; gs = [x for x in gs if np.isfinite(x)]
            z = lambda k: (lambda v: v / a1 if np.isfinite(v) else 0.0)(at(V, e0, k, 0))
            if avg > 0 and a1 > 0 and np.isfinite(ni) and np.isfinite(cfo) and len(roas) >= 3 and len(gs) >= 3:
                w.update(roa=ni / avg, cfroa=cfo / avg, accr=float(cfo > ni), vroa=np.var(roas, ddof=1), vg=np.var(gs, ddof=1), rd=z('rd'), capex=z('capex'), adv=z('adv'))
        rows.append(w)
    G = pd.DataFrame(rows)
    G.to_parquet('/tmp/g171.parquet'); print('G policzone', len(G), flush=True)
def gsc(g):
    g = g[g.roa.notna()].copy(); uni = {}
    for k in ('roa', 'cfroa', 'vroa', 'vg', 'rd', 'capex', 'adv'):
        med = g.groupby('br')[k].transform('median'); n = g.groupby('br')[k].transform('size'); uni[k] = med.where(n >= 5, g[k].median())
    g['G'] = (g.roa > uni['roa']).astype(int) + (g.cfroa > uni['cfroa']) + g.accr + (g.vroa < uni['vroa']) + (g.vg < uni['vg']) + (g.rd > uni['rd']) + (g.capex > uni['capex']) + (g.adv > uni['adv'])
    return g
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
def piv(c): return P.pivot(index='ym', columns='t', values=c)
A = piv('adj'); A = A.where(A > 0); A = A.where(~(A.pct_change() > 4)); CL = piv('close')
tk = [t for t in sorted(set(G.t)) if t in A.columns and '-' not in t and '_old' not in t]; A = A.loc[A.index >= pd.Period('2008-01', 'M'), tk]; CL = CL.loc[A.index, tk]
G = G[G.t.isin(tk)]; G = G[[pd.notna(A.at[pd.Period(f'{y}-01', 'M'), t]) for y, t in zip(G.rok, G.t)]]
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); SPY = sp.set_index(sp.Date.dt.to_period('M')).SPY.reindex(A.index)
months = [m for m in A.index if pd.Period('2012-02', 'M') <= m <= pd.Period('2026-11', 'M') and pd.notna(SPY.get(m))]
R = A.pct_change(fill_method=None); V36 = R.rolling(36, min_periods=24).std(); M121 = A.shift(1) / A.shift(12) - 1
DV = pd.read_parquet('dywidendy.parquet'); DV['data'] = pd.to_datetime(DV.data); DVD = {t: g for t, g in DV[DV.wartosc > 0].groupby('t')}
def dy(t, m):
    D = m.to_timestamp('M'); g = DVD.get(t); price = CL.at[m, t]
    if g is None or not price > 0: return 0.0
    g = g[(g.data <= D) & (g.data > D - pd.DateOffset(years=1))]; s = SPL.get(t); tot = 0.0
    for d_, v in zip(g.data, g.wartosc): tot += v / (np.prod(s[(s.data > d_) & (s.data <= D)].mnoznik.values) if s is not None else 1.0)
    y = tot / price; return y if y < 0.3 else 0.0
CFP = {}; npy_brak = []
def cf_pick(uni, N, m):
    if (uni, N, m) in CFP: return CFP[(uni, N, m)]
    y = m.year if m.month >= 1 else m.year - 1; D = m.to_timestamp('M')
    g = G[(G.rok == y) & (G.r2 <= uni)].copy(); g['vol'] = V36.loc[m, g.t].values; g['mom'] = M121.loc[m, g.t].values; g = g[g.vol.notna() & g.mom.notna() & A.loc[m, g.t].notna().values]
    g = g[g.vol <= g.vol.median()]
    npy = []
    for r in g.itertuples():
        s0 = shares(r.cik, r.t, D - pd.DateOffset(months=3), D); s2 = shares(r.cik, r.t, D - pd.DateOffset(months=27), D)
        chg = -(s0 / s2 - 1) / 2 if np.isfinite(s0) and np.isfinite(s2) and s2 > 0 and 0.5 < s0 / s2 < 2 else 0.0
        npy_brak.append(not (np.isfinite(s0) and np.isfinite(s2))); npy.append(dy(r.t, m) + chg)
    g['npy'] = npy; g['sc'] = g.npy.rank(ascending=False) + g['mom'].rank(ascending=False)
    CFP[(uni, N, m)] = list(g.sort_values(['sc', 'kap'], ascending=[True, False]).t[:N]); return CFP[(uni, N, m)]
def portf(pick, cost=0.001):   # pick(miesiąc sygnału) -> lista albo None (bez zmian)
    out = []; w = pd.Series(dtype=float)
    for m in months:
        l = pick(m - 1); c = 0.0
        if l is not None:
            new = pd.Series(1.0 / len(l), index=l) if len(l) else pd.Series(dtype=float); ix = w.index.union(new.index); c = cost * float((new.reindex(ix).fillna(0) - w.reindex(ix).fillna(0)).abs().sum()); w = new
        r = R.loc[m, w.index].fillna(0); ret = float((w * r).sum()); out.append(ret - c)
        if len(w): w = w * (1 + r) / (1 + ret)
    return pd.Series(out, index=months)
roczny = lambda f: (lambda s: f(s.year) if s.month == 1 else None)
def top_col(uni, N, col):
    def f(y):
        g = G[(G.rok == y) & (G.r2 <= uni)]
        if col == 'G': g = gsc(g)
        g = g[g[col].notna()].sort_values([col, 'kap'], ascending=[False, False]); return list(g.t[:N])
    return f
C = {}
for u in (100, 500):
    for N in (10, 50):
        if N == 50 and u == 100: continue
        C[f'Conservative Formula top {N} (z {u})'] = portf(lambda s, u=u, N=N: cf_pick(u, N, s) if s.month in (1, 4, 7, 10) else None)
        C[f'G-score top {N} (z {u})'] = portf(roczny(top_col(u, N, 'G'))); C[f'Gross profitability top {N} (z {u})'] = portf(roczny(top_col(u, N, 'gpa')))
    C[f'Koszyk top {u}'] = portf(roczny(lambda y, u=u: list(G[(G.rok == y) & (G.r2 <= u)].t)))
L = {int(y): [t for t in g[g.r2 <= 100].t if t in A.columns] for y, g in U.groupby('rok')}
Aspy = A.copy(); Aspy['SPY'] = SPY; d.A, d.tk, d.ix, d.IDX, d.R1 = Aspy, list(A.columns), Aspy.index, 'SPY', Aspy.pct_change()
C['CEM10 (z 100)'] = d.cem10(L, a=str(months[0]), b=str(months[-1])).reindex(months); C['SPY'] = SPY.pct_change().reindex(months)
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
T = []
for k, r in C.items():
    a, x, z = d.stat(r), d.stat(h1(r)), d.stat(h2(r)); T.append((k, a[0], a[1], a[2], x[0], z[0], x[2], z[2]))
T = pd.DataFrame(T, columns=['portfel', 'CAGR', 'DD', 'Sharpe', 'CAGR_12_18', 'CAGR_19_26', 'Sh_12_18', 'Sh_19_26'])
s = T.set_index('portfel').loc['SPY']; T['bije_SPY'] = (T.CAGR_12_18 > s.CAGR_12_18) & (T.CAGR_19_26 > s.CAGR_19_26) & (T.Sh_12_18 > s.Sh_12_18) & (T.Sh_19_26 > s.Sh_19_26)
print(T.round(2).to_string(index=False)); T.round(3).to_csv('/home/user/Momentum/research/wyniki/r221_scores.csv', index=False)
for y in (2012, 2016, 2021, 2026):
    g = G[(G.rok == y)]; print(y, 'n', len(g), 'G', int(g.roa.notna().sum()), 'GP/A', int(g.gpa.notna().sum()), 'rd>0', int((g.rd > 0).sum()), 'adv>0', int((g.adv > 0).sum()), 'capex>0', int((g.capex > 0).sum()))
print('brak liczby akcji w NPY: %.0f %%' % (100 * np.mean(npy_brak)))
for u in (100, 500):
    print(u, 'CF (ostatni, X 2026):', cf_pick(u, 10, pd.Period('2026-10', 'M'))); print(u, 'G 2026:', top_col(u, 10, 'G')(2026)); print(u, 'GP/A 2026:', top_col(u, 10, 'gpa')(2026))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
for k, kw in [('Conservative Formula top 10 (z 500)', dict(color='tab:blue', lw=2)), ('G-score top 10 (z 500)', dict(color='tab:green', lw=2)), ('Gross profitability top 10 (z 500)', dict(color='tab:purple', lw=2)), ('CEM10 (z 100)', dict(color='tab:red')), ('Koszyk top 500', dict(color='k', ls='--')), ('SPY', dict(color='gray', lw=2.2))]:
    r = C[k].fillna(0); e = (1 + r).cumprod(); x = e.index.to_timestamp(); ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=8); ax[0].set_title('Top 10 wg trzech score’ów (z 500) vs CEM10, koszyk i SPY, II 2012 – XI 2026'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3); plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r221_scores.png', dpi=110)
