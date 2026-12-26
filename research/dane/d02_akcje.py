"""Liczba akcji z SEC (frames): okładka 10-K / 10-Q (dei) kwartalnie i średnia rozwodniona roczna (us-gaap) -> akcje_sec.parquet; mapa ticker -> CIK -> mapa_cik.json"""
import json, time, urllib.request, pandas as pd
H = {"User-Agent": "research kontakt@example.com"}
def g(u):
    for p in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=120).read())
        except Exception as e: time.sleep(3 * (p + 1))
    return None
rows = []
for y in range(2010, 2027):
    for q in (1, 2, 3, 4):
        d = g(f"https://data.sec.gov/api/xbrl/frames/dei/EntityCommonStockSharesOutstanding/shares/CY{y}Q{q}I.json")
        if d: rows += [(x['cik'], x['entityName'], x['end'], x['val'], 'dei') for x in d['data']]
        time.sleep(0.15)
    print(y, len(rows), flush=True)
for y in range(2009, 2026):
    d = g(f"https://data.sec.gov/api/xbrl/frames/us-gaap/WeightedAverageNumberOfDilutedSharesOutstanding/shares/CY{y}.json")
    if d: rows += [(x['cik'], x['entityName'], x['end'], x['val'], 'wad') for x in d['data']]
    time.sleep(0.15)
df = pd.DataFrame(rows, columns=['cik', 'nazwa', 'end', 'val', 'zrodlo']).drop_duplicates(['cik', 'end', 'zrodlo'])
df.to_parquet('akcje_sec.parquet', index=False)
ct = g("https://www.sec.gov/files/company_tickers.json")
json.dump({v['ticker'].upper(): v['cik_str'] for v in ct.values()}, open('mapa_cik.json', 'w'))
print('KONIEC', len(df), len(ct), flush=True)
