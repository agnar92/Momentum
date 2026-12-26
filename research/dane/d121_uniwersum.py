"""Etap 177: lista 500 od nowa -> uniwersum177.parquet. Sektory jak na stronie (lista.json / GICS), inaczej SIC z wyjątkami; liczba akcji z czystych faktów (okładka dei vs średnia rozwodniona)."""
import json, os, sys, numpy as np, pandas as pd
SZEROKA = os.environ.get('SZEROKA') == '1'   # etap 178: 1000 największych, wszystkie sektory -> uniwersum178
FAKTY = 'sec_akcje178.parquet' if SZEROKA else 'sec_czyste177.parquet'
import d102_sec_wszystko as Q
A = pd.read_parquet('uniwersum.parquet'); P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); MAPA = json.load(open('mapa_cik.json')); SIC = json.load(open('sic_cache.json'))
L = json.load(open('../../docs/data/lista.json')); L = L.get('rows') or L['spolki']; S500 = pd.read_csv('sp500_obecny.csv'); WYKL = ['Financials', 'Materials', 'Energy', 'Utilities', 'Real Estate']
TAK = {r['t'] for r in L} | {r['t'].replace('-', '.') for r in L} | set(S500[~S500['GICS Sector'].isin(WYKL)].t)   # sektory dozwolone na stronie / w GICS
# starsze numery CIK po zmianie struktury spółki
Q.DOD.update({'MDT': [1613103, 64670], 'ETN': [1551182, 31277]})
# spółki z kilkoma klasami akcji: SEC nie podaje łącznej liczby -> przybliżona średnia rozwodniona (mln), jak Alphabet i Visa
Q.RECZNE.update({'HSY': dict(zip(range(2018, 2027), [214, 212, 210, 209, 208, 207, 206, 205, 203])), 'STZ': dict(zip(range(2012, 2027), [190, 196, 205, 205, 204, 204, 200, 196, 195, 195, 193, 184, 183, 182, 176]))})
# błędy skali ceny w bazie (mnożnik kapitalizacji)
SKALA = {('ON', 2012): .1, ('ON', 2013): .1, ('ON', 2014): .1, ('MA', 2014): 10, ('MA', 2015): 10}
ZLE = ['ATCX_old', 'GTXI', 'LLIT', 'MMAT', 'ORN', 'RCEL', 'RENN', 'RPTP', 'SBSA', 'SGU', 'HMHC', 'GSAT', 'YELL', 'BXRX', 'ZBZZT', 'GOOG']
CIK_T = A.groupby('t').cik.last().astype(int).to_dict(); 
for t, c in MAPA.items(): CIK_T.setdefault(t, int(c))
for t, l in Q.DOD.items():
    if l: CIK_T[t] = l[0]
def sektor_ok(t, c, sic):
    if SZEROKA: return True
    if t in TAK: return True
    try: s = int(sic)
    except Exception: return True
    if s in (6324, 4953, 4955): return True
    if 6000 <= s <= 6799 or 4900 <= s <= 4999: return False
    if s in (1311, 1381, 1382, 1389, 2911, 2990, 4610, 5171, 5172, 1321) or 1200 <= s <= 1241 or s == 3533: return False
    return not (1000 <= s <= 1099 or 1400 <= s <= 1499 or 2600 <= s <= 2699 or 2800 <= s <= 2829 or 2860 <= s <= 2899 or 3300 <= s <= 3399 or s in (2421, 2429))
K10 = {int(c): v[2] for c, v in SIC.items()}; SICN = {int(c): v[0] for c, v in SIC.items()}
def kandydaci():
    """(rok, t, cik) - spółki z ceną w styczniu; szeroko, filtr dopiero po policzeniu kapitalizacji."""
    rows = []
    for y in range(2012, 2027):
        b = P[P.ym == pd.Period(f'{y}-01', 'M')].drop_duplicates('t'); a = A[A.rok == y].set_index('t'); r = a.kap.rank(ascending=False)
        duze = set(b.assign(o=b.close * b.vol).nlargest(1800 if SZEROKA else 900, 'o').t)
        for x in b.itertuples():
            c = CIK_T.get(x.t)
            if c is None or x.t in ZLE or not x.close > 0: continue
            if (x.t in a.index and r[x.t] <= (1800 if SZEROKA else 900)) or x.t in Q.DOD or x.t in TAK and x.t in duze: rows.append((y, x.t, int(c), x.close, x.vol * x.close, a.akcje.get(x.t, np.nan)))
    return pd.DataFrame(rows, columns=['rok', 't', 'cik', 'cena', 'obrot', 'akcje_stare'])
