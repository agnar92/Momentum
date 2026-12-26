"""Pobranie miesięcznych świec OHLC (EODHD) od 1990 dla wszystkich spółek z symbole.json, także wycofanych. Wynik: ceny_m_1990.parquet.
Uruchom PO reaktywacji subskrypcji EODHD (test: curl .../api/eod/AAPL.US?api_token=$EODHD_API_KEY zwraca JSON, nie 401). Po pobraniu od razu `git add` + commit + push."""
import os, sys, json, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
K = os.environ['EODHD_API_KEY']
try: urllib.request.urlopen(f'https://eodhd.com/api/eod/AAPL.US?period=m&from=2024-01-01&api_token={K}&fmt=json', timeout=30)
except urllib.error.HTTPError as e: sys.exit(f'EODHD odpowiada {e.code} — subskrypcja nieaktywna, nic nie pobrano')
SYM = json.load(open('symbole.json')); print('symbole:', len(SYM), flush=True)
def pob(x):
    u = f"https://eodhd.com/api/eod/{x['Code']}.US?period=m&from=1990-01-01&api_token={K}&fmt=json"
    for p in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=60).read())
            return [(x['Code'], r['date'], r['open'], r['high'], r['low'], r['close'], r['adjusted_close'], r['volume']) for r in d]
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(2 * (p + 1))
        except Exception: time.sleep(2 * (p + 1))
    return None
w, brak = [], []; t0 = time.time()
with cf.ThreadPoolExecutor(24) as ex:
    fs = {ex.submit(pob, x): x['Code'] for x in SYM}
    for i, f in enumerate(cf.as_completed(fs)):
        r = f.result(); (brak.append(fs[f]) if r is None else w.extend(r))
        if i % 1000 == 0: print(i, len(w), round(time.time() - t0), 's', flush=True)
df = pd.DataFrame(w, columns=['t', 'data', 'open', 'high', 'low', 'close', 'adj', 'vol']); df.to_parquet('ceny_m_1990.parquet', index=False)
json.dump(brak, open('ceny_m_1990_brak.json', 'w')); print('KONIEC', len(df), 'bez odpowiedzi:', len(brak))
