"""Etap 174: pełne roczne fakty SEC (10-K) dla uniwersum + brakujące duże spółki -> sec_roczne174.parquet; uzupełnienie uniwersum -> uniwersum174.parquet."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd, numpy as np, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
H = {"User-Agent": "research kontakt@example.com"}
DOD = {'GOOGL': [1652044, 1288776], 'V': [1403161], 'DIS': [1001039, 1744489], 'AVGO': [1730168, 1649338, 1441634], 'PCLN_old': [1075531], 'UTX': [101829], 'ESRX': [1532063, 885721], 'BRCM': [1054374], 'CELG': [816284], 'RHT': [1087423], 'AGN': [1578845, 884629],
       'AGN_old': [850693], 'SNDK_old': [1000180], 'STZ': [16918], 'DELL': [1571996], 'MRVL': [1058057, 1835632], 'WBA': [1618921, 104207], 'TWTR': [1418091], 'CERN': [804753], 'XLNX': [743988], 'SQ': [1512673], 'ROKU': [1428439], 'CVNA': [1690820], 'CRWD': [1535527],
       'TWLO': [1447669], 'WDAY': [1327811], 'LYFT': [1759509], 'OKTA': [1660134], 'PINS': [1506293], 'MDB': [1441816], 'TEAM': [1650372], 'FISV_old': [798354], 'FISV': [798354], 'FI': [798354], 'DTV_old': [1465112], 'KRFT': [1545158], 'GMCR': [909954], 'HZNP': [1492426],
       'ZNGA': [1439404], 'MYL': [1623613, 69499], 'PCYC': [949699], 'FIT': [1447599], 'FEYE': [1370880], 'FDC': [883980], 'DATA': [1303652], 'ULTI_old': [1016125], 'LO': [1424847], 'VIAC': [813828], 'ANTM': [], 'GM': [1467858]}
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK') & (U.rok >= 2012)].copy(); U = U[~U.t.str.contains('-W')]; U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
baza = sorted(int(c) for c in U[U.r2 <= 500].cik.unique()); dod = sorted({c for l in DOD.values() for c in l}); CIKS = sorted(set(baza) | set(dod))
T = dict(rev=['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet'], gp=['GrossProfit'], koszt=['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold', 'CostOfServices'],
    sga=['SellingGeneralAndAdministrativeExpense'], sm=['SellingAndMarketingExpense', 'SellingExpense'], ga=['GeneralAndAdministrativeExpense'], rd=['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'], ebit=['OperatingIncomeLoss'],
    ni=['NetIncomeLoss', 'ProfitLoss'], ocf=['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'], da=['DepreciationDepletionAndAmortization', 'DepreciationAmortizationAndAccretionNet', 'DepreciationAndAmortization', 'Depreciation'],
    capex=['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsForCapitalImprovements', 'PaymentsForProceedsFromProductiveAssets', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquireMachineryAndEquipment', 'PaymentsToAcquireOtherProductiveAssets'],
    sbc=['ShareBasedCompensation', 'AllocatedShareBasedCompensationExpense'], int=['InterestExpense', 'InterestExpenseDebt', 'InterestAndDebtExpense', 'InterestExpenseNonoperating'], pod=['IncomeTaxExpenseBenefit'], przed=['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
    bb=['PaymentsForRepurchaseOfCommonStock'], emi=['ProceedsFromIssuanceOfCommonStock', 'ProceedsFromStockOptionsExercised'], dyw=['PaymentsOfDividendsCommonStock', 'PaymentsOfDividends'], akt=['Assets'], ao=['AssetsCurrent'], zkr=['LiabilitiesCurrent'], zob=['Liabilities'],
    eq=['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], cash=['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'], inw=['ShortTermInvestments', 'MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent', 'AvailableForSaleSecuritiesCurrent'],
    dlt=['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations', 'LongTermDebt', 'LongTermNotesPayable', 'SeniorLongTermNotes'], dkr=['LongTermDebtCurrent', 'DebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent', 'ShortTermBorrowings'], zap=['InventoryNet'], nal=['AccountsReceivableNetCurrent', 'ReceivablesNetCurrent'], gw=['Goodwill'], re=['RetainedEarningsAccumulatedDeficit'], ppe=['PropertyPlantAndEquipmentNet'],
    wad=['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfSharesOutstandingBasic'])
INV = {t: (k, i) for k, l in T.items() for i, t in enumerate(l)}; INST = {'akt', 'ao', 'zkr', 'zob', 'eq', 'cash', 'inw', 'dlt', 'dkr', 'zap', 'nal', 'gw', 're', 'ppe'}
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
        if tag not in INV: continue
        k, pr = INV[tag]; u = g['units'].get('shares' if k == 'wad' else 'USD', [])
        for x in u:
            if not str(x.get('form', '')).startswith('10-K'): continue
            if k not in INST and not (x.get('start') and 340 <= (pd.Timestamp(x['end']) - pd.Timestamp(x['start'])).days <= 390): continue
            out.append((c, k, pr, x['end'], float(x['val']), x['filed']))
    return out
# Alphabet i Visa podają liczbę akcji tylko osobno dla klas (brak w companyfacts) -> przybliżona łączna liczba akcji (mln, stan na styczeń, przed późniejszymi splitami)
RECZNE = {'GOOGL': {2012: 323, 2013: 330, 2014: 336, 2015: 680, 2016: 688, 2017: 691, 2018: 695, 2019: 695, 2020: 688, 2021: 675, 2022: 662, 2023: 12850},
          'V': {2012: 690, 2013: 665, 2014: 637, 2015: 615, 2016: 2430, 2017: 2390, 2018: 2330, 2019: 2250, 2020: 2220, 2021: 2190, 2022: 2150, 2023: 2090, 2024: 2040, 2025: 1970, 2026: 1920}}
if __name__ == '__main__':
    if not os.path.exists('sec_roczne174.parquet'):
        w, brak, pusto = [], [], []
        with cf.ThreadPoolExecutor(4) as ex:
            for c, r in zip(CIKS, ex.map(pob, CIKS)):
                if r is None: brak.append(c)
                else:
                    w += r
                    if not r: pusto.append(c)
        d = pd.DataFrame(w, columns=['cik', 'k', 'pr', 'end', 'val', 'filed']); d['end'] = pd.to_datetime(d.end); d['filed'] = pd.to_datetime(d.filed)
        d = d.sort_values('filed').drop_duplicates(['cik', 'k', 'pr', 'end', 'val'], keep='first'); d.to_parquet('sec_roczne174.parquet', index=False); print('CIK', len(CIKS), 'wiersze', len(d), 'nieudane', brak, 'puste', pusto)
    d = pd.read_parquet('sec_roczne174.parquet')
    P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); rows = []
    wa = d[d.k == 'wad']; mam = set(zip(U.rok, U.cik.astype(int)))
    SIC = {'GOOGL': 7370, 'V': 7389, 'DIS': 7990, 'AVGO': 3674}
    for y in range(2012, 2027):
        D = pd.Timestamp(y, 1, 31); b = P[P.ym == pd.Period(f'{y}-01', 'M')].drop_duplicates('t').set_index('t'); done = set()
        for t, cs in DOD.items():
            if t not in b.index or any((y, c) in mam for c in cs) or tuple(cs) in done: continue
            if y in RECZNE.get(t, {}):
                sh = RECZNE[t][y] * 1e6; c0 = next(c for c in cs if ((d.cik == c) & (d.filed <= D)).any()); rows.append(dict(rok=y, t=t, cik=c0, cena=b.close[t], akcje=sh, kap=b.close[t] * sh, obrot=b.vol[t] * b.close[t], sic=SIC.get(t), dod=True)); done.add(tuple(cs)); continue
            g = wa[wa.cik.isin(cs) & (wa.filed <= D) & (wa.end > D - pd.Timedelta(days=560))].sort_values(['end', 'filed', 'pr'], ascending=[True, True, False])
            if not len(g): continue
            x = g[g.end == g.end.max()].sort_values('pr').iloc[0]; s = SP[(SP.t == t) & (SP.data > x.filed) & (SP.data <= D)].mnoznik.prod()
            pr = b.close[t]; kap = pr * x.val * s
            if b.vol[t] * pr < 0.001 * kap or kap < 1e9: print('odrzucone', y, t, kap); continue
            rows.append(dict(rok=y, t=t, cik=x.cik, cena=pr, akcje=x.val * s, kap=kap, obrot=b.vol[t] * pr, sic=SIC.get(t), dod=True)); done.add(tuple(cs))
    N = pd.DataFrame(rows); X = pd.concat([U.assign(dod=False), N]); 
    for ts, m, ys in ((['ONC', 'BGNE'], 1 / 13, None), (['ZLAB'], .1, None), (['SHPG'], 1 / 3, None), (['ON'], .1, range(2012, 2015)), (['MA'], 10, (2014, 2015))): X.loc[X.t.isin(ts) & (True if ys is None else X.rok.isin(list(ys))), ['akcje', 'kap']] *= m   # ADS / splity
    zle = ((X.obrot < 0.005 * X.kap) & ~X.t.isin(['JHX', 'FLUT', 'GRPN', 'CCO'])) | X.t.isin(['ATCX_old', 'GTXI', 'LLIT', 'MMAT', 'ORN', 'RCEL', 'RENN', 'RPTP', 'SBSA', 'SGU', 'HMHC', 'GSAT', 'YELL', 'BXRX']) | ((X.t == 'DNA') & (X.rok == 2025)) | ((X.t == 'SPR') & (X.rok == 2014))   # błędna liczba akcji
    print('usunięte błędne', int((zle & (X.r2 <= 500)).sum())); X = X[~zle]; X['r2'] = X.groupby('rok')['kap'].rank(ascending=False, method='first'); X = X[X.r2 <= 500]; X['sic'] = pd.to_numeric(X.sic, errors='coerce'); X.drop(columns=['rank', 'k10', 'wyk']).to_parquet('uniwersum174.parquet', index=False)
    q = X[X.dod]; print('dodane wg lat', q.groupby('rok').size().to_dict())
    for y in (2012, 2014, 2017, 2020, 2023, 2026): print(y, [(r.t, round(r.kap / 1e9)) for r in X[X.rok == y].nsmallest(60, 'r2').itertuples()])
