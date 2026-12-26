"""Dociągnięcie cen aktywnych spółek (lista bez delisted=1) i ponowienie nieudanych; dopisanie do ceny_m.parquet i symbole.json"""
import os, json, time, urllib.request, concurrent.futures as cf, pandas as pd
K = os.environ['EODHD_API_KEY']
def lista():
    for p in range(8):
        try: return json.loads(urllib.request.urlopen(f"https://eodhd.com/api/exchange-symbol-list/US?api_token={K}&fmt=json", timeout=120).read())
        except Exception as e: print('lista', e, flush=True); time.sleep(20 * (p + 1))
act = lista()
SYM = json.load(open('symbole.json')); have = {x['Code'] for x in SYM}
nowe = [x for x in act if x['Type'] == 'Common Stock' and x['Exchange'] in ('NASDAQ', 'NYSE', 'NYSE MKT', 'AMEX') and x['Code'] not in have]
SYM += nowe; json.dump(SYM, open('symbole.json', 'w'))
P = pd.read_parquet('ceny_m.parquet'); jest = set(P['t'].unique())
do = [x for x in SYM if x['Code'] not in jest]
print('do pobrania:', len(do), 'w tym nowych aktywnych:', len(nowe), flush=True)
def pob(x):
    u = f"https://eodhd.com/api/eod/{x['Code']}.US?period=m&from=2006-01-01&api_token={K}&fmt=json"
    for p in range(6):
        try:
            return [(x['Code'], r['date'], r['close'], r['adjusted_close'], r['volume']) for r in json.loads(urllib.request.urlopen(u, timeout=60).read())]
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    return None
w, brak = [], []
with cf.ThreadPoolExecutor(16) as ex:
    for x, r in zip(do, ex.map(pob, do)):
        if r is None: brak.append(x['Code'])
        else: w += r
D = pd.concat([P, pd.DataFrame(w, columns=['t', 'data', 'close', 'adj', 'vol'])]); D.to_parquet('ceny_m.parquet', index=False)
print('KONIEC', len(D), D['t'].nunique(), 'brak', len(brak), flush=True)
