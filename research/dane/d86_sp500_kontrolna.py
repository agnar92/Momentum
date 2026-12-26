"""Etap 166: Keltner / Supertrend / CEM10 na próbie kontrolnej S&P 500 1996-2011 (ustawienia stałe). Protokół: etap 166."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
O = pd.read_parquet('ohlc_sp500_30.parquet'); O['ym'] = pd.PeriodIndex(O.ym, freq='M'); O = O.drop_duplicates(['t', 'ym'], keep='last')
cur = pd.read_csv('sp500_obecny.csv'); cur['dod'] = pd.to_datetime(cur['Date added'], errors='coerce'); dod = cur.set_index('t').dod
pv = lambda c: O.pivot(index='ym', columns='t', values=c)
C, H, L, A, V = pv('Close'), pv('High'), pv('Low'), pv('Adj Close'), pv('Volume')
f = (A / C); Hs, Ls, Cs = H * f, L * f, A   # świece skorygowane
IDX = '^GSPC'; tk = [t for t in A.columns if t != IDX]; ix = A.index
def ema(x, n): return x.ewm(span=n, adjust=False).mean()
def atr(h, l, c, n):
    pc = c.shift(1); tr = pd.concat([(h - l).stack(), (h - pc).abs().stack(), (l - pc).abs().stack()], axis=1).max(axis=1).unstack()
    return tr.reindex_like(c).ewm(alpha=1 / n, adjust=False).mean()
def latch(en, ex):
    s = np.zeros(en.shape, bool); cur_ = np.zeros(en.shape[1], bool); e, x = en.values, ex.values
    for i in range(len(e)): cur_ = np.where(e[i], True, np.where(x[i], False, cur_)); s[i] = cur_
    return pd.DataFrame(s, index=en.index, columns=en.columns)
def keltner(n, m):
    E = ema(Cs[tk], n); R = atr(Hs[tk], Ls[tk], Cs[tk], n)
    return latch(Cs[tk] > E + m * R, Cs[tk] < E), (Cs[tk] - E) / R
def supertrend(n, m):
    R = atr(Hs[tk], Ls[tk], Cs[tk], n); hl2 = (Hs[tk] + Ls[tk]) / 2; ub0, lb0 = (hl2 + m * R).values, (hl2 - m * R).values; c = Cs[tk].values
    ub, lb, up = ub0.copy(), lb0.copy(), np.zeros(c.shape, bool)
    for i in range(1, len(c)):
        ub[i] = np.where((ub0[i] < ub[i - 1]) | (c[i - 1] > ub[i - 1]), ub0[i], ub[i - 1]); lb[i] = np.where((lb0[i] > lb[i - 1]) | (c[i - 1] < lb[i - 1]), lb0[i], lb[i - 1])
        up[i] = np.where(c[i] > ub[i - 1], True, np.where(c[i] < lb[i - 1], False, up[i - 1]))
    E = ema(Cs[tk], n); return pd.DataFrame(up, index=ix, columns=tk), (Cs[tk] - E) / R
# listy: skład wg „Date added”, N największych wg obrotu dolarowego z grudnia poprzedniego roku
DV = (C[tk] * V[tk]).rolling(12).mean()
def listy(N):
    d = {}
    for y in range(1996, 2027):
        p = pd.Period(f'{y - 1}-12', 'M'); ok = [t for t in tk if (pd.isna(dod.get(t)) or dod.get(t) <= pd.Timestamp(f'{y}-01-01')) and not np.isnan(DV.loc[p, t])]
        if len(ok) >= 30: d[y] = list(DV.loc[p, ok].sort_values(ascending=False).index[:N])
    return d
R1 = A.pct_change()
def stat(r):
    e = (1 + r).cumprod(); y = len(r) / 12; return (e.iloc[-1] ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100, r.mean() / r.std() * 12 ** .5 if r.std() > 0 else np.nan
def sim(sig, st_, lists, K, cost=0.001, a='1996-01', b='2026-10'):
    months = [m for m in ix if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]; held = []; w = pd.Series(0.0, index=tk); out = []
    for m in months:
        i = ix.get_loc(m); d = ix[i - 1]; lst = lists.get(m.year)
        if lst is None: out.append(0.0); continue
        s = sig.loc[d]; on = [t for t in lst if s[t]]
        if K is None: new = on
        else:
            held = [t for t in held if s[t]]; free = [t for t in on if t not in held]; free.sort(key=lambda t: -st_.loc[d, t]); new = held + free[:K - len(held)]; held = new
        nw = pd.Series(0.0, index=tk)
        if new: nw[new] = 1.0 / (K if K else len(new))
        turn = (nw - w).abs().sum(); r = (nw * R1.loc[m, tk].fillna(0)).sum() - cost * turn
        w = nw * (1 + R1.loc[m, tk].fillna(0)); w = w / (1 + r) if (1 + r) != 0 else w; out.append(r)
    return pd.Series(out, index=months)
def basket(lists, a='1996-01', b='2026-10'):
    months = [m for m in ix if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]
    return pd.Series([R1.loc[m, lists[m.year]].mean() if m.year in lists else 0.0 for m in months], index=months)
def cem10(lists, slots=10, thr=0.30, cost=0.001, a='1996-01', b='2026-10'):
    Av = A[tk].values; mom = (A[tk] / A[tk].shift(6) - 1).values; sma = A[tk].rolling(10).mean().values; spx = A[IDX]; ok = (spx > spx.rolling(12).mean()).values
    months = [m for m in ix if pd.Period(a, 'M') <= m <= pd.Period(b, 'M')]; held = {}; cash = 1.0; out = []
    for m in months:
        i = ix.get_loc(m); p0 = cash + sum(held.values())
        for j in list(held):
            x0, x1 = Av[i - 1, j], Av[i, j]
            if np.isnan(x1): cash += held.pop(j) * (1 - cost)
            else: held[j] *= x1 / x0
        out.append((cash + sum(held.values())) / p0 - 1)
        for j in list(held):
            if not (Av[i, j] > sma[i, j]): cash += held.pop(j) * (1 - cost)
        free = slots - len(held)
        if free > 0 and ok[i] and m.year + (m.month == 12) in lists:
            c = [tk.index(t) for t in lists[m.year + (m.month == 12)]]; cand = [j for j in c if j not in held and mom[i, j] > thr and Av[i, j] > sma[i, j]]; cand.sort(key=lambda j: -mom[i, j]); tot = cash + sum(held.values())
            for j in cand[:free]:
                amt = min(tot / slots, cash / (1 + cost))
                if amt <= 0: break
                cash -= amt * (1 + cost); held[j] = amt
    return pd.Series(out, index=months)
def wiersz(nm, r, N):
    d = {'strategia': nm, 'N': N}
    for lab, a, b in (('1996-2011', 1996, 2011), ('1996-2003', 1996, 2003), ('2004-2011', 2004, 2011), ('2012-2026', 2012, 2026), ('1996-2026', 1996, 2026)):
        x = r[[a <= m.year <= b for m in r.index]]; c, dd, s = stat(x); d.update({f'CAGR {lab}': c, f'DD {lab}': dd, f'Sharpe {lab}': s})
        if lab == '1996-2011': d['najgorszy12m'] = ((1 + x).rolling(12).apply(np.prod, raw=True) - 1).min() * 100
    return d
if __name__ == '__main__':
    rows = []; curves = {}
    KS, KST = keltner(10, 1.5), supertrend(10, 3)
    for N in (100, 50):
        ls = listy(N); print(N, {y: len(v) for y, v in list(ls.items())[:3]}, flush=True)
        defs = [(f'Keltner(10;1,5) + siła trendu K10', KS, 10), ('Keltner(10;1,5) + siła trendu K20', KS, 20), ('Keltner(10;1,5) bez doboru (równo)', KS, None), ('Supertrend(10;3) + siła trendu K20', KST, 20), ('Supertrend(10;3) + siła trendu K10', KST, 10)]
        for nm, (sg, sr), K in defs:
            r = sim(sg, sr, ls, K); curves[(N, nm)] = r; rows.append(wiersz(nm, r, N))
        r = cem10(ls); curves[(N, 'CEM10')] = r; rows.append(wiersz('CEM10', r, N))
        r = basket(ls); curves[(N, 'koszyk')] = r; rows.append(wiersz(f'Koszyk top {N}', r, N))
        # mediana siatki 28 ustawień Keltnera (siła trendu K10)
        if N == 100:
            g = []
            for n in (8, 10, 12, 14):
                for m_ in (1.2, 1.5, 1.8, 2.0):
                    sg, sr = keltner(n, m_); rr = sim(sg, sr, ls, 10); x1 = rr[[m.year <= 2003 for m in rr.index]]; x2 = rr[[2004 <= m.year <= 2011 for m in rr.index]]; xx = rr[[m.year <= 2011 for m in rr.index]]
                    g.append(dict(n=n, m=m_, CAGR=stat(xx)[0], DD=stat(xx)[1], Sharpe=stat(xx)[2], C1=stat(x1)[0], C2=stat(x2)[0], S1=stat(x1)[2], S2=stat(x2)[2]))
            G = pd.DataFrame(g); G.to_csv('/home/user/Momentum/research/wyniki/r216_siatka_keltner_kontrolna.csv', index=False)
            bk = curves[(100, 'koszyk')]; b1 = stat(bk[[m.year <= 2003 for m in bk.index]]); b2 = stat(bk[[2004 <= m.year <= 2011 for m in bk.index]])
            G['dziala'] = (G.C1 > b1[0]) & (G.C2 > b2[0]) & (G.S1 > b1[2]) & (G.S2 > b2[2]); print('SIATKA mediana', G[['CAGR', 'DD', 'Sharpe']].median().round(2).to_dict(), 'spełnia kryterium:', int(G.dziala.sum()), '/ 16'); print(G.round(2).to_string())
    # indeks ^GSPC: Keltner na samym indeksie 1990-2026
    h, l, c = H[IDX] * f[IDX], L[IDX] * f[IDX], A[IDX]; E = ema(c, 10); Rr = atr(h.to_frame(), l.to_frame(), c.to_frame(), 10)[IDX]
    sg = latch((c > E + 1.5 * Rr).to_frame(), (c < E).to_frame())[IDX]; ret = c.pct_change(); pos = sg.shift(1).fillna(False); tr = pos.astype(float).diff().abs().fillna(0)
    ri = (ret * pos - 0.001 * tr).dropna(); rb = ret.dropna()
    for nm, r in (('^GSPC: Keltner(10;1,5) kup / gotówka', ri), ('^GSPC: kup i trzymaj', rb)):
        rows.append(wiersz(nm, r[r.index >= pd.Period('1996-01', 'M')], 0))
    T = pd.DataFrame(rows); T.round(2).to_csv('/home/user/Momentum/research/wyniki/r216_sp500_kontrolna.csv', index=False)
    pd.to_pickle((curves, ri, rb), '/tmp/curves166.pkl')
    pd.set_option('display.width', 250); print(T[['strategia', 'N', 'CAGR 1996-2011', 'DD 1996-2011', 'Sharpe 1996-2011', 'CAGR 1996-2003', 'CAGR 2004-2011', 'Sharpe 1996-2003', 'Sharpe 2004-2011', 'najgorszy12m', 'CAGR 2012-2026', 'CAGR 1996-2026']].round(2).to_string())
