"""Etap 180: pobranie danych (część = argument): kursy | sec | analitycy | short. Zapis w katalogu E180."""
import os, sys, json, time, urllib.request, urllib.error, concurrent.futures as cf, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); E = os.environ['E180']; os.makedirs(E, exist_ok=True)
import d102_sec_wszystko as Q, d121_uniwersum  # noqa: F401
def lista():
    U = pd.read_parquet('uniwersum178.parquet'); S = pd.read_parquet('uniwersum.parquet'); S = S[(S.rok == 2026) & (S.kap >= 1e9) & (S.obrot >= .005 * S.kap)]
    return pd.concat([U[['t', 'cik', 'rok']], S[['t', 'cik', 'rok']]]).sort_values('rok').drop_duplicates('t', keep='last').assign(cik=lambda x: x.cik.astype(int))
def get(u, surowe=False):
    for p in range(6):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers=Q.H), timeout=60).read(); return b if surowe else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code in (404, 403): return None
            time.sleep(2 * (p + 1))
        except Exception: time.sleep(2 * (p + 1))
def kursy():
    import yfinance as yf
    T = list(lista().t); C, V = [], []
    for i in range(0, len(T), 150):
        d = yf.download([t.replace('.', '-') for t in T[i:i + 150]] + ['SPY'], start='2012-01-01', auto_adjust=True, progress=False); d = d.loc[:, ['Close', 'Volume']].dropna(axis=1, how='all').astype('float32')
        c, v = d['Close'], d['Volume']; k = [x for x in c.columns if i == 0 or x != 'SPY']; C.append(c[k]); V.append(v[k]); print(i, sum(x.shape[1] for x in C), flush=True)
    pd.concat(C, axis=1).to_pickle(f'{E}/c.pkl'); pd.concat(V, axis=1).to_pickle(f'{E}/v.pkl')
def sec():
    L = lista(); ck = dict(zip(L.t, L.cik)); out = []
    def jed(c):
        d = get(f'https://data.sec.gov/submissions/CIK{c:010d}.json')
        if not d: return []
        cz = [d['filings']['recent']] + [x for x in (get('https://data.sec.gov/submissions/' + f['name']) for f in d['filings'].get('files', []) if f['filingTo'] >= '2012-06-01') if x]
        return [(c, a[:19], fm, it, ac, pd_) for x in cz for a, fm, it, ac, pd_ in zip(x['acceptanceDateTime'], x['form'], x['items'], x['accessionNumber'], x['primaryDocument']) if a >= '2012-06-01' and fm in ('8-K', '6-K', '8-K/A')]
    with cf.ThreadPoolExecutor(4) as ex:
        for i, r in enumerate(ex.map(jed, sorted(set(ck.values())))): out += r; (i % 500 == 0) and print(i, len(out), flush=True)
    pd.DataFrame(out, columns=['cik', 'czas', 'form', 'items', 'acc', 'doc']).to_parquet(f'{E}/8k.parquet', index=False)
def analitycy():
    import yfinance as yf
    T = [t for t in lista().t if not t.endswith(('_old', '_old1', '_old2'))]; a0, a1 = (int(x) for x in sys.argv[2:4]); T = T[a0:a1]; A, G = [], []   # część listy: od do
    def jed(t):
        a = g = None; x = yf.Ticker(t.replace('.', '-'))
        for p in range(3):
            try: g = x.upgrades_downgrades; break
            except Exception: time.sleep(3 * (p + 1))
        for p in range(3):
            try: a = x.get_earnings_dates(limit=60); break
            except Exception: time.sleep(3 * (p + 1))
        return t, a, g
    with cf.ThreadPoolExecutor(6) as ex:
        for i, (t, a, g) in enumerate(ex.map(jed, T)):
            if a is not None and len(a): a = a.reset_index(); a.columns = ['data', 'prognoza', 'wynik', 'niesp'][:a.shape[1]] if a.shape[1] <= 4 else list(a.columns); a['data'] = pd.to_datetime(a.iloc[:, 0], utc=True); A.append(a.iloc[:, :4].assign(t=t))
            if g is not None and len(g): G.append(g.reset_index().assign(t=t))
            if i % 200 == 0: print(i, len(A), len(G), flush=True)
            if i % 600 == 599 or i == len(T) - 1: pd.concat(A).to_pickle(f'{E}/eps_{a0}.pkl'); pd.concat(G).to_pickle(f'{E}/rek_{a0}.pkl')
def short():
    out = []; D = [f'{y}{m:02d}{d:02d}' for y in range(2018, 2027) for m in range(1, 13) for d in (15, 14, 13, 28, 29, 30, 31, 27, 26)]
    def jed(d):
        b = get(f'https://cdn.finra.org/equity/otcmarket/biweekly/shrt{d}.csv', True)
        if not b: return None
        import io; x = pd.read_csv(io.StringIO(b.decode('latin-1').replace('"', '')), sep='|', dtype=str, quoting=3, on_bad_lines='skip'); return x[['symbolCode', 'currentShortPositionQuantity', 'daysToCoverQuantity', 'marketClassCode']].assign(d=d)
    with cf.ThreadPoolExecutor(6) as ex: out = [x for x in ex.map(jed, D) if x is not None]
    z = pd.concat(out); T = set(lista().t); z = z[z.symbolCode.isin(T)]; z.to_parquet(f'{E}/short.parquet', index=False); print('short', len(z), z.d.nunique(), z.d.min())
def rekom():
    import yfinance as yf
    e = pd.concat([pd.read_pickle(f'{E}/{f}') for f in os.listdir(E) if f.startswith('eps_')]); m = set(pd.concat([pd.read_pickle(f'{E}/{f}')[['t']] for f in os.listdir(E) if f.startswith('rek_')]).t); T = sorted(set(e.t) - m); G = []; print('brakuje', len(T), flush=True)
    def jed(t):
        for p in range(5):
            try:
                g = yf.Ticker(t.replace('.', '-')).upgrades_downgrades
                if g is not None and len(g): return g.reset_index().assign(t=t)
            except Exception: pass
            time.sleep(1.5 * (p + 1))
    with cf.ThreadPoolExecutor(4) as ex:
        for i, g in enumerate(ex.map(jed, T)):
            if g is not None: G.append(g)
            if i % 100 == 0 and G: print(i, len(G), flush=True); pd.concat(G).to_pickle(f'{E}/rek_dod.pkl')
    pd.concat(G).to_pickle(f'{E}/rek_dod.pkl')
if __name__ == '__main__': globals()[sys.argv[1]](); print('KONIEC', sys.argv[1])
