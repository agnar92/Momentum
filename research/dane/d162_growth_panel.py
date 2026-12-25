"""Etap 185: surowe pozycje potrzebne do stylów S&P (zysk, przychody, akcje, kapitał; dziś i 1-3 lata wcześniej) dla 500 największych, wszystkie sektory -> styl185.parquet."""
import numpy as np, pandas as pd, multiprocessing as mp, warnings; warnings.filterwarnings('ignore')
import d117_stan as S, d102_sec_wszystko as Q
U = pd.read_parquet('uniwersum178.parquet').drop_duplicates(['rok', 't']); U = U[U.r2 <= 500]
F = S.wczytaj(); SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: (((g.data - S.B).dt.days).values, g.mnoznik.values) for t, g in SP.groupby('t')}
DATY = [d for d in (pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) for y in range(2012, 2027) for m in (1, 3, 6, 9)) if d <= pd.Timestamp('2026-10-31')]
def licz(z):
    t, cik, lata = z; G = [F[c] for c in (Q.DOD.get(t) or [cik]) if c in F]; out = []
    if not G: return []
    g = pd.concat(G); g = g[g.k.isin(['ni', 'rev', 'wad', 'eq'])]
    for D in DATY:
        if D.year not in lata: continue
        dn = S.dni(D); h = g[(g.f <= dn) & (g.e > dn - 5 * 366)]
        if h.empty: continue
        if t in SPL:
            w = (h.k == 'wad').values; f = h.f.values[w]; mn = np.ones(len(f))
            for d_, x in zip(*SPL[t]):
                if d_ <= dn: mn[f < d_] *= x
            h = h.copy(); h.loc[h.k == 'wad', 'val'] *= mn
        K = S.stan(h, dn); e0 = S.ostatni(K)
        if not (e0 == e0) or dn - e0 > 480: continue
        r = dict(D=D, t=t, eq0=S.bilans(K, 'eq', e0))
        for i in range(4): e = e0 - 365.25 * i; r |= {f'ni{i}': S.strumien(K, 'ni', e), f'rev{i}': S.strumien(K, 'rev', e), f'wad{i}': S.akcje(K, e)}
        out.append(r)
    return out
if __name__ == '__main__':
    with mp.Pool() as p: r = [x for l in p.map(licz, [(t, int(c), set(g.rok)) for (t, c), g in U.groupby(['t', 'cik'])], 4) for x in l]
    d = pd.DataFrame(r); d.to_parquet('styl185.parquet', index=False, compression='zstd'); s = d[d.D.dt.month == 1]; print(d.shape); print(s.groupby(s.D.dt.year)[['eq0', 'ni0', 'ni3', 'ni2', 'rev0', 'rev3', 'rev2', 'wad0', 'wad3', 'wad2']].agg(lambda x: x.notna().sum()).assign(n=s.groupby(s.D.dt.year).size()).to_string())
