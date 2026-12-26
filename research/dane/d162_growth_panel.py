"""Etap 185-187: pozycje do stylów S&P (zysk, przychody, akcje, kapitał; dziś i 1-3 lata wcześniej) dla 1000 największych, wszystkie sektory -> styl185.parquet (r2 <= 500) i styl187.parquet (501-1000).
Poprawione w etapie 187: przychody liczone osobno dla każdego tagu (bez mieszania brutto z netto), a późniejsze podanie kwoty < 40 % wcześniejszej (segment, przejęta firma) jest pomijane. g1-g3 = przychody dziś ÷ n lat temu z tego samego tagu."""
import numpy as np, pandas as pd, multiprocessing as mp, warnings; warnings.filterwarnings('ignore')
import d117_stan as S, d102_sec_wszystko as Q
U = pd.read_parquet('uniwersum178.parquet').drop_duplicates(['rok', 't']); UW = U; U = U[U.r2 <= 500]
def fakty():
    d = pd.read_parquet('sec_czyste177.parquet', filters=[('k', 'in', ['ni', 'rev', 'wad', 'eq'])]); d = d[d.cik.isin(set(UW.cik) | {c for l in Q.DOD.values() for c in l})]; n = lambda s: ((s - S.B).dt.days).astype(float)
    return {c: g[['k', 'pr', 's', 'e', 'f', 'val']] for c, g in d.assign(s=n(d.start), e=n(d.end), f=n(d.filed)).groupby('cik')}
F = {}; SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: (((g.data - S.B).dt.days).values, g.mnoznik.values) for t, g in SP.groupby('t')}
DATY = [d for d in (pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) for y in range(2012, 2027) for m in (1, 3, 6, 9)) if d <= pd.Timestamp('2026-10-31')]
def tag(h):
    """Fakty jednego tagu -> (s, e, wartość): najnowsza, chyba że < 40 % największej podanej dla tego okresu."""
    h = h.sort_values('f', ascending=False, kind='stable'); mx = h.groupby(['s', 'e']).val.transform('max'); h = h[h.val >= .4 * mx].drop_duplicates(['s', 'e']); return h.sort_values('e')[['s', 'e', 'val']].values
def przychody(h, e0):
    T = {p: tag(g) for p, g in h.groupby('pr')}; M = {p: [S.strumien({'rev': a}, 'rev', e0 - 365.25 * i) for i in range(4)] for p, a in T.items()}; o = {}
    for i in range(4):
        v = [M[p][i] for p in M if p < 5 and M[p][i] == M[p][i]] or [M[p][i] for p in M if M[p][i] == M[p][i]]; o[f'rev{i}'] = max(v) if v else np.nan
    for n in (1, 2, 3):   # wzrost z jednego tagu, który obejmuje co najmniej połowę przychodów; inaczej z sum
        c = [(M[p][0], M[p][n]) for p in M if M[p][0] > 0 and M[p][n] > 0 and M[p][0] >= .5 * o['rev0']]; o[f'g{n}'] = max(c)[0] / max(c)[1] if c else (o['rev0'] / o[f'rev{n}'] if o['rev0'] > 0 and o[f'rev{n}'] > 0 else np.nan)
    return o
def licz(z):
    t, cik, lata = z; G = [F[c] for c in (Q.DOD.get(t) or [cik]) if c in F]; out = []
    if not G: return []
    g = pd.concat(G)
    for D in DATY:
        if D.year not in lata: continue
        dn = S.dni(D); h = g[(g.f <= dn) & (g.e > dn - 5 * 366)]
        if h.empty: continue
        if t in SPL:
            w = (h.k == 'wad').values; f = h.f.values[w]; mn = np.ones(len(f))
            for d_, x in zip(*SPL[t]):
                if d_ <= dn: mn[f < d_] *= x
            h = h.copy(); h.loc[h.k == 'wad', 'val'] *= mn
        K = S.stan(h[h.k != 'rev'], dn) if (h.k == 'rev').sum() == 0 else S.stan(h, dn); e0 = S.ostatni(K)
        if not (e0 == e0) or dn - e0 > 480: continue
        r = dict(D=D, t=t, eq0=S.bilans(K, 'eq', e0), **przychody(h[h.k == 'rev'], e0))
        for i in range(4): e = e0 - 365.25 * i; r |= {f'ni{i}': S.strumien(K, 'ni', e), f'wad{i}': S.akcje(K, e)}
        out.append(r)
    return out
if __name__ == '__main__':
    F.update(fakty())
    with mp.Pool() as p: r = [x for l in p.map(licz, [(t, int(c), set(g.rok)) for (t, c), g in UW.groupby(['t', 'cik'])], 4) for x in l]
    d = pd.DataFrame(r); d['rok'] = d.D.dt.year; d = d.merge(UW[['rok', 't', 'r2']], on=['rok', 't']); d[d.r2 <= 500].drop(columns=['rok', 'r2']).to_parquet('styl185.parquet', index=False, compression='zstd'); d[d.r2 > 500].drop(columns=['rok', 'r2']).to_parquet('styl187.parquet', index=False, compression='zstd')
    m = (d.rev1 < .5 * d.rev0) & (d.rev1 < .5 * d.rev2) | (d.rev2 < .5 * d.rev1) & (d.rev2 < .5 * d.rev3); print(d.shape, 'dołek w serii %', round(m.mean() * 100, 2), 'pokrycie g3', round(d.g3.notna().mean(), 3)); print(d[d.t.isin(['CHD', 'MA']) & (d.D == '2026-09-30')][['t', 'rev0', 'rev1', 'rev2', 'rev3', 'g3']].to_string())
