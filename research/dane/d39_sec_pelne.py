"""Etap 148: pełne fakty SEC (10-K i 10-Q, z datami złożenia) dla spółek 10-K z uniwersum -> sec_pelne.parquet.
Tagi: przychody, EBIT, odsetki, zysk, EPS rozwodniony, CFO, skup akcji, aktywa, aktywa obrotowe, zobowiązania (krótko i ogółem), dług, kapitał."""
import json, time, urllib.request, concurrent.futures as cf, pandas as pd, numpy as np, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
H = {"User-Agent": "research kontakt@example.com"}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.rok >= 2014) & (U.rok <= 2026)]
CIKS = sorted(U.cik.unique()); print('CIK:', len(CIKS), flush=True)
T = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet'],
     'ebit': ['OperatingIncomeLoss'], 'int': ['InterestExpense', 'InterestExpenseDebt', 'InterestAndDebtExpense', 'InterestExpenseNonoperating'],
     'ni': ['NetIncomeLoss', 'ProfitLoss'], 'eps': ['EarningsPerShareDiluted'], 'ocf': ['NetCashProvidedByUsedInOperatingActivities'],
     'bb': ['PaymentsForRepurchaseOfCommonStock'], 'akt': ['Assets'], 'ao': ['AssetsCurrent'], 'zkr': ['LiabilitiesCurrent'], 'zob': ['Liabilities'],
     'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
     'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dlc': ['LongTermDebtCurrent'], 'dkr': ['DebtCurrent', 'ShortTermBorrowings', 'CommercialPaper']}
INV = {tag: k for k, v in T.items() for tag in v}
INST = {'akt', 'ao', 'zkr', 'zob', 'eq', 'dlt', 'dlc', 'dkr'}
def pob(c):
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json", headers=H), timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    out = []
    for tag, g in d.get('facts', {}).get('us-gaap', {}).items():
        k = INV.get(tag)
        if not k: continue
        for unit, lst in g['units'].items():
            if k == 'eps' and unit != 'USD/shares': continue
            if k != 'eps' and unit != 'USD': continue
            for x in lst:
                f = str(x.get('form', ''))
                if not (f.startswith('10-K') or f.startswith('10-Q')) or x['end'] < '2008-06-01': continue
                if k in INST: out.append((c, k, tag, None, x['end'], x['val'], x['filed'], f))
                else:
                    if not x.get('start'): continue
                    dn = (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days
                    if not (80 <= dn <= 100 or 170 <= dn <= 195 or 260 <= dn <= 285 or 350 <= dn <= 380): continue
                    out.append((c, k, tag, x['start'], x['end'], x['val'], x['filed'], f))
    return out
w, brak = [], []
with cf.ThreadPoolExecutor(8) as ex:
    for i, (c, r) in enumerate(zip(CIKS, ex.map(pob, CIKS))):
        if r is None: brak.append(c)
        else: w += r
        if i % 100 == 0: print(i, len(w), flush=True)
df = pd.DataFrame(w, columns=['cik', 'k', 'tag', 'start', 'end', 'val', 'filed', 'form'])
df.to_parquet('sec_pelne.parquet', index=False); print('KONIEC', len(df), 'brak', len(brak), flush=True)
