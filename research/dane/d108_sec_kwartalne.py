"""Etap 175: fakty kwartalne i roczne SEC (10-Q, 10-K) -> sec_kwartalne175.parquet."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
import d102_sec_wszystko as Q
K_ = ['rev', 'ebit', 'ni', 'ocf', 'capex', 'pod', 'przed', 'int', 'akt', 'eq', 'cash', 'inw', 'dlt', 'dkr']; T = {k: list(Q.T[k]) for k in K_}
T['dlt'] += ['SeniorNotes', 'ConvertibleNotesPayableNoncurrent', 'ConvertibleLongTermNotesPayable', 'ConvertibleDebtNoncurrent', 'UnsecuredLongTermDebt', 'LongTermLineOfCredit', 'LongTermLoansPayable', 'OtherLongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities', 'DebtAndCapitalLeaseObligations', 'NotesPayable', 'ConvertibleNotesPayable']
T['dkr'] += ['CommercialPaper', 'NotesPayableCurrent', 'ConvertibleNotesPayableCurrent', 'SeniorNotesCurrent']; T['int'] += ['InterestPaidNet', 'InterestPaid']
INV = {t: (k, i) for k, l in T.items() for i, t in enumerate(l)}
def pob(c):
    for p in range(5):
        try: d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json", headers=Q.H), timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    return [(c, *INV[tag], x.get('start'), x['end'], float(x['val']), x['filed']) for tag, g in d.get('facts', {}).get('us-gaap', {}).items() if tag in INV for x in g['units'].get('USD', []) if str(x.get('form', '')).startswith(('10-K', '10-Q'))]
if __name__ == '__main__':
    w, brak = [], []; C = sorted(set(Q.CIKS))
    with cf.ThreadPoolExecutor(6) as ex:
        for c, r in zip(C, ex.map(pob, C)): brak.append(c) if r is None else w.extend(r)
    d = pd.DataFrame(w, columns=['cik', 'k', 'pr', 'start', 'end', 'val', 'filed'])
    for c in ('start', 'end', 'filed'): d[c] = pd.to_datetime(d[c])
    d = d.sort_values('filed').drop_duplicates(['cik', 'k', 'pr', 'start', 'end', 'val'], keep='first'); d.to_parquet('sec_kwartalne175.parquet', index=False, compression='zstd'); print(len(C), len(d), 'nieudane', brak)
