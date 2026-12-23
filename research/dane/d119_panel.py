"""Etap 177: surowe pozycje (lata 0..5 wstecz) dla każdej spółki z listy na każdy dzień decyzji (koniec I/IV/VII/X) -> panel177.parquet."""
import numpy as np, pandas as pd, multiprocessing as mp, sys, warnings; warnings.filterwarnings('ignore')
import d117_stan as S, d102_sec_wszystko as Q, d121_uniwersum
U = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else 'uniwersum177.parquet').drop_duplicates(['rok', 't'])
F = S.wczytaj(); SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: (((g.data - S.B).dt.days).values, g.mnoznik.values) for t, g in SP.groupby('t')}
DATY = [pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) for y in range(2011, 2027) for m in (1, 4, 7, 10)]
def licz(z):
    t, cik, lata = z; cs = Q.DOD.get(t) or [cik]; G = [F[c] for c in cs if c in F]
    if not G: return []
    g = pd.concat(G); out = []
    for D in DATY:
        y = max(D.year, 2012)
        if y not in lata: continue
        dn = S.dni(D); h = g[g.f <= dn]; h = h[h.e > dn - 6.6 * 366]
        if h.empty: continue
        if t in SPL:   # liczba akcji przeliczona o splity po złożeniu raportu
            sd, m = SPL[t]; w = (h.k == 'wad').values
            if w.any():
                f = h.f.values[w]; mn = np.ones(len(f))
                for d_, x in zip(sd, m):
                    if d_ <= dn: mn[f < d_] *= x
                h = h.copy(); h.loc[h.k == 'wad', 'val'] *= mn
        K = S.stan(h, dn); e0 = S.ostatni(K)
        if not (e0 == e0) or dn - e0 > 480: continue
        r = dict(rok=y, D=D, t=t, cik=cik, wiek=dn - e0)
        for i in range(6):
            w = S.migawka(K, e0 - 365.25 * i)
            r.update({f'{k}{i}': v for k, v in w.items()})
        out.append(r)
    return out
if __name__ == '__main__':
    Z = [(t, int(c), set(g.rok)) for (t, c), g in U.groupby(['t', 'cik'])]
    with mp.Pool() as p: r = [x for l in p.map(licz, Z, 4) for x in l]
    d = pd.DataFrame(r); d.to_parquet('panel177.parquet', index=False, compression='zstd'); print(d.shape, d[d.D.dt.month == 1].groupby(d.D.dt.year).size().to_dict())
