"""Etap 156: momentum + pullback tygodniowy do SMA 10/20/40/50 na 100 największych (zamiennik). Protokół: etap 156."""
import numpy as np, pandas as pd
rng = np.random.default_rng(156)
W = pd.read_parquet('tyg_top100.parquet'); W['Date'] = pd.to_datetime(W.Date); W['Date'] = W.Date - pd.to_timedelta(W.Date.dt.dayofweek, unit='D'); W = W.drop_duplicates(['t', 'Date'])
W = W[W.Date < W.Date.max()]  # ostatni tydzień niepełny
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= 100]
lista = {int(y): set(g.t) for y, g in U.groupby('rok')}
spy = W[W.t == 'SPY'].set_index('Date')['Adj Close']; W = W[W.t != 'SPY']
Ls = (10, 20, 40, 50); H = (4, 13, 26, 52)
out = []
for t, g in W.sort_values(['t', 'Date']).groupby('t'):
    g = g.copy().reset_index(drop=True); a = g['Adj Close']; c = g.Close; lo = g.Low
    g['m26'] = a.pct_change(26)
    for h in H: g[f'f{h}'] = a.shift(-h) / a - 1
    for L in Ls:
        s = c.rolling(L).mean(); g[f's{L}'] = s
        g[f'tr{L}'] = s > s.shift(4)
        ev = (c.shift(1) > s.shift(1)) & (lo <= s) & (c >= s)
        prev = (lo.shift(1) > s.shift(1)) & (lo.shift(2) > s.shift(2)) & (lo.shift(3) > s.shift(3)) & (lo.shift(4) > s.shift(4))
        g[f'ev{L}'] = ev & prev
    out.append(g)
D = pd.concat(out); D['rok'] = D.Date.dt.year
D = D[(D.Date >= '2012-01-01') & (D.Date <= '2026-09-30')]
D = D[[r.t in lista.get(r.rok, ()) for r in D[['t', 'rok']].itertuples()]]
D['m1'] = D.m26 >= 0.30
D['q'] = D.groupby('Date').m26.rank(pct=True, ascending=True)  # względem listy tego tygodnia (spółki z listy roku)
D['m2'] = (D.q > 0.8) & (D.m26 > 0)
D['mon'] = D.Date.dt.strftime('%Y-%m')
def boot(x_by_mon, n=5000):
    ms = np.array(sorted(x_by_mon)); v = np.array([x_by_mon[m] for m in ms]); w = np.array([c for _, c in [(0, 1)] * len(ms)])
    return v
def excess(E, B, h):
    """średnia po tygodniach z (zdarzenia − mediana bazy w tygodniu); CI po miesiącach"""
    bm = B.groupby('Date')[f'f{h}'].median()
    E = E.dropna(subset=[f'f{h}']).copy(); E['ex'] = E[f'f{h}'] - E.Date.map(bm); E = E.dropna(subset=['ex'])
    if len(E) < 20: return len(E), np.nan, np.nan, np.nan, np.nan, np.nan
    byw = E.groupby('Date').ex.mean(); m = byw.groupby(byw.index.strftime('%Y-%m')).mean(); idx = np.arange(len(m)); v = m.values
    bs = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(3000)])
    half = lambda lo, hi: byw[(byw.index.year >= lo) & (byw.index.year <= hi)].mean()
    return len(E), byw.mean() * 100, np.percentile(bs, 2.5) * 100, np.percentile(bs, 97.5) * 100, half(2012, 2018) * 100, half(2019, 2026) * 100
rows = []
for mn in ('m1', 'm2'):
    B = D[D[mn]]
    for L in Ls:
        E = D[D[mn] & D[f'ev{L}'] & D[f'tr{L}']]
        for h in H:
            n, e, lo_, hi_, h1, h2 = excess(E, B, h)
            rows.append((mn, L, h, n, e, lo_, hi_, h1, h2, (E[f'f{h}'].dropna() > 0).mean() * 100, E[f'f{h}'].mean() * 100, B[f'f{h}'].mean() * 100))
R = pd.DataFrame(rows, columns=['mom', 'L', 'hor', 'n', 'nadw_pp', 'ci_lo', 'ci_hi', 'pol1', 'pol2', 'pct_dod', 'sr_zdarz', 'sr_baza'])
pd.set_option('display.width', 200); print(R.round(2).to_string(index=False))
# transakcje
print('\nTRANSAKCJE: wejście po zamknięciu tygodnia zdarzenia, wyjście zamknięcie < SMA_L lub 52 tyg.')
sp = spy
def trades(mn, L):
    res = []
    for t, g in D.groupby('t'):
        pass
    return res
full = pd.concat(out); full = full.set_index(['t', 'Date'])
tr = []
for mn in ('m1', 'm2'):
    for L in Ls:
        E = D[D[mn] & D[f'ev{L}'] & D[f'tr{L}']]
        rs = []; ts = []; ys = []; spr = []
        for r in E.itertuples():
            g = full.loc[r.t]; i = g.index.get_loc(r.Date); gg = g.iloc[i:i + 53]
            if len(gg) < 2: continue
            p0 = gg['Adj Close'].iloc[0]; ex = None
            for k in range(1, len(gg)):
                if gg.Close.iloc[k] < gg[f's{L}'].iloc[k]: ex = k; break
            if ex is None:
                if len(gg) < 53: continue
                ex = 52
            r_ = gg['Adj Close'].iloc[ex] / p0 - 1; d0, d1 = gg.index[0], gg.index[ex]
            rs.append(r_); ts.append(ex); ys.append(ex / 52)
            spr.append(spy.asof(d1) / spy.asof(d0) - 1)
        rs = np.array(rs); ys = np.array(ys); spr = np.array(spr)
        cg = lambda x: np.exp(np.log1p(x).sum() / ys.sum()) - 1
        tr.append((mn, L, len(rs), rs.mean() * 100, (rs > 0).mean() * 100, np.mean(ts), cg(rs) * 100, cg(spr) * 100, np.median(rs) * 100))
T = pd.DataFrame(tr, columns=['mom', 'L', 'n', 'sr_zwrot%', 'wygr%', 'sr_tyg', 'CAGR%', 'SPY_CAGR%', 'mediana%']); print(T.round(1).to_string(index=False))
# dzisiaj: aktualne pullbacki
print('\nBIEŻĄCY TYDZIEŃ (ostatni zamknięty):')
last = D.Date.max()
for L in Ls:
    for mn in ('m1', 'm2'):
        e = D[(D.Date >= last - pd.Timedelta(days=21)) & D[mn] & D[f'ev{L}'] & D[f'tr{L}']]
        print(L, mn, sorted(set(e.t)))
print('ostatni tydzień w danych:', last.date())
