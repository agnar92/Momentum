"""SEC companyfacts: OperatingIncomeLoss, Assets, LiabilitiesCurrent (roczne, 10-K, PIT) -> fundamenty_roce.parquet"""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
CIKS = sorted(U[U.rank2 <= 600]['cik'].unique()); print('CIK:', len(CIKS), flush=True)
T = {'oper': ['OperatingIncomeLoss'], 'akt': ['Assets'], 'zkr': ['LiabilitiesCurrent']}; INV = {t: k for k, v in T.items() for t in v}
def pob(c):
    for p in range(5):
        try: d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json", headers=H), timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    out = []
    for tag, g in d.get('facts', {}).get('us-gaap', {}).items():
        k = INV.get(tag)
        if not k: continue
        for x in next(iter(g['units'].values()), []):
            if x.get('fp') != 'FY' or not str(x.get('form', '')).startswith('10-K'): continue
            if k == 'oper':
                if not x.get('start'): continue
                dn = (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days
                if dn < 340 or dn > 390: continue
            out.append((c, k, tag, x['end'], x['val'], x['filed']))
    return out
w, brak = [], []
with cf.ThreadPoolExecutor(8) as ex:
    for i, (c, r) in enumerate(zip(CIKS, ex.map(pob, CIKS))):
        if r is None: brak.append(c)
        else: w += r
        if i % 200 == 0: print(i, len(w), flush=True)
pd.DataFrame(w, columns=['cik', 'k', 'tag', 'end', 'val', 'filed']).to_parquet('fundamenty_roce.parquet', index=False); print('KONIEC', len(w), 'brak', len(brak), flush=True)
