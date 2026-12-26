"""Etap 172: Conservative Formula razem z momentum i CEM10. Protokół: etap 172."""
import sys; sys.path.insert(0, '.')
src = open('d97_scores.py').read(); exec(src[:src.index('C = {}\nfor u in (100, 500):')])
AV = A.values; MOM6 = (A / A.shift(6) - 1).values; SMA = A.rolling(10).mean().values; OK = (SPY > SPY.rolling(12).mean()).values; col = {t: j for j, t in enumerate(A.columns)}
def cem(ms, pool, slots=10, cost=0.001, V=None):   # pool(miesiąc, indeks) -> kandydaci w kolejności zakupu (None = wg zwrotu 6 mies.)
    held = {}; cash = 1.0; out = []
    for m in ms:
        i = A.index.get_loc(m); p0 = cash + sum(held.values())
        for j in list(held):
            if np.isnan(AV[i, j]): cash += held.pop(j) * (1 - cost)
            else: held[j] *= AV[i, j] / AV[i - 1, j]
        out.append((cash + sum(held.values())) / p0 - 1)
        for j in list(held):
            if not (AV[i, j] > SMA[i, j]): cash += held.pop(j) * (1 - cost)
        free = slots - len(held)
        if free > 0 and OK[i]:
            names, ranked = pool(m, i); c = [col[t] for t in names]; cand = [j for j in c if j not in held and MOM6[i, j] > 0.30 and AV[i, j] > SMA[i, j]]
            if not ranked: cand.sort(key=lambda j: -MOM6[i, j])
            tot = cash + sum(held.values())
            for j in cand[:free]:
                amt = min(tot / slots, cash / (1 + cost))
                if amt <= 0: break
                cash -= amt * (1 + cost); held[j] = amt
    return pd.Series(out, index=ms)
def uni(u, y): return G[(G.rok == min(y, 2026)) & (G.r2 <= u)]
def pool_all(u): return lambda m, i: (list(uni(u, m.year).t), False)
def pool_low(u): 
    def f(m, i):
        g = uni(u, m.year); v = V36.loc[m, g.t]; v = v.dropna(); return list(v[v <= v.median()].index), False
    return f
def pool_cf(u):
    def f(m, i):
        g = uni(u, m.year).copy(); g['vol'] = V36.loc[m, g.t].values; g['mom'] = M121.loc[m, g.t].values; g = g[g.vol.notna() & g['mom'].notna() & A.loc[m, g.t].notna().values]; g = g[g.vol <= g.vol.median()]
        npy = []
        for r in g.itertuples():
            D = m.to_timestamp('M'); s0 = shares(r.cik, r.t, D - pd.DateOffset(months=3), D); s2 = shares(r.cik, r.t, D - pd.DateOffset(months=27), D)
            chg = -(s0 / s2 - 1) / 2 if np.isfinite(s0) and np.isfinite(s2) and s2 > 0 and 0.5 < s0 / s2 < 2 else 0.0; npy.append(dy(r.t, m) + chg)
        g['npy'] = npy; g['sc'] = g.npy.rank(ascending=False) + g['mom'].rank(ascending=False); return list(g.sort_values(['sc', 'kap'], ascending=[True, False]).t), True
    return f
def cf_chron(u, cost=0.001):
    out = []; w = pd.Series(dtype=float); base = []
    for m in months:
        s = m - 1; i = A.index.get_loc(s)
        if s.month in (1, 4, 7, 10) or not base: base = cf_pick(u, 10, s)
        new = pd.Series({t: 0.1 for t in base if OK[i] and AV[i, col[t]] > SMA[i, col[t]]}, dtype=float)
        ix_ = w.index.union(new.index); c = cost * float((new.reindex(ix_).fillna(0) - w.reindex(ix_).fillna(0)).abs().sum()); w = new
        r = R.loc[m, w.index].fillna(0); ret = float((w * r).sum()); out.append(ret - c)
        if len(w): w = w * (1 + r) / (1 + ret)
    return pd.Series(out, index=months)
