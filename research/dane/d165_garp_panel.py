"""Etap 186: dług, kapitał, aktywa i wynik operacyjny na dni wymiany (dopełnienie styl185.parquet) -> garp186.parquet."""
import multiprocessing as mp
from d162_growth_panel import *   # noqa: F403
KL = ['ni', 'eq', 'akt', 'int', 'd_ruch', 'd_nc', 'd_tot', 'd_all', 'c_conv', 'c_sen', 'c_note', 'c_unsec', 'c_sec', 'c_loc', 'c_loan', 'c_convt', 'k_all', 'k_lt', 'k_st', 'k_cp', 'k_inne']
def dl(z):
    t, cik, lata = z; G = [F[c] for c in (Q.DOD.get(t) or [cik]) if c in F]; out = []
    if not G: return []
    g = pd.concat(G); g = g[g.k.isin(KL)]
    for D in DATY:
        if D.year not in lata: continue
        dn = S.dni(D); h = g[(g.f <= dn) & (g.e > dn - 1000)]
        if h.empty: continue
        K = S.stan(h, dn); e0 = S.ostatni(K)
        if e0 == e0 and dn - e0 <= 480: out.append(dict(D=D, t=t, dlug=S.dlug(K, e0)[2], akt=S.bilans(K, 'akt', e0)))
    return out
if __name__ == '__main__':
    with mp.Pool() as p: d = pd.DataFrame([x for l in p.map(dl, [(t, int(c), set(g.rok)) for (t, c), g in U.groupby(['t', 'cik'])], 4) for x in l])
    d.to_parquet('garp186.parquet', index=False, compression='zstd'); print(d.shape, d.notna().mean().round(2).to_dict())
