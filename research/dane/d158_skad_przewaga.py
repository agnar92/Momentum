"""Etap 182 F (dopisane po uwadze użytkownika): kiedy i skąd wzięła się przewaga nad SPY - te same 30 ustawień K=5 co w E."""
from d157_kiedy_zsiasc import *   # noqa: F403
def nw(x, L=6): x = np.asarray(x); e = x - x.mean(); n = len(x); s = e @ e / n + 2 * sum((1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, L + 1)); return x.mean() / np.sqrt(s / n)
def cagr(x): return (np.prod(1 + np.asarray(x)) ** (12 / len(x)) - 1) * 100
def dd(x): v = np.cumprod(np.r_[1, 1 + np.asarray(x)]); return (v / np.maximum.accumulate(v) - 1).min() * 100
if __name__ == '__main__':
    U = [(J, N, 5) for J in (3, 4, 5, 6, 7, 8, 9, 10, 12, 'śr') for N in (10, 20, 30)]
    with mp.Pool() as p: B = {a[:2]: r[0] for a, r in zip(U, p.starmap(bufor, U))}
    g = B['śr', 20]; y = np.array([m.year for m in MR]); W = []
    for n, z in (('2008-16', y <= 2016), ('2017-23', (y > 2016) & (y < 2024)), ('2008-23', y < 2024), ('2013-23', (y > 2012) & (y < 2024)), ('2024-26', y >= 2024), ('2017-26', y > 2016), ('całość', y > 0)):
        c = np.array([cagr(r[z]) for r in B.values()]); s = cagr(sr[z]); d = g[z] - sr[z]
        W.append(dict(okres=n, mies=int(z.sum()), wykres=cagr(g[z]), DD=dd(g[z]), mediana30=np.median(c), q10=np.quantile(c, .1), q90=np.quantile(c, .9), SPY=s, DD_SPY=dd(sr[z]), lepszych_od_SPY=round(100 * (c > s).mean()), t_wykres=nw(d), t_med=np.median([nw(r[z] - sr[z]) for r in B.values()]), Sh=g[z].mean() / g[z].std() * 12 ** .5, Sh_SPY=sr[z].mean() / sr[z].std() * 12 ** .5))
    W = pd.DataFrame(W); print(W.round(2).to_string(index=False)); W.round(3).to_csv('../wyniki/r232_skad_przewaga.csv', index=False)
    print('rok po roku (wykres, mediana 30, SPY):'); print(pd.DataFrame({k: [round((np.prod(1 + q[y == a]) - 1) * 100, 1) for a in range(2008, 2027)] for k, q in (('wykres', g), ('SPY', sr))} | {'mediana30': [round(np.median([(np.prod(1 + r[y == a]) - 1) * 100 for r in B.values()]), 1) for a in range(2008, 2027)]}, index=range(2008, 2027)).T.to_string())
    d = np.log1p(g) - np.log1p(sr); o = np.argsort(-d); print('przewaga log łącznie', round(d.sum(), 2), '; najlepsze miesiące', [(str(MR[i]), round(d[i] * 100, 1)) for i in o[:8]]); print({k: round(cagr(np.delete(g, o[:k])) - cagr(np.delete(sr, o[:k])), 1) for k in (0, 3, 5, 10)})
    v = {}; got = 1.; wk = {}   # wkład spółek od 2024 (ta sama reguła)
    for m in MR:
        i = IDX.get_loc(m); R_ = rk(m - 1, 'śr'); zo = set(R_[:100]); W0 = got + sum(v.values())
        for t in [t for t in v if t not in zo]: got += v.pop(t) * .999
        for t in R_:
            if len(v) >= 20: break
            if t not in v: q = got / (20 - len(v)); got -= q; v[t] = q * .999
        for t in v:
            if m.year >= 2024: wk[t] = wk.get(t, 0) + v[t] / W0 * RZ[i, t]
            v[t] *= 1 + RZ[i, t]
    s = pd.Series(wk).sort_values(ascending=False); print('2024-26 suma wkładów pp', round(s.sum() * 100, 1), 'z', len(s), 'spółek; najwięcej', {TK[t]: round(x * 100, 1) for t, x in s.head(12).items()}, 'najmniej', {TK[t]: round(x * 100, 1) for t, x in s.tail(6).items()}, '; suma SPY', round(sr[y >= 2024].sum() * 100, 1))
