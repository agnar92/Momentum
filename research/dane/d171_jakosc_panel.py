"""Etap 188: gotówka operacyjna, zysk brutto, zysk operacyjny na dni wymiany -> jakosc188.parquet."""
import multiprocessing as mp
import d162_growth_panel as G_P, pandas as pd, d117_stan as S, d102_sec_wszystko as Q
F = {}; U = G_P.U; SUR = ['ni', 'ocf', 'gp', 'rev', 'koszt', 'ebit', 'przed', 'int']
def fakty():
    d = pd.read_parquet('sec_czyste177.parquet', filters=[('k', 'in', SUR)]); d = d[d.cik.isin(set(U.cik) | {c for l in Q.DOD.values() for c in l})]; n = lambda s: ((s - S.B).dt.days).astype(float); return {c: g[['k', 'pr', 's', 'e', 'f', 'val']] for c, g in d.assign(s=n(d.start), e=n(d.end), f=n(d.filed)).groupby('cik')}
def licz(z):
    t, cik, lata = z; G = [F[c] for c in (Q.DOD.get(t) or [cik]) if c in F]; o = []
    if not G: return []
    g = pd.concat(G)
    for D in G_P.DATY:
        if D.year not in lata: continue
        dn = S.dni(D); h = g[(g.f <= dn) & (g.e > dn - 1000)]
        if h.empty: continue
        K = S.stan(h, dn); e0 = S.ostatni(K)
        if not (e0 == e0) or dn - e0 > 480: continue
        K |= {k: G_P.tag(x) for k, x in ((k, h[(h.k == k) & (h.pr < 5)]) for k in ('koszt',)) if len(x)}; v = {k: S.strumien(K, k, e0) for k in SUR}; rv = G_P.przychody(h[h.k == 'rev'], e0)['rev0']
        gp = v['gp'] if v['gp'] == v['gp'] else rv - v['koszt']; eb = v['ebit'] if v['ebit'] == v['ebit'] else v['przed'] + (max(v['int'], 0) if v['int'] == v['int'] else 0); o.append(dict(D=D, t=t, ocf=v['ocf'], gp=gp, ebit=eb))
    return o
if __name__ == '__main__':
    F.update(fakty())
    with mp.Pool() as p: d = pd.DataFrame([x for l in p.map(licz, [(t, int(c), set(g.rok)) for (t, c), g in U.groupby(['t', 'cik'])], 4) for x in l])
    d.to_parquet('jakosc188.parquet', index=False, compression='zstd'); print('GOTOWE', d.shape, d.notna().mean().round(2).to_dict())
