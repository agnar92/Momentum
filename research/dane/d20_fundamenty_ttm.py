"""Kwartalne fundamenty z SEC companyfacts (10-Q i 10-K) do liczenia TTM: wszystkie okresy 3 / 6 / 9 / 12 mies. -> fundamenty_q.parquet (cik, k, tag, start, end, val, filed, dlugosc)"""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
CIKS = sorted(U[U.rank2 <= 600]['cik'].unique()); print('CIK:', len(CIKS), flush=True)
T = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet'], 'ni': ['NetIncomeLoss', 'ProfitLoss'],
     'ocf': ['NetCashProvidedByUsedInOperatingActivities'], 'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
     'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dkr': ['LongTermDebtCurrent', 'DebtCurrent', 'ShortTermBorrowings'], 'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest']}
INV = {tag: k for k, v in T.items() for tag in v}; INST = {'dlt', 'dkr', 'eq'}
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
            fm = str(x.get('form', ''))
            if not (fm.startswith('10-K') or fm.startswith('10-Q')): continue
            if k in INST: out.append((c, k, tag, None, x['end'], x['val'], x['filed'], 0)); continue
            if not x.get('start'): continue
            dn = (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days
            if 80 <= dn <= 100 or 170 <= dn <= 195 or 260 <= dn <= 285 or 350 <= dn <= 380: out.append((c, k, tag, x['start'], x['end'], x['val'], x['filed'], dn))
    return out
w, brak = [], []
with cf.ThreadPoolExecutor(8) as ex:
    for i, (c, r) in enumerate(zip(CIKS, ex.map(pob, CIKS))):
        if r is None: brak.append(c)
        else: w += r
        if i % 200 == 0: print(i, len(w), flush=True)
pd.DataFrame(w, columns=['cik', 'k', 'tag', 'start', 'end', 'val', 'filed', 'dlugosc']).to_parquet('fundamenty_q.parquet', index=False); print('KONIEC', len(w), 'brak', len(brak), flush=True)
