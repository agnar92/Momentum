"""Etap 179: daty publikacji wyników (8-K, punkt 2.02) z SEC submissions i dzienne kursy (yfinance) -> reakcje179.parquet; przychody kwartalne z datą złożenia -> przychody179.parquet."""
import os, sys, json, gzip, time, urllib.request, concurrent.futures as cf, multiprocessing as mp, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '../..')
import d102_sec_wszystko as Q, d121_uniwersum  # noqa: F401
from momentum import fundamenty as FU
U = pd.read_parquet('uniwersum178.parquet'); SUR = os.environ['SUROWE']; TYG = pd.read_pickle(os.environ['TYG'])
def get(u):
    for p in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=Q.H), timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (p + 1))
        except Exception: time.sleep(2 * (p + 1))
def daty(c):
    d = get(f'https://data.sec.gov/submissions/CIK{c:010d}.json')
    if not d: return []
    cz = [d['filings']['recent']] + [x for x in (get('https://data.sec.gov/submissions/' + f['name']) for f in d['filings'].get('files', []) if f['filingTo'] >= '2011-06-01') if x]
    return [(c, a[:19]) for x in cz for a, fm, it in zip(x['acceptanceDateTime'], x['form'], x['items']) if fm == '8-K' and '2.02' in it and a >= '2011-06-01']
def przych(z):
    t, cik = z; cs = Q.DOD.get(t) or [cik]; out = []
    for c in cs:
        f = f'{SUR}/{c}.json.gz'
        if not os.path.exists(f): continue
        facts = json.load(gzip.open(f, 'rt')); ex = FU.wyciag(facts)
        if not ex.get('rev'): continue
        q = FU.polacz(ex['rev'], FU.kwartalne, not ex.get('rev_bank')); fl = {}
        for rows in ex['rev'].values():
            for r in rows: fl[r[1]] = min(fl.get(r[1], '9'), r[-1])
        out += [(t, e, float(v), fl.get(e)) for e, v in q.items() if fl.get(e)]
    return out
if __name__ == '__main__':
    P = U.sort_values('rok').drop_duplicates('t', keep='last')[['t', 'cik']]; P['cik'] = P.cik.astype(int)
    with mp.Pool() as p: r = [x for l in p.map(przych, list(P.itertuples(index=False, name=None)), 8) for x in l]
    pd.DataFrame(r, columns=['t', 'end', 'rev', 'filed']).drop_duplicates(['t', 'end']).to_parquet('przychody179.parquet', index=False); print('przychody', len(r), flush=True)
    T = [t for t in P.t if t in TYG]; ck = dict(zip(P.t, P.cik))
    with cf.ThreadPoolExecutor(5) as ex: D = {c: v for c, v in zip([ck[t] for t in T], ex.map(daty, [ck[t] for t in T]))}
    print('spółki z datami', sum(bool(v) for v in D.values()), flush=True)
    import yfinance as yf
    def pob(l): return yf.download([t.replace('.', '-') for t in l], start='2011-01-01', auto_adjust=True, progress=False)
    sp = yf.download('SPY', start='2011-01-01', auto_adjust=True, progress=False)['Close'].squeeze().pct_change(); wy = []
    for i in range(0, len(T), 100):
        d = pob(T[i:i + 100])
        for t in T[i:i + 100]:
            y = t.replace('.', '-')
            if y not in d['Close']: continue
            c = d['Close'][y].dropna(); v = d['Volume'][y].reindex(c.index)
            if len(c) < 80: continue
            r = c.pct_change() - sp.reindex(c.index); vx = v / v.rolling(50).mean().shift(1)
            for _, a in D.get(ck[t], []):
                a = pd.Timestamp(a) - pd.Timedelta(hours=5)   # UTC -> Nowy Jork (przybliżenie)
                k = c.index.searchsorted(a.normalize()); k += int(a.hour >= 16 and k < len(c) and c.index[k] == a.normalize())   # po sesji -> reakcja następnego dnia
                if 51 < k < len(c) - 1: wy.append((t, c.index[k + 1], float(r.iloc[k] + r.iloc[k + 1]), float(max(vx.iloc[k], vx.iloc[k + 1]))))
        print(i, len(wy), flush=True)
    pd.DataFrame(wy, columns=['t', 'data', 'reakcja', 'wolumen']).drop_duplicates(['t', 'data']).to_parquet('reakcje179.parquet', index=False)
