"""Etap 171: wydatki na R&D i reklamę z SEC -> sec_rd_adv.parquet."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK') & (U.rok >= 2012)].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); CIKS = sorted(U[U.r2 <= 500].cik.unique())
TAGS = [('rd', 'ResearchAndDevelopmentExpense'), ('rd', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'), ('adv', 'AdvertisingExpense'), ('adv', 'MarketingAndAdvertisingExpense')]
def pob(a):
    c, k, tag = a
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(c):010d}/us-gaap/{tag}.json", headers=H), timeout=60).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    return [(c, k, tag, x['start'], x['end'], x['val'], x['filed']) for x in d['units'].get('USD', []) if str(x.get('form', '')).startswith('10-K') and x.get('start') and 340 <= (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days <= 390]
zad = [(c, k, t) for c in CIKS for k, t in TAGS]; w, brak = [], 0
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(pob, zad):
        if r is None: brak += 1
        else: w += r
df = pd.DataFrame(w, columns=['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']); df.to_parquet('sec_rd_adv.parquet', index=False); print('zapytań', len(zad), 'wiersze', len(df), df.groupby('k').cik.nunique().to_dict(), 'nieudane', brak)
