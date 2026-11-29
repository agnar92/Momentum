"""Uniwersum PIT: w styczniu 2012–2026 top 500 USA po kapitalizacji (cena × liczba akcji z SEC), bez wykluczonych sektorów (SIC), jeden ticker na CIK."""
import json, re, time, concurrent.futures as cf, urllib.request, numpy as np, pandas as pd
H = {"User-Agent": "research kontakt@example.com"}
P = pd.read_parquet('ceny_m.parquet'); A = pd.read_parquet('akcje_sec.parquet'); MAPA = json.load(open('mapa_cik.json')); SYM = json.load(open('symbole.json'))
P['data'] = pd.to_datetime(P['data']); P['ym'] = P['data'].dt.to_period('M')
nazwy = {s['Code']: s['Name'] for s in SYM}
def norm(s):
    s = re.sub(r'[^a-z0-9 ]', ' ', str(s).lower()); t = [w for w in s.split() if w not in ('inc', 'corp', 'corporation', 'co', 'company', 'ltd', 'limited', 'plc', 'the', 'holdings', 'holding', 'group', 'class', 'a', 'b', 'c', 'new', 'de', 'cl', 'common', 'stock', 'ord', 'sa', 'nv', 'lp', 'llc', 'trust', 'del')]
    return ' '.join(t)
nm2cik = {}
for cik, nz in A.groupby('cik')['nazwa'].unique().items():
    for n in nz: nm2cik.setdefault(norm(n), set()).add(int(cik))
tk2cik = {}
for t in P['t'].unique():
    if t in MAPA: tk2cik[t] = int(MAPA[t]); continue
    c = nm2cik.get(norm(nazwy.get(t, '')))
    if c and len(c) == 1: tk2cik[t] = next(iter(c))
print('tickerów z cenami:', P['t'].nunique(), 'z CIK:', len(tk2cik), flush=True)
dei = A[A.zrodlo == 'dei'].assign(end=lambda d: pd.to_datetime(d['end'])).sort_values('end'); wad = A[A.zrodlo == 'wad'].assign(end=lambda d: pd.to_datetime(d['end'])).sort_values('end')
dei_g = {c: g for c, g in dei.groupby('cik')}; wad_g = {c: g for c, g in wad.groupby('cik')}
def akcje(cik, t):
    g = dei_g.get(cik)
    if g is not None:
        s = g[(g.end <= t) & (g.end > t - pd.Timedelta(days=400))]
        if len(s): return float(s.iloc[-1]['val'])
    g = wad_g.get(cik)
    if g is not None:
        s = g[(g.end + pd.Timedelta(days=75) <= t) & (g.end > t - pd.Timedelta(days=600))]
        if len(s): return float(s.iloc[-1]['val'])
    return np.nan
rows = []
for y in range(2012, 2027):
    ym = pd.Period(f'{y}-01', 'M'); b = P[P.ym == ym].drop_duplicates('t'); t = pd.Timestamp(f'{y}-01-31')
    for r in b.itertuples():
        c = tk2cik.get(r.t)
        if c is None or not (r.close > 0): continue
        sh = akcje(c, t)
        if np.isfinite(sh): rows.append((y, r.t, c, r.close, sh, r.close * sh, r.vol * r.close))
U = pd.DataFrame(rows, columns=['rok', 't', 'cik', 'cena', 'akcje', 'kap', 'obrot'])
U = U.sort_values(['rok', 'cik', 'obrot'], ascending=[True, True, False]).drop_duplicates(['rok', 'cik'])
U['rank'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
kand = U[U['rank'] <= 800]; ciks = sorted(kand['cik'].unique()); print('CIK kandydatów:', len(ciks), flush=True)
def sic(c):
    for p in range(4):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/submissions/CIK{c:010d}.json", headers=H), timeout=60).read()); return c, d.get('sic'), d.get('sicDescription')
        except Exception: time.sleep(2 * (p + 1))
    return c, None, None
S = {}
with cf.ThreadPoolExecutor(6) as ex:
    for i, (c, s, d) in enumerate(ex.map(sic, ciks)):
        S[c] = (s, d)
        if i % 300 == 0: print('sic', i, flush=True)
def wyk(s):
    try: s = int(s)
    except Exception: return None
    if 6000 <= s <= 6799: return 'Financial / Real Estate'
    if s in (1311, 1381, 1382, 1389, 2911, 2990, 4610, 5171, 5172, 1321) or 1200 <= s <= 1241 or s == 3533: return 'Energy'
    if 1000 <= s <= 1099 or 1400 <= s <= 1499 or 2600 <= s <= 2699 or 2800 <= s <= 2829 or 2860 <= s <= 2899 or 3300 <= s <= 3399 or s in (2421, 2429): return 'Basic Materials'
    if 4900 <= s <= 4999: return 'Utilities'
    return 'OK' if True else None
U['sic'] = U['cik'].map(lambda c: S.get(c, (None, None))[0]); U['sic_opis'] = U['cik'].map(lambda c: S.get(c, (None, None))[1]); U['wyk'] = U['sic'].map(wyk)
U.to_parquet('uniwersum.parquet', index=False)
print('KONIEC', len(U), flush=True)
