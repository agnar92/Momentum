"""Etap 173: brakujące tagi capex z SEC companyfacts -> sec_capex.parquet (wszystkie zgłoszenia 10-K, okres roczny)."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK') & (U.rok >= 2012)].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); CIKS = sorted(U[U.r2 <= 500].cik.unique())
TAGS = ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsForCapitalImprovements', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquireMachineryAndEquipment',
        'PaymentsToAcquireOtherProductiveAssets', 'PaymentsForProceedsFromProductiveAssets', 'PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets']
def pob(c):
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(c):010d}.json", headers=H), timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    g = d.get('facts', {}).get('us-gaap', {})
    return [(c, 'capex', t, x['start'], x['end'], x['val'], x['filed']) for t in TAGS if t in g for x in g[t]['units'].get('USD', [])
            if str(x.get('form', '')).startswith('10-K') and x.get('start') and 340 <= (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days <= 390]
w, brak = [], 0
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(pob, CIKS):
        if r is None: brak += 1
        else: w += r
df = pd.DataFrame(w, columns=['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']); df.to_parquet('sec_capex.parquet', index=False); print('CIK', len(CIKS), 'wiersze', len(df), 'nieudane', brak); print(df.tag.value_counts().to_string())
