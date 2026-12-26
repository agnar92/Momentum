"""Etap 180: treść komunikatów wynikowych (EX-99 z 8-K 2.02) przy zapłonach -> teksty.parquet z cechami słownymi."""
import re, html, time, urllib.request, urllib.error, concurrent.futures as cf, pandas as pd
import d102_sec_wszystko as Q
from w180 import K8, CIK, E
WZ = dict(podnosi=r'(rais|increas|boost|lift|rev(is)?es? up)\w*\s+(\w+\s+){0,4}(guidance|outlook|forecast|full[- ]year|fiscal year)|guidance (is )?raised|above (the high end|prior guidance)', obniza=r'(lower|reduc|withdr|cut)\w*\s+(\w+\s+){0,4}(guidance|outlook|forecast)', rekord=r'\brecord\b', portfel=r'\bbacklog\b|book[- ]to[- ]bill|remaining performance obligations|\bRPO\b', popyt=r'(strong|robust|accelerat\w+|unprecedented|exceptional|surging|growing|increas\w+)\s+(\w+\s+){0,2}demand|demand\s+(\w+\s+){0,3}(strong|robust|accelerat|exceed)', ai=r'\bAI\b|artificial intelligence|data center', przysp=r'\baccelerat\w+', ceny=r'(higher|increas\w+|favorable)\s+(\w+\s+){0,2}(pric\w+|average selling)', skup=r'repurchas\w+', przeszkody=r'headwind|challeng\w+|uncertain\w+|soft\w*\s+demand|weak\w*', niedobor=r'supply[- ]constrain\w+|capacity[- ]constrain\w+|sold out|tight supply')
def tekst(cik, acc):
    u = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc}.txt'
    for p in range(5):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers={**Q.H, 'Range': 'bytes=0-450000'}), timeout=60).read(450000).decode('latin-1'); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (p + 1))
        except Exception: time.sleep(3 * (p + 1))
    else: return None
    i = b.find('<TYPE>EX-99'); b = b[i if i > 0 else 0:]; j = b.find('</DOCUMENT>'); b = b[:j if j > 0 else None]
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b)))
if __name__ == '__main__':
    Z = pd.read_pickle(f'{E}/zaplony.pkl'); W = K8[K8.wyniki].groupby('cik'); zad = []
    for r in Z[Z.typ == 'wyniki'].itertuples():
        c = CIK[r.t]
        if c in W.groups:
            g = W.get_group(c); g = g[g.k.isin([r.k - 1, r.k])]
            if len(g): zad.append((r.t, r.k, c, g.acc.iloc[-1]))
    print('zadań', len(zad), flush=True)
    def jed(z):
        x = tekst(z[2], z[3])
        if not x or len(x) < 1500: return None
        n = len(x.split()); return dict(t=z[0], k=z[1], slow=n, **{'s_' + k: len(re.findall(w, x, re.I if k != 'ai' else 0)) / n * 1000 for k, w in WZ.items()}, poczatek=x[:1500])
    with cf.ThreadPoolExecutor(8) as ex: out = [r for r in ex.map(jed, zad) if r]
    pd.DataFrame(out).to_parquet(f'{E}/teksty.parquet', index=False); print('KONIEC teksty', len(out))
