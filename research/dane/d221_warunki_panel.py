"""Etap 222: przychody 0-5 lat wstecz, zysk, kapitał, dług, EBIT, FCF na koniec I / III / VI / IX, 1000 największych, tylko raporty złożone do dnia -> warunki222.parquet."""
import multiprocessing as mp, pandas as pd, numpy as np  # noqa: E401
import d162_growth_panel as G_P, d165_garp_panel as GP, d117_stan as S, d102_sec_wszystko as Q  # noqa: E401
F = {}; U = G_P.UW; KS = list(dict.fromkeys(['ni', 'ocf', 'capex', 'capex_wn', 'rev', 'ebit', 'przed', 'int', 'wad', 'akt', *GP.KL]))
def fakty():
    d = pd.read_parquet('sec_czyste177.parquet', filters=[('k', 'in', KS)]); d = d[d.cik.isin(set(U.cik) | {c for l in Q.DOD.values() for c in l})]; n = lambda s: ((s - S.B).dt.days).astype(float); return {c: g[['k', 'pr', 's', 'e', 'f', 'val']] for c, g in d.assign(s=n(d.start), e=n(d.end), f=n(d.filed)).groupby('cik')}
def rev6(h, e0):   # przychody dziś; wzrost 1 / 3 / 5 lat = iloczyn wzrostów rok do roku, każdy z jednego tagu (zmiana tagu w 2018 nie przerywa serii)
    M = {p: [S.strumien({'rev': G_P.tag(g)}, 'rev', e0 - 365.25 * i) for i in range(6)] for p, g in h.groupby('pr')}; v = [M[p][0] for p in M if p < 5 and M[p][0] == M[p][0]] or [M[p][0] for p in M if M[p][0] == M[p][0]]; o = {'rev0': max(v) if v else np.nan}; x = 1.; L = S.stan(h, 1e9); T = [S.strumien(L, 'rev', e0 - 365.25 * i) for i in range(6)]; tot = lambda i: T[i] if T[i] > 0 else max([M[p][i] for p in M if p < 5 and M[p][i] > 0] or [np.nan])
    for i in range(5):
        c = [(M[p][i], M[p][i + 1]) for p in M if M[p][i] > 0 and M[p][i + 1] > 0]; r = tot(i) / tot(i + 1); x *= max(c)[0] / max(c)[1] if c else r if .4 < r < 4 else np.nan   # brak wspólnego tagu: suma z największych pozycji
        if i + 1 in (1, 3, 5): o[f'g{i + 1}'] = x
    return o
def naklady(K, e):   # brak pełnych 12 mies. -> najdłuższy okres z ostatnich 400 dni przeliczony na rok; spółka bez nakładów w raportach (banki) -> 0
    for k in ('capex', 'capex_wn'):
        x = S.strumien(K, k, e)
        if x == x: return x
    g = K.get('capex', K.get('capex_wn')); n = None if g is None else g[:, 1] - g[:, 0]
    if g is None: return 0.
    u = (g[:, 1] > e - 400) & (g[:, 1] <= e + 12) & (n > 60) & (n < 400)
    if not u.any(): return np.nan
    g, n = g[u], n[u]; i = np.lexsort((g[:, 1], n))[-1]; return g[i, 2] * 365 / n[i]
def licz(z):
    t, cik, lata = z; G = [F[c] for c in (Q.DOD.get(t) or [cik]) if c in F]; o = []
    if not G: return []
    g = pd.concat(G); gr = g[g.k == 'rev']; g = g[g.k != 'rev']
    for D in G_P.DATY:
        if D.year not in lata or D.year < 2013: continue
        dn = S.dni(D); h = g[(g.f <= dn) & (g.e > dn - 1000)]; hr = gr[(gr.f <= dn) & (gr.e > dn - 7 * 366)]
        if h.empty: continue
        K = S.stan(h, dn); e0 = S.ostatni(K)
        if not (e0 == e0) or dn - e0 > 480: continue
        s = lambda k, e=e0: S.strumien(K, k, e); eq = S.bilans(K, 'eq', e0); dl = S.dlug(K, e0)[2]; ak = S.bilans(K, 'akt', e0); dl = 0. if dl != dl and eq > 0 and ak - eq < eq else dl; eb = s('ebit'); p, i = s('przed'), s('int'); eb = eb if eb == eb else p + (max(i, 0) if i == i else 0); o.append(dict(D=D, t=t, ni0=s('ni'), ni1=s('ni', e0 - 365.25), eq=eq, dlug=dl, ebit=eb, ocf=s('ocf'), capex=naklady(K, e0), **(rev6(hr, e0) if len(hr) else {})))
    return o
if __name__ == '__main__':
    F.update(fakty()); Z = [(t, int(c), set(g.rok)) for (t, c), g in U.groupby(['t', 'cik'])]; print(len(Z), flush=True)
    with mp.Pool() as p: d = pd.DataFrame([x for l in p.imap_unordered(licz, Z, 8) for x in l])
    d.to_parquet('warunki222.parquet', index=False, compression='zstd'); print('GOTOWE', d.shape); print(d.groupby(d.D.dt.year)[['g1', 'g3', 'g5', 'ni1', 'eq', 'dlug', 'ebit', 'ocf', 'capex']].agg(lambda s: round(s.notna().mean(), 2)).to_string()); print(d[(d.t.isin(['PANW', 'NVDA', 'MSFT'])) & (d.D == '2026-09-30')].T.to_string())
