"""Pobranie miesięcznych cen (EODHD) dla wszystkich spółek zwykłych z NASDAQ / NYSE / NYSE MKT / AMEX, także wycofanych. Wynik: ceny_m.parquet (ticker, data, close, adj, vol)."""
import os, json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
K = os.environ['EODHD_API_KEY']
S = json.load(open('/tmp/symbole_us_delisted1.json'))
SYM = [x for x in S if x['Type'] == 'Common Stock' and x['Exchange'] in ('NASDAQ', 'NYSE', 'NYSE MKT', 'AMEX')]
json.dump(SYM, open('symbole.json', 'w'))
print('symbole:', len(SYM), flush=True)
def pob(x):
    u = f"https://eodhd.com/api/eod/{x['Code']}.US?period=m&from=2006-01-01&api_token={K}&fmt=json"
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=60).read())
            return [(x['Code'], r['date'], r['close'], r['adjusted_close'], r['volume']) for r in d]
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(2 * (p + 1))
        except Exception:
            time.sleep(2 * (p + 1))
    return None
wiersze, brak = [], []
t0 = time.time()
with cf.ThreadPoolExecutor(24) as ex:
    futs = {ex.submit(pob, x): x['Code'] for x in SYM}
    for i, f in enumerate(cf.as_completed(futs)):
        r = f.result()
        if r is None: brak.append(futs[f])
        else: wiersze += r
        if i % 1000 == 0: print(i, len(wiersze), round(time.time() - t0), 's', flush=True)
df = pd.DataFrame(wiersze, columns=['t', 'data', 'close', 'adj', 'vol'])
df.to_parquet('ceny_m.parquet', index=False)
json.dump(brak, open('ceny_brak.json', 'w'))
print('KONIEC', len(df), 'bez odpowiedzi:', len(brak), flush=True)
