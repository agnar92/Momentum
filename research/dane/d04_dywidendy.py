"""Dywidendy (EODHD /div) dla spółek, które choć raz były w top 600 po kapitalizacji w styczniu 2012–2026 -> dywidendy.parquet"""
import os, json, time, urllib.request, concurrent.futures as cf, pandas as pd
K = os.environ['EODHD_API_KEY']
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); T = sorted(U[U['rank2'] <= 600]['t'].unique()); print('tickerów:', len(T), flush=True)
def pob(t):
    u = f"https://eodhd.com/api/div/{t}.US?from=2006-01-01&api_token={K}&fmt=json"
    for p in range(5):
        try: return [(t, r['date'], r.get('unadjustedValue') or r.get('value')) for r in json.loads(urllib.request.urlopen(u, timeout=60).read())]
        except Exception: time.sleep(2 * (p + 1))
    return None
w, brak = [], []
with cf.ThreadPoolExecutor(16) as ex:
    for t, r in zip(T, ex.map(pob, T)):
        if r is None: brak.append(t)
        else: w += r
df = pd.DataFrame(w, columns=['t', 'data', 'wartosc']); df.to_parquet('dywidendy.parquet', index=False); print('KONIEC', len(df), 'brak', len(brak), flush=True)