C = {}; C['SPY'] = SPY.pct_change().reindex(months)
for u in (100, 500):
    cf = portf(lambda s, u=u: cf_pick(u, 10, s) if s.month in (1, 4, 7, 10) else None); c10 = cem(months, pool_all(u))
    C[f'CF top 10 (z {u})'] = cf; C[f'CEM10 (z {u})'] = c10
    for a in (0.5, 0.25, 0.75): C[f'A: {int(a*100)} % CF + {int((1-a)*100)} % CEM10 (z {u})'] = a * cf + (1 - a) * c10
    C[f'B: CEM10 na spokojnej połowie (z {u})'] = cem(months, pool_low(u))
    C[f'C: CEM10 z rankingiem CF (z {u})'] = cem(months, pool_cf(u))
    C[f'D: CF z ochroną CEM10 (z {u})'] = cf_chron(u)
    print(u, 'korelacja CF–CEM10:', round(float(cf.corr(c10)), 2), flush=True)
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
T = []
for k, r in C.items():
    a, x, z = d.stat(r), d.stat(h1(r)), d.stat(h2(r)); yr = (1 + r).groupby([m.year for m in r.index]).prod() - 1; T.append((k, a[0], a[1], a[2], x[0], z[0], x[2], z[2], yr.min() * 100))
T = pd.DataFrame(T, columns=['portfel', 'CAGR', 'DD', 'Sharpe', 'CAGR_12_18', 'CAGR_19_26', 'Sh_12_18', 'Sh_19_26', 'najgorszy_rok'])
s = T.set_index('portfel').loc['SPY']; T['bije_SPY'] = (T.CAGR_12_18 > s.CAGR_12_18) & (T.CAGR_19_26 > s.CAGR_19_26) & (T.Sh_12_18 > s.Sh_12_18) & (T.Sh_19_26 > s.Sh_19_26)
pd.set_option('display.width', 250); print(T.round(2).to_string(index=False)); T.round(3).to_csv('/home/user/Momentum/research/wyniki/r222_cf_cem10.csv', index=False)
# kontrola 2007–11: CEM10 vs CEM10 na spokojnej połowie (lista wg obrotu)
Aall = piv('adj'); Aall = Aall.where(Aall > 0); Aall = Aall.where(~(Aall.pct_change() > 4)); good = [t for t in Aall.columns if '-' not in t and '_old' not in t]
DVv = (Aall[good] * piv('vol')[good]).rolling(12).mean(); CLa = piv('close'); Lc = {}
for y in range(2007, 2012):
    p = pd.Period(f'{y - 1}-12', 'M'); r = DVv.loc[p].dropna(); r = r[CLa.loc[p, r.index] >= 10].sort_values(ascending=False); Lc[y] = list(r.index[:100])
cols = sorted(set(sum(Lc.values(), []))); A = Aall.loc[Aall.index >= pd.Period('2006-01', 'M'), cols]; AV = A.values; MOM6 = (A / A.shift(6) - 1).values; SMA = A.rolling(10).mean().values
spc = sp.set_index(sp.Date.dt.to_period('M')).SPY.reindex(A.index); OK = (spc > spc.rolling(12).mean()).values; col = {t: j for j, t in enumerate(cols)}; Vc = A.pct_change(fill_method=None).rolling(36, min_periods=12).std()
ms = [m for m in A.index if pd.Period('2007-01', 'M') <= m <= pd.Period('2011-12', 'M')]
def low(m, i):
    y = min(max(m.year, 2007), 2011); v = Vc.loc[m, Lc[y]].dropna(); return list(v[v <= v.median()].index), False
for nm, pool in (('CEM10', lambda m, i: (Lc[min(max(m.year, 2007), 2011)], False)), ('B: CEM10 na spokojnej połowie', low)):
    r = cem(ms, pool); print('KONTROLA 2007-11', nm, [round(float(x), 2) for x in d.stat(r)])
print('KONTROLA 2007-11 SPY', [round(float(x), 2) for x in d.stat(spc.pct_change().reindex(ms))])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
for k, kw in [('CEM10 (z 100)', dict(color='tab:red')), ('CF top 10 (z 100)', dict(color='tab:blue')), ('A: 50 % CF + 50 % CEM10 (z 100)', dict(color='tab:green', lw=2.4)), ('B: CEM10 na spokojnej połowie (z 100)', dict(color='tab:orange')), ('SPY', dict(color='gray', lw=2.2))]:
    r = C[k].fillna(0); e = (1 + r).cumprod(); x = e.index.to_timestamp(); ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=8); ax[0].set_title('Conservative Formula razem z CEM10 (100 największych), II 2012 – XI 2026'); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3); plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r222_cf_cem10.png', dpi=110)
