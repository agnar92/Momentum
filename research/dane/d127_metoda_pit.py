"""Etap 178: kod aplikacji (momentum.metoda.ocena) na danych znanych w dniu decyzji, co kwartał 2012-2026, uniwersum178 -> oceny178.pkl."""
import sys, os, json, gzip, datetime as dt, multiprocessing as mp, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '../..')
from momentum import fundamenty, ocena, metoda
import d102_sec_wszystko as Q, d121_uniwersum  # noqa: F401  (stare CIK i spółki z kilkoma klasami)
SUR = os.environ['SUROWE']; TYG = pd.read_pickle(os.environ['TYG'])
U = pd.read_parquet('uniwersum178.parquet'); SP = pd.read_parquet('splity.parquet'); SPL = {t: [(str(d)[:10], float(m)) for d, m in zip(g.data, g.mnoznik)] for t, g in SP.groupby('t')}
DATY = [(pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)).date() for y in range(2012, 2027) for m in (1, 4, 7, 10)]
def przytnij(facts, d):
    return {tax: {tag: {'units': {u: [r for r in l if r.get('filed', '') <= d] for u, l in g.get('units', {}).items()}} for tag, g in tags.items()} for tax, tags in facts.items()}
def seria(s, D):
    s = s[s.index <= pd.Timestamp(D)].iloc[-261:]
    return {'d': [x.strftime('%Y-%m-%d') for x in s.index], 'c': [float(v) for v in s.values]}
def licz(z):
    t, cik, sic, lata = z; cs = Q.DOD.get(t) or [cik]; facts = {}
    for c in cs:
        f = f'{SUR}/{c}.json.gz'
        if os.path.exists(f):
            for tax, tags in json.load(gzip.open(f, 'rt')).items():
                for tag, g in tags.items():
                    for u, l in g.get('units', {}).items(): facts.setdefault(tax, {}).setdefault(tag, {'units': {}})['units'].setdefault(u, []).extend(l)
    if not facts: return []
    sektor = 'Financial' if sic == sic and 6000 <= sic <= 6799 else 'Inne'; out = []
    for D in DATY:
        y = D.year
        if y not in lata: continue
        kap, cena = lata[y]; ds = D.isoformat()
        try:
            ex = fundamenty.wyciag(przytnij(facts, ds))
            if ex.get('waluta') not in (None, 'USD'): continue
            tyg = TYG.get(t); ceny = seria(tyg, D) if tyg is not None else None
            if ceny and len(ceny['c']) < 2: ceny = None
            fv = dict(price=cena, marketCap=kap / 1e6, sector=sektor)
            m, hist = ocena.metryki(ex, fv, dzis=D, splity=[x for x in SPL.get(t, []) if x[0] <= ds])
            base = dict(t=t, n=t, sector=sektor, m=m, hist=hist, ceny=ceny); spx = seria(TYG['^GSPC'], D)
            g = metoda.ocena(dict(base, ind='WIG20'), 'GPW', None, {'WIG20': spx})
            us = metoda.ocena(base, 'USA', None, {'S&P 500': spx})
        except Exception as e:  # noqa: BLE001
            out.append(dict(D=D, t=t, blad=repr(e)[:200])); continue
        war = lambda o: (all(c['s'] == 'ok' for c in o['skaner']) and [c['s'] for c in o['historia'][:2]] == ['ok', 'ok'] and o['historia'][3]['s'] != 'nie')
        out.append(dict(D=D, t=t, kap=kap, gpw=war(g), usa_ksiazka=war(us), sk=[c['s'] for c in g['skaner']], h=[c['s'] for c in g['historia']], sk_us=[c['s'] for c in us['skaner']],
                        sprz=g['sygnaly'], sprz_w=[c['s'] for c in g['sprzedaz']], jakosc=us['jakosc'], wiersz=metoda.wiersz_listy(base, us, 'USA'), trend_dane=ceny is not None))
    return out
if __name__ == '__main__':
    sic = U.sort_values('rok').groupby(['t', 'cik']).sic.last()
    Z = [(t, int(c), sic.get((t, c), np.nan), {int(r.rok): (r.kap, r.cena) for r in g.itertuples()}) for (t, c), g in U.groupby(['t', 'cik'])]
    if len(sys.argv) > 1: Z = [z for z in Z if z[0] in sys.argv[1:]]
    with mp.Pool() as p: res = [x for l in p.imap_unordered(licz, Z, 4) for x in l]
    bl = [r for r in res if 'blad' in r]; print('wierszy', len(res), 'błędów', len(bl), bl[:3])
    if len(sys.argv) == 1: pd.to_pickle([r for r in res if 'blad' not in r], os.environ['OCENY'])
    else:
        for r in res:
            if r['D'].month == 1: print(r['D'], r['t'], r['gpw'], r['usa_ksiazka'], r['sk'], r['h'], r['wiersz']['jp'] if r['wiersz'].get('jk') else None, r['wiersz']['rev'], r['wiersz']['ebit'], r['wiersz']['wyp'])