if __name__ == '__main__':
    K = kandydaci()
    if sys.argv[1:] == ['ciki']:
        import os; sur = os.environ['SUROWE']; br = sorted({c for c in K.cik.unique() if not os.path.exists(f'{sur}/{c}.json.gz')} | {c for l in Q.DOD.values() for c in l if not os.path.exists(f'{sur}/{c}.json.gz')}); print(*br); sys.exit()
    brak_sic = [c for c in K.cik.unique() if c not in SICN]
    if brak_sic:
        import urllib.request, time, concurrent.futures as cf
        def sic(c):
            for p in range(4):
                try:
                    d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/submissions/CIK{c:010d}.json", headers=Q.H), timeout=60).read())
                    return c, [d.get('sic'), d.get('sicDescription'), any(str(f).startswith('10-K') for f in d['filings']['recent']['form'])]
                except Exception: time.sleep(2 * (p + 1))
            return c, [None, None, False]
        with cf.ThreadPoolExecutor(5) as ex:
            for c, v in ex.map(sic, brak_sic): SIC[str(c)] = v; SICN[int(c)] = v[0]; K10[int(c)] = v[2]
        json.dump(SIC, open('sic_cache.json', 'w'))
    F = pd.read_parquet(FAKTY); F = F[F.k.isin(['dei', 'wad'])]; G = {c: g for c, g in F.groupby('cik')}; SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: g for t, g in SP.groupby('t')}
    BIL = {c: g[['end', 'filed']] for c, g in pd.read_parquet(FAKTY, columns=['cik', 'k', 'end', 'filed']).query("k=='akt'").groupby('cik')}
    out = []
    for r in K.itertuples():
        D = pd.Timestamp(r.rok, 1, 31); cs = Q.DOD.get(r.t) or [r.cik]; g = [G[c] for c in cs if c in G]
        sic = next((SICN.get(c) for c in cs if SICN.get(c)), None)
        if not sektor_ok(r.t, r.cik, sic) or not (any(K10.get(c) for c in cs) or r.t in Q.DOD) or not any(c in BIL and ((BIL[c].filed <= D) & (BIL[c].end > D - pd.Timedelta(days=500))).any() for c in cs): continue   # był raport 10-K/10-Q przed dniem decyzji
        def po_split(end_or_filed): 
            s = SPL.get(r.t); return 1.0 if s is None else float(s[(s.data > end_or_filed) & (s.data <= D)].mnoznik.prod())
        dei = wad = np.nan
        if g:
            x = pd.concat(g); x = x[(x.filed <= D) & (x.val > 0)]
            a = x[(x.k == 'dei') & (x.end > D - pd.Timedelta(days=400))].sort_values(['end', 'filed'])
            if len(a): dei = a.val.iloc[-1] * po_split(a.end.iloc[-1])
            b = x[(x.k == 'wad') & (x.end > D - pd.Timedelta(days=500))].sort_values(['end', 'filed'])
            if len(b):
                z = b[b.end == b.end.max()].sort_values(['start', 'filed']).iloc[-1]; wad = z.val * po_split(z.filed)   # najkrótszy okres (ostatni kwartał) - po debiucie nie zaniża
        stare = r.akcje_stare
        if r.rok in Q.RECZNE.get(r.t, {}): sh, zr = Q.RECZNE[r.t][r.rok] * 1e6, 'recznie'
        elif wad == wad and dei == dei:
            q = dei / wad
            sh, zr = (dei, 'dei') if .67 <= q <= 1.5 else ((dei, 'dei') if (q > 100 or q < .01) and r.obrot >= .005 * r.cena * dei else (wad, 'wad'))
        elif wad == wad: sh, zr = wad, 'wad'
        elif dei == dei: sh, zr = dei, 'dei'
        else: sh, zr = stare, 'frames'
        if not sh == sh: continue
        sh *= SKALA.get((r.t, r.rok), 1); out.append((r.rok, r.t, r.cik, r.cena, sh, r.cena * sh, r.obrot, sic, zr, dei, wad))
    U = pd.DataFrame(out, columns=['rok', 't', 'cik', 'cena', 'akcje', 'kap', 'obrot', 'sic', 'zrodlo', 'dei', 'wad'])
    U = U[(U.kap < 6e12) & (U.kap > 5e8) & (U.obrot >= .005 * U.kap)]   # błędne liczby akcji: ogromna kapitalizacja przy znikomym obrocie
    U = U.sort_values(['rok', 'cik', 'obrot'], ascending=[True, True, False]).drop_duplicates(['rok', 'cik']).drop_duplicates(['rok', 't'])
    U['r2'] = U.groupby('rok').kap.rank(ascending=False, method='first'); U['sic'] = pd.to_numeric(U.sic, errors='coerce'); U = U[U.r2 <= (1000 if SZEROKA else 500)]
    U.to_parquet('uniwersum178.parquet' if SZEROKA else 'uniwersum177.parquet', index=False); print(U.groupby('rok').size().to_dict()); print(U.zrodlo.value_counts().to_dict())
