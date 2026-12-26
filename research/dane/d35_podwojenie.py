"""Etap 144: czas podwojenia ceny i cechy z początku okresu. Protokół: etap 144."""
import os, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__))); rng = np.random.default_rng(144)
X = pd.read_parquet('cechy.parquet'); X = X[X.rok <= 2026].copy()
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index]).sort_index()
def czas(s, m0):
    """(miesiące do podwojenia lub miesiące obserwacji, zdarzenie)"""
    if m0 not in s.index or not np.isfinite(s.loc[m0]): return np.nan, False
    w = s.loc[m0:].dropna(); w = w / w.iloc[0]
    idx = np.where(w.values >= 2)[0]
    if len(idx): return float((w.index[idx[0]] - m0).n), True
    return float((w.index[-1] - m0).n), False
res = []
for r in X.itertuples():
    if r.t not in AP.columns: res.append((np.nan, False)); continue
    res.append(czas(AP[r.t], pd.Period(f'{r.rok}-01', 'M')))
X['m'] = [a for a, b in res]; X['pod'] = [b for a, b in res]; X = X[X.m.notna()].copy()
X['mom12'] = [np.nan if pd.Period(f'{y}-01', 'M') - 12 not in AP.index or r not in AP.columns or not np.isfinite(AP.loc[pd.Period(f'{y}-01', 'M'), r] * AP.loc[pd.Period(f'{y}-01', 'M') - 12, r]) else AP.loc[pd.Period(f'{y}-01', 'M'), r] / AP.loc[pd.Period(f'{y}-01', 'M') - 12, r] - 1 for r, y in zip(X.t, X.rok)]
def km_med(m, e):
    d = pd.DataFrame(dict(m=m, e=e)).sort_values('m'); n = len(d); S = 1.0
    for mm, g in d.groupby('m'):
        k = int(g.e.sum()); S *= 1 - k / n if n else 1; n -= len(g)
        if S <= 0.5: return mm
    return np.nan
def udz(df, h):
    d = df[df.rok.map(lambda y: (DO - pd.Period(f'{y}-01', 'M')).n >= h)]
    return (d.pod & (d.m <= h)).mean() if len(d) else np.nan, len(d)
out = ['# Etap 144: po ilu latach spółka podwaja wartość', '', f'Dane: {len(X)} obserwacji (spółka × styczeń startu 2012–2026), koniec cen {DO}.', '']
out += ['## Odsetek spółek, które podwoiły cenę (z dywidendami) w danym horyzoncie', '', '| horyzont | % podwojonych | liczba obserwacji | starty |', '|---|---|---|---|']
for h in (12, 24, 36, 60, 120):
    p, n = udz(X, h); out.append(f'| {h} m | {p*100:.0f} % | {n} | 2012–{2026 - h // 12} |')
out += ['', f'Mediana czasu podwojenia (Kaplan–Meier, uwzględnia ucięcie): wszystkie spółki **{km_med(X.m, X.pod)/12:.1f} lat**.']
spy = []
for y in range(2012, 2022):
    t, e = czas(SPY, pd.Period(f'{y}-01', 'M')); spy.append((t, e))
out += [f'SPY (start styczeń 2012–2021): mediana KM {km_med([a for a,b in spy],[b for a,b in spy])/12:.1f} lat; czas podwojenia po starcie: ' + ', '.join(f'{y}: {a/12:.1f}{"" if b else "+"}' for y, (a, b) in zip(range(2012, 2022), spy)) + ' lat (+ = jeszcze nie podwojony)', '']
out += ['## Wg roku startu (60 m)', '', '| start | n | podwoiło w 60 m | mediana KM (lata) |', '|---|---|---|---|']
for y in range(2012, 2022):
    d = X[X.rok == y]; out.append(f'| {y} | {len(d)} | {(d.pod & (d.m <= 60)).mean()*100:.0f} % | {km_med(d.m, d.pod)/12:.1f} |')
# CAGR 5 l -> implikowany czas
def r60(t, y):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + 60
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[m1, t] if m1 in AP.index else np.nan
    return b / a if pd.notna(a) and pd.notna(b) and a > 0 else np.nan
