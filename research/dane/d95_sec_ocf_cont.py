"""Etap 170: brakujący tag CFO (...ContinuingOperations) z SEC companyfacts -> sec_ocf_cont.parquet."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK') & (U.rok >= 2012)].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); CIKS = sorted(U[U.r2 <= 500].cik.unique())
TAG = 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'
def pob(c):
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(c):010d}/us-gaap/{TAG}.json", headers=H), timeout=60).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    return [(c, x['start'], x['end'], x['val'], x['filed'], x['form']) for x in d['units'].get('USD', []) if str(x.get('form', '')).startswith('10-K') and x.get('start') and 340 <= (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days <= 390]
w, brak = [], []
with cf.ThreadPoolExecutor(4) as ex:
    for i, (c, r) in enumerate(zip(CIKS, ex.map(pob, CIKS))):
        if r is None: brak.append(c)
        else: w += r
df = pd.DataFrame(w, columns=['cik', 'start', 'end', 'val', 'filed', 'form']); df.to_parquet('sec_ocf_cont.parquet', index=False); print('CIK', len(CIKS), 'wiersze', len(df), 'spółki z tagiem', df.cik.nunique(), 'nieudane', len(brak))
