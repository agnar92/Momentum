"""Etap 177: surowe companyfacts SEC (bez wybierania tagów) dla szerokiej listy kandydatów -> katalog SUROWE (poza repo, można pobrać ponownie)."""
import json, gzip, os, sys, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import d102_sec_wszystko as Q
SUR = os.environ.get('SUROWE', '/tmp/surowe177'); os.makedirs(SUR, exist_ok=True)
def pob(c):
    f = f'{SUR}/{c}.json.gz'
    if os.path.exists(f): return 'ok'
    for p in range(6):
        try: d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json", headers=Q.H), timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code == 404: d = {'facts': {}}; break
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return 'blad'
    with gzip.open(f, 'wt') as g: json.dump(d.get('facts', {}), g)
    return 'ok'
def kandydaci():
    U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')]; r = U.groupby('rok')['kap'].rank(ascending=False, method='first')
    return sorted({int(c) for c in U[r <= 800].cik} | {int(c) for c in pd.read_parquet('uniwersum174.parquet').cik} | {c for l in Q.DOD.values() for c in l})
if __name__ == '__main__':
    C = kandydaci() if len(sys.argv) < 2 else [int(x) for x in sys.argv[1:]]; print('CIK', len(C), flush=True)
    with cf.ThreadPoolExecutor(5) as ex: w = list(ex.map(pob, C))
    print('nieudane', [c for c, x in zip(C, w) if x != 'ok'])