X['k60'] = [r60(t, y) for t, y in zip(X.t, X.rok)]; K = X[X.k60.notna() & (X.rok <= 2021)].copy(); K['cagr'] = K.k60 ** 0.2 - 1
q = K.cagr.quantile([.1, .25, .5, .75, .9])
out += ['', '## Rozkład rocznego zwrotu z 5 lat (starty 2012–2021) i implikowany czas podwojenia', '', '| percentyl | CAGR | lata do podwojenia (ln2/ln(1+CAGR)) |', '|---|---|---|']
for p, v in q.items(): out.append(f'| {int(p*100)} | {v*100:.1f} % | {np.log(2)/np.log(1+v):.1f} |' if v > 0 else f'| {int(p*100)} | {v*100:.1f} % | nie podwaja |')
out += [f'', f'Spółek z 5-letnim zwrotem ≥ 2× (≥ 14,9 %/rok): {(K.k60 >= 2).mean()*100:.0f} %; ≥ 3×: {(K.k60 >= 3).mean()*100:.0f} %; strata (< 1×): {(K.k60 < 1).mean()*100:.0f} %.']
# cechy
F = ['nm', 'gm', 'sga_gp', 'fcf_m', 'ltd_ni', 'nc_mc', 'capex_ni', 'lata10', 'pos5', 'cagr5', 'kap', 'mom12']
NEG = {'sga_gp', 'ltd_ni', 'capex_ni'}
D = X[(X.rok <= 2021) & (X.m >= 0)].copy(); D['d60'] = (D.pod & (D.m <= 60)).astype(float)
base = D.groupby('rok').d60.mean()
out += ['', '## Co wskazuje na podwojenie w 60 m (górna 1/5 cechy – dolna 1/5, w obrębie roku startu; cechy „mniej = lepiej” odwrócone)', '', f'Bazowo podwoiło {D.d60.mean()*100:.0f} % (wg lat: ' + ', '.join(f'{y}: {v*100:.0f}' for y, v in base.items()) + ' %).', '', '| cecha | % podwojonych górna 1/5 | dolna 1/5 | różnica pp [95 % CI po latach] | 2012–16 / 2017–21 | wynik |', '|---|---|---|---|---|---|']
def kw(D, f):
    v = D[f] * (-1 if f in NEG else 1); D = D.assign(_q=v.groupby(D.rok).transform(lambda s: pd.qcut(s.rank(method='first'), 5, labels=False) if s.notna().sum() >= 25 else np.nan))
    a = D[D._q == 4].groupby('rok').d60.mean(); b = D[D._q == 0].groupby('rok').d60.mean(); r = (a - b).dropna()
    return a.mean(), b.mean(), r
for f in F:
    a, b, r = kw(D, f)
    if len(r) < 8: continue
    bs = [r.sample(len(r), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(2000)]; lo, hi = np.percentile(bs, [2.5, 97.5])
    h1, h2 = r[r.index <= 2016].mean(), r[r.index >= 2017].mean(); ok = lo > 0 and h1 > 0 and h2 > 0
    out.append(f'| {f}{" (−)" if f in NEG else ""} | {a*100:.0f} % | {b*100:.0f} % | {100*r.mean():+.0f} [{100*lo:+.0f}; {100*hi:+.0f}] | {100*h1:+.0f} / {100*h2:+.0f} | {"potwierdzone" if ok else "nie"} |')
D['zamek'] = (D.nm > 0.20) & (D.ltd_ni <= 4) & (D.sga_gp < 0.30)
out += ['', '## Grupy (podwojenie w 60 m i czas)', '', '| grupa | śr. spółek/rok | % podwojonych w 60 m | vs reszta pp [CI] | mediana KM (lata) | % spadek po 60 m |', '|---|---|---|---|---|---|']
G = {'wszystkie': D.nm.notna() | D.nm.isna(), '🏰 (marża netto > 20 %, dług ≤ 4× zysk, SG&A < 30 %)': D.zamek, 'marża netto > 20 %': D.nm > 0.20, 'marża FCF ≥ 10 %': D.fcf_m >= 0.10, 'gotówka netto > 0': D.nc_mc > 0, 'SG&A < 30 % zysku brutto': D.sga_gp < 0.30, 'przychody > 10 % w ≥ 4 z 5 lat': D.lata10 >= 4, '5 lat dodatnich zysków': D.pos5 >= 5, 'CAGR 5 l ≥ 15 % (przeszłość)': D.cagr5 >= 0.15}
for n, mk in G.items():
    d = D[mk.fillna(False)]; rest = D[~mk.fillna(False)]
    if len(d) < 20: continue
    ra = (d.groupby('rok').d60.mean() - rest.groupby('rok').d60.mean()).dropna()
    bs = [ra.sample(len(ra), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(2000)]; lo, hi = np.percentile(bs, [2.5, 97.5])
    kk = K.merge(d[['rok', 't']], on=['rok', 't']); 
    out.append(f'| {n} | {len(d)/10:.0f} | {d.d60.mean()*100:.0f} % | {"" if n=="wszystkie" else f"{100*ra.mean():+.0f} [{100*lo:+.0f}; {100*hi:+.0f}]"} | {km_med(d.m, d.pod)/12:.1f} | {(kk.k60 < 1).mean()*100:.0f} % |')
open('../wyniki/r182_etap144.md', 'w').write('\n'.join(out)); print('\n'.join(out))
