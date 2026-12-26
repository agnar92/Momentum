"""Splity (EODHD /splits) dla wszystkich tickerów z cenami -> splity.parquet (t, data, mnoznik: nowe akcje na 1 starą)"""
import os, json, time, urllib.request, concurrent.futures as cf, pandas as pd
K = os.environ['EODHD_API_KEY']
T = sorted(pd.read_parquet('ceny_m.parquet')['t'].unique()); print('tickerów:', len(T), flush=True)
def pob(t):
    u = f"https://eodhd.com/api/splits/{t}.US?from=2006-01-01&api_token={K}&fmt=json"
    for p in range(6):
        try:
            out = []
            for r in json.loads(urllib.request.urlopen(u, timeout=60).read()):
                a, b = r['split'].split('/'); out.append((t, r['date'], float(a) / float(b)))
            return out
        except Exception: time.sleep(2 * (p + 1))
    return None
w, brak = [], []
with cf.ThreadPoolExecutor(16) as ex:
    for t, r in zip(T, ex.map(pob, T)):
        if r is None: brak.append(t)
        else: w += r
pd.DataFrame(w, columns=['t', 'data', 'mnoznik']).to_parquet('splity.parquet', index=False); print('KONIEC', len(w), 'brak', len(brak), flush=True)
