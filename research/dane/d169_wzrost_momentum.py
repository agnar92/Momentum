"""Etap 187: 20 mocno wzrostowych, wzrost + momentum, GARP + momentum; siatka 9 ustawień na pulę, placebo, porównanie z samym momentum."""
import multiprocessing as mp, sys
from d166_garp import *   # noqa: F403
MOMY = ('6 mies.', '12−1', 'śr. 3-6-9-12'); FR = (1, 3, 12); N0 = 20; MM = [m - 1 for m in MR]; BX = pd.concat([B, pd.read_parquet('styl187.parquet')]); DBX = {D: g.set_index('t') for D, g in BX.groupby('D')}; DD_ = sorted(DB); e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); e = e.pct_change(fill_method=None).loc[MR]; s = e.SPY
PR = pd.read_parquet('przychody179.parquet'); PR['end'] = pd.to_datetime(PR.end); PR['filed'] = pd.to_datetime(PR.filed); PR = {t: g.sort_values('end') for t, g in PR[PR.t.isin(KO)].groupby('t')}
def mom(m):
    i = IDX.get_loc(m); L = MAJ[m.year]; o = {}; rk_ = lambda z: pd.Series(z).rank(pct=True).values
    for n, z in ((MOMY[0], zwrot(i, L, 6)), (MOMY[1], zwrot(i, L, 11, 1)), (MOMY[2], np.mean([rk_(zwrot(i, L, j)) for j in (3, 6, 9, 12)], axis=0))): v = np.full(len(TK), np.nan); v[L] = np.where(np.isfinite(Gx[i, L]), z, np.nan); o[n] = v
    return o
def szybkie(t, dzien):   # wzrost r/r przychodów ostatniego kwartału i poprzedniego (złożone do dnia)
    g = PR.get(t)
    if g is None: return np.nan, np.nan
    g = g[g.filed <= dzien]; E_ = g.end.values.astype('datetime64[D]').astype(int); v = g.rev.values
    if len(v) < 6 or (dzien - g.end.iloc[-1]).days > 220: return np.nan, np.nan
    def rr(k): j = np.where(np.abs(E_ - E_[k] + 365) <= 20)[0]; return v[k] / v[j[-1]] - 1 if len(j) and v[j[-1]] > 0 else np.nan
    return rr(len(v) - 1), rr(len(v) - 2)
def tab(D):
    X = G_(D).copy(); X['garp'] = naj(X, naj(X, X.W > -9, 'W', 150), 'QV', 75); q = np.array([szybkie(t, D) for t in X.t]); X['q0'], X['q1'] = q[:, 0], q[:, 1]
    u = U[(U.rok == D.year) & U.t.isin(KO)]; d = DBX[D].reindex(u.t); f = lambda k: d[k].values.astype(float); eg, sp = np.full(len(u), np.nan), np.full(len(u), np.nan)
    for n in (3, 2, 1):
        w = f('wad0') / f(f'wad{n}'); w = np.where((w > .2) & (w < 5), w, np.nan); a, b = f('ni0'), f(f'ni{n}'); x = np.where(f(f'g{n}') > 0, np.abs(f(f'g{n}') / w) ** (1 / n) - 1, np.nan); y = np.where((a > 0) & (b > 0), (np.where(a > 0, a, 1) / np.where(b > 0, b, 1) / w) ** (1 / n) - 1, np.nan); sp = np.where(np.isnan(sp), x, sp); eg = np.where(np.isnan(eg), y, eg)
    Z = pd.DataFrame(dict(L=[KO[t] for t in u.t], sprz=sp, eg=eg)); Z['W'] = (z5(eg) + z5(sp)) / 2; Z['r_W'] = Z.W.rank(pct=True); return D, X[['t', 'L', 'G', 'kosz', 'W', 'sprz', 'eg', 'zysk', 'r_W', 'r_ep', 'peg', 'garp', 'q0', 'q1']], Z
