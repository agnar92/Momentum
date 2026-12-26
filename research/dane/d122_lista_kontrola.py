"""Etap 177, kontrola A3 listy spółek (uniwersum177)."""
import numpy as np, pandas as pd, json, sys
U = pd.read_parquet('uniwersum177.parquet'); L = json.load(open('../../docs/data/lista.json')); r = pd.DataFrame(L.get('rows') or L['spolki']).sort_values('rank')
A = pd.read_parquet('uniwersum.parquet'); K10 = {int(c): v[2] for c, v in json.load(open('sic_cache.json')).items()}; MAPA = json.load(open('mapa_cik.json'))
u26 = set(U[U.rok == 2026].t); cik26 = set(U[U.rok == 2026].cik)
krajowe = r[[bool(K10.get(int(MAPA.get(t, 0)), False)) for t in r.t]]
for N in (100, 500):
    s = krajowe[krajowe['rank'] <= N]; br = [t for t in s.t if t not in u26 and MAPA.get(t) not in cik26]; print(f'top {N} strony (spółki 10-K): brak w liście 2026: {len(br)} z {len(s)} ({100 - 100 * len(br) / len(s):.1f} % obecnych) {br[:40]}')
S = pd.read_csv('sp500_obecny.csv'); S = S[~S['GICS Sector'].isin(['Financials', 'Materials', 'Energy', 'Utilities', 'Real Estate'])]; S['od'] = pd.to_datetime(S['Date added'].str[:10], errors='coerce')
top = [t for t in r.t if t in set(S.t)][:100]; wsz = bk = 0
for y in range(2012, 2027):
    czl = set(S[(S.od < f'{y}-01-01') & S.t.isin(top)].t); ma = set(U[U.rok == y].t); ciks = set(U[U.rok == y].cik)
    br = sorted(t for t in czl if t not in ma and MAPA.get(t) not in ciks); wsz += len(czl); bk += len(br); print(y, len(czl), br)
print('S&P: brakuje', bk, 'z', wsz)
# skoki kapitalizacji bez ruchu ceny
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P[P.data.astype(str).str[5:7] == '01'].drop_duplicates(['t', 'ym']); adj = {(x.t, x.ym.year): x.adj for x in P.itertuples()}
X = U.sort_values(['t', 'rok']).copy(); X['kap0'] = X.groupby('t').kap.shift(); X['rok0'] = X.groupby('t').rok.shift(); X = X[X.rok - X.rok0 == 1]
X['wsk'] = (X.kap / X.kap0) / [adj.get((t, y), np.nan) / adj.get((t, y - 1), np.nan) for t, y in zip(X.t, X.rok)]
z = X[(X.wsk > 1.5) | (X.wsk < .67)]; print('skoki kapitalizacji ponad cenę:', len(z), 'z', len(X), f'({100 * len(z) / len(X):.2f} %)'); print(z[['t', 'rok', 'kap0', 'kap', 'wsk', 'zrodlo', 'dei', 'wad']].to_string(index=False))
