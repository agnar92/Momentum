"""Etap 180: kwartalne przychody, EBIT, zysk, liczba akcji (kod aplikacji) i zakupy zarządów (Form 4)."""
import os, sys, json, gzip, io, re, zipfile, multiprocessing as mp, concurrent.futures as cf, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '../..')
import d133_pobierz180 as D, d102_sec_wszystko as Q
from momentum import fundamenty as FU
SUR = os.environ.get('SUROWE', '')
def jed(z):
    t, cik = z; out = {}
    for c in Q.DOD.get(t) or [cik]:
        f = f'{SUR}/{c}.json.gz'
        if not os.path.exists(f): continue
        try: ex = FU.wyciag(json.load(gzip.open(f, 'rt')))
        except Exception: continue
        fl = {}
        for rows in (ex.get('rev') or {}).values():
            for r in rows: fl[r[1]] = min(fl.get(r[1], '9'), r[-1])
        for k in ('rev', 'op', 'ni'):
            if ex.get(k):
                for e, v in FU.polacz(ex[k], FU.kwartalne, k == 'rev' and not ex.get('rev_bank')).items(): out.setdefault(e, {})[k] = float(v)
        for e in out: out[e].setdefault('filed', fl.get(e))
        for r in ex.get('shares') or []: out.setdefault(r[0], {})['akcje'] = float(r[1]); out[r[0]].setdefault('filed', r[-1])
    return [dict(t=t, end=e, **v) for e, v in out.items()]
def zarzady():
    b = D.get('https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets', True).decode(); l = [x for x in re.findall(r'href="([^"]+form345\.zip)"', b) if re.search(r'/(20\d\d)q', x).group(1) >= '2012']; ck = set(D.lista().cik)
    def z(u):
        a = D.get('https://www.sec.gov' + u if u.startswith('/') else u, True)
        if not a: return None
        f = zipfile.ZipFile(io.BytesIO(a)); r = lambda n: pd.read_csv(f.open(n), sep='\t', dtype=str, low_memory=False)
        s = r('SUBMISSION.tsv')[['ACCESSION_NUMBER', 'FILING_DATE', 'ISSUERCIK']]; s['cik'] = s.ISSUERCIK.astype(int); s = s[s.cik.isin(ck)]; n = r('NONDERIV_TRANS.tsv')[['ACCESSION_NUMBER', 'TRANS_CODE', 'TRANS_SHARES', 'TRANS_PRICEPERSHARE']]; o = r('REPORTINGOWNER.tsv')[['ACCESSION_NUMBER', 'RPTOWNERCIK', 'RPTOWNER_RELATIONSHIP']].drop_duplicates('ACCESSION_NUMBER')
        x = n[n.TRANS_CODE == 'P'].merge(s, on='ACCESSION_NUMBER').merge(o, on='ACCESSION_NUMBER'); x = x[x.RPTOWNER_RELATIONSHIP.fillna('').str.contains('Officer|Director')]; x['usd'] = pd.to_numeric(x.TRANS_SHARES, errors='coerce') * pd.to_numeric(x.TRANS_PRICEPERSHARE, errors='coerce')
        return x[['cik', 'FILING_DATE', 'RPTOWNERCIK', 'usd']]
    with cf.ThreadPoolExecutor(3) as ex: r = [x for x in ex.map(z, l) if x is not None]
    d = pd.concat(r); d['data'] = pd.to_datetime(d.FILING_DATE, format='%d-%b-%Y', errors='coerce'); d.drop(columns='FILING_DATE').to_parquet(f'{D.E}/zarzady.parquet', index=False); print('zarządy', len(l), len(d), d.data.min(), d.data.max())
if __name__ == '__main__':
    if sys.argv[1] == 'zarzady': zarzady()
    else:
        L = D.lista(); Z = list(L[['t', 'cik']].itertuples(index=False, name=None))
        with mp.Pool() as p: r = [x for l in p.imap_unordered(jed, Z, 8) for x in l]
        pd.DataFrame(r).to_parquet(f'{D.E}/kwart.parquet', index=False); print('kwartały', len(r))