PULE = {'samo momentum (500)': lambda X, Z: X.L, 'koszyk wzrostowy ETF': lambda X, Z: X.L[X.kosz == 'G'], 'górna 1/3 wzrostu': lambda X, Z: X.L[X.r_W > 2 / 3], 'przychody ≥ 20 %/rok': lambda X, Z: X.L[X.sprz >= .2], 'przychody ≥ 20 % i zysk rośnie': lambda X, Z: X.L[(X.sprz >= .2) & (X.zysk > 0)], 'przychody przyspieszają': lambda X, Z: X.L[(X.q0 > X.q1) & (X.q0 > .1)], 'GARP 75': lambda X, Z: X.L[X.garp], 'szybko rosnące i tanie': lambda X, Z: X.L[(X.r_W > 2 / 3) & (X.r_ep > 2 / 3)], 'PEG < 1': lambda X, Z: X.L[X.peg < 1],
        'samo momentum (1000)': lambda X, Z: Z.L, 'górna 1/3 wzrostu (1000)': lambda X, Z: Z.L[Z.r_W > 2 / 3], 'przychody ≥ 20 %/rok (1000)': lambda X, Z: Z.L[Z.sprz >= .2]}
def przebieg(wyb, fr, zw=None, koszt=.001):
    """wyb(m) -> numery spółek; wymiana co fr miesięcy (12 = koniec I, 3 = I/IV/VII/X), równe wagi przy każdej wymianie."""
    zw = RW if zw is None else zw; w = np.zeros(len(TK)); r = np.empty(len(MR)); ob = 0
    for q, m in enumerate(MR):
        k = 0
        if fr == 1 or (m - 1).month % fr == 1 % fr: L = wyb(m - 1); nw_ = np.zeros(len(TK)); nw_[L] = 1 / max(len(L), N0 // 2); o = np.abs(nw_ - w).sum(); ob += o; k = koszt * o; w = nw_
        x = zw[IDX.get_loc(m)]; p = w @ x; r[q] = p - k; w = w * (1 + x) / (1 + p)
    return r, ob / len(MR) * 6
def dzien(m): return max(D for D in DD_ if pd.Period(D, 'M') <= m)
def top_mom(L, v, n=N0): L = np.asarray(L); z = v[L]; L, z = L[np.isfinite(z)], z[np.isfinite(z)]; return L[np.argsort(-z, kind='stable')[:n]]
def start(ta, mo): global TA, MO; TA, MO = ta, mo
def zad(a):
    n, k, fr, zw = a; f = PULE[n]; return przebieg(lambda m: top_mom(f(*TA[dzien(m)]), MO[m][k]), fr, zw)
def plac(a):
    n, ziarno = a; rng = np.random.default_rng(ziarno); f = PULE[n]; lo = {D: rng.permutation(TA[D][0].L.values)[:len(f(*TA[D]))] for D in DD_}; return [cagr(przebieg(lambda m: top_mom(lo[dzien(m)], MO[m][k]), fr)[0]) for k in MOMY for fr in FR]
if __name__ == '__main__':
    with mp.Pool() as p: ta = {D: (X, Z) for D, X, Z in p.map(tab, DD_)}; mo = dict(zip(MM, p.map(mom, MM)))
    pd.to_pickle((ta, mo), f'{E}/wm187.pkl'); start(ta, mo); O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11')); cg = lambda r, a='2012-02', b='2026-11': cagr(pd.Series(r, MR).loc[a:b])
    print('średnia liczebność pul:', {n: round(np.mean([len(f(*ta[D])) for D in DD_])) for n, f in PULE.items()})
    A = [(n, k, fr, None) for n in PULE for k in MOMY for fr in FR]
    with mp.Pool(initializer=start, initargs=(ta, mo)) as p: R9 = dict(zip([a[:3] for a in A], p.map(zad, A, 2))); PL = {n: np.array(p.map(plac, [(n, z) for z in range(200)], 5)) for n in ('koszyk wzrostowy ETF', 'górna 1/3 wzrostu', 'przychody ≥ 20 %/rok', 'przychody przyspieszają', 'GARP 75')}
    ss = s.values; W = []
    for n in PULE:
        c = np.array([cg(R9[n, k, fr][0]) for k in MOMY for fr in FR]); od = 'samo momentum (1000)' if '1000' in n else 'samo momentum (500)'; b = np.array([cg(R9[od, k, fr][0]) for k in MOMY for fr in FR]); rm = np.mean([R9[n, k, fr][0] for k in MOMY for fr in FR], axis=0); bm = np.mean([R9[od, k, fr][0] for k in MOMY for fr in FR], axis=0)
        W.append(dict(pula=n, mediana=np.median(c), min=c.min(), max=c.max(), DD=np.median([dd(R9[n, k, fr][0]) for k in MOMY for fr in FR]), Sharpe=np.median([R9[n, k, fr][0].mean() / R9[n, k, fr][0].std() * 12 ** .5 for k in MOMY for fr in FR]), bije_SPY=int((c > cg(ss)).sum()), bije_QQQ=int((c > cg(e.QQQ.values)).sum()), bije_mom=int((c > b).sum()), t_vs_mom=nw(rm - bm) if n != od else np.nan, t_vs_SPY=nw(rm - ss), bez3=np.median([bez(pd.Series(R9[n, k, fr][0]), pd.Series(ss)) for k in MOMY for fr in FR]), **{o: np.median([cg(R9[n, k, fr][0], x, y) for k in MOMY for fr in FR]) - cagr(s.loc[x:y]) for o, x, y in O}, placebo=round(100 * (np.median(PL[n], axis=1) < np.median(c)).mean()) if n in PL else np.nan))
    W = pd.DataFrame(W); print('SPY', round(cg(ss), 1), 'QQQ', round(cg(e.QQQ.values), 1), {o: (round(cagr(s.loc[x:y]), 1), round(cagr(e.QQQ.loc[x:y]) - cagr(s.loc[x:y]), 1)) for o, x, y in O}); print('MOMENTUM W PULI, 20 spółek, mediana 9 ustawień (podokresy: pp ponad SPY)'); print(W.round(2).to_string(index=False)); W.round(3).to_csv('../wyniki/r237_pule.csv', index=False); print('placebo mediany:', {n: np.quantile(np.median(v, axis=1), [.1, .5, .9]).round(1).tolist() for n, v in PL.items()})
    G9 = pd.DataFrame([dict(pula=n, momentum=k, co=fr, CAGR=cg(r), DD=dd(r), obrot=o) for (n, k, fr), (r, o) in R9.items()]); print('\nCAGR wg ustawień'); print(G9.pivot_table(index='pula', columns=['co', 'momentum'], values='CAGR', sort=False).round(1).to_string()); print('obrót', G9.groupby('co').obrot.mean().round(1).to_dict()); G9.round(3).to_csv('../wyniki/r237_ustawienia.csv', index=False)
    V2 = {}   # bez momentum oraz suma rang
    for u, i_ in (('500', 0), ('1000', 1)):
        for n, k in (('najwyższy wzrost zysku i przychodów', 'W'), ('najwyższy wzrost przychodów', 'sprz')): V2[f'{n} ({u}), bez momentum'] = lambda m, k=k, i_=i_: (lambda x: x.L.values[np.argsort(-x[k].fillna(-9).values, kind='stable')[:N0]])(TA[dzien(m)][i_])
        for k in MOMY: V2[f'suma rang: wzrost + {k} ({u})'] = lambda m, k=k, i_=i_: (lambda x: x.L.values[np.argsort(-(x.W.rank(pct=True) + pd.Series(MO[m][k][x.L.values], x.index).rank(pct=True)).fillna(-9).values, kind='stable')[:N0]])(TA[dzien(m)][i_])
    V2['top 20 wyniku wzrostu ETF-u'] = lambda m: TA[dzien(m)][0].nlargest(N0, 'G').L.values; o_ = []
    for n, f in V2.items():
        r3 = [przebieg(f, fr)[0] for fr in FR]; r = r3[1]; o_.append(dict(wybor=n, **{f'co {fr}': cg(x) for fr, x in zip(FR, r3)}, DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, **{o: cg(r, x, y) - cagr(s.loc[x:y]) for o, x, y in O})); R9['V2', n, 3] = (r, 0)
    o_ = pd.DataFrame(o_); print('\nBEZ MOMENTUM / SUMA RANG (DD i podokresy: wymiana co 3 mies.)'); print(o_.round(1).to_string(index=False)); o_.round(3).to_csv('../wyniki/r237_rangi.csv', index=False); pd.to_pickle((R9, PL), f'{E}/wyn187.pkl')
    ost = pd.Period('2026-10', 'M'); X, Z = ta[dzien(ost)]; v = MO[ost][MOMY[2]]; print('\nDZIŚ (kurs X, raporty IX 2026)'); [print(n, [TK[j] for j in top_mom(PULE[n](X, Z), v)]) for n in PULE]
