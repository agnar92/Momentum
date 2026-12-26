"""Etap 188: jakość + momentum - te same 9 ustawień co d169; jakość S&P / zysk brutto / ROIC (500) i ocena z aplikacji (1000); placebo. Wymaga wm187.pkl z d169."""
import sys
from d169_wzrost_momentum import *   # noqa: F403
import d169_wzrost_momentum as W9
sys.path.insert(0, '../..')
from momentum import metoda
UST = [(k, fr) for k in MOMY for fr in FR]; J = pd.read_parquet('jakosc188.parquet'); J = {D: g.set_index('t') for D, g in J.groupby('D')}
def jak(D):   # wskaźniki jakości dla 500 na dzień D
    X = G_(D); L = X.L.values; d, b, q = J[D].reindex(X.t), DB[D].reindex(X.t), DQ[D].reindex(X.t); f = lambda t, k: t[k].values.astype(float); akt = np.where(f(q, 'akt') > 0, f(q, 'akt'), np.nan); eq = f(b, 'eq0'); kp = eq + np.nan_to_num(f(q, 'dlug')); kp = np.where((eq > 0) & (kp > 0), kp, np.nan)
    acc = (f(b, 'ni0') - f(d, 'ocf')) / akt; Y = pd.DataFrame(dict(L=L, sp=(z5(X.roe.values) + z5(X.lev.values) + z5(-acc)) / 3, gpa=f(d, 'gp') / akt, roic=f(d, 'ebit') / kp)); return pd.concat([Y, Y[['sp', 'gpa', 'roic']].rank(pct=True).add_prefix('r_')], axis=1)
def aplik(l):
    s_ = [r['jakosc'] for r in l if r.get('jakosc')]; D = pd.Period(l[0]['D'], 'M')
    if len(s_) <= 100: return D, None
    prog = metoda.progi_jakosci(s_); o = []
    for r in l:
        if r['t'] in KO and r.get('jakosc'): j = metoda.ocen_jakosc(r['jakosc'], prog); o.append((KO[r['t']], j['wynik'], metoda.werdykt_usa(r['sk_us'], j['wynik'], j['war']) == 'spelnia'))
    return D, pd.DataFrame(o, columns=['L', 'wynik', 'jak']).assign(r=lambda x: x.wynik.astype(float).rank(pct=True))
PJ = {'jakość S&P, górna 1/3': lambda Y: Y.L[Y.r_sp > 2 / 3], 'bez najgorszej 1/3 jakości': lambda Y: Y.L[Y.r_sp > 1 / 3], 'najgorsza 1/3 jakości': lambda Y: Y.L[Y.r_sp <= 1 / 3], 'zysk brutto ÷ aktywa, górna 1/3': lambda Y: Y.L[Y.r_gpa > 2 / 3], 'ROIC, górna 1/3': lambda Y: Y.L[Y.r_roic > 2 / 3]}
PA = {'aplikacja „Jakościowa”': lambda A: A.L[A.jak], 'aplikacja: górna 1/3 wyniku': lambda A: A.L[A.r > 2 / 3]}
def kw(m): return m - ((m.month - 1) % 3)
def start2(yy, aa, mo): global YY, AA; YY, AA = yy, aa; W9.MO = mo
def pula(n, m): return PJ[n](YY[dzien(m)]).values if n in PJ else PA[n](AA[kw(m)]).values if n in PA else YY[dzien(m)].L.values if n == 'samo momentum (500)' else MAJ[m.year]
def zad2(a):
    n, k, fr, zi = a
    if zi is None: f = lambda m: pula(n, m)
    else:
        los = {}
        def f(m):
            c = dzien(m) if n in PJ else kw(m)
            if c not in los: baza = np.asarray(pula('samo momentum (500)' if n in PJ else 'samo momentum (1000)', m)); los[c] = np.random.default_rng([zi, m.ordinal]).permutation(baza)[:len(pula(n, m))]
            return los[c]
    return przebieg(lambda m: top_mom(f(m), W9.MO[m][k]) if n not in PA or m >= POCZ else top_mom(MAJ[m.year], W9.MO[m][k]), fr)[0]
POCZ = pd.Period('2013-01', 'M')
if __name__ == '__main__':
    mo = pd.read_pickle(f'{E}/wm187.pkl')[1]; po = {}
    for r in pd.read_pickle(os.environ['OCENY']): po.setdefault(r['D'], []).append({k: r[k] for k in ('D', 't', 'jakosc', 'sk_us')})
    with mp.Pool() as p: yy = dict(zip(DD_, p.map(jak, DD_))); aa = {D: v for D, v in p.map(aplik, list(po.values()), 1) if v is not None}
    print('Jakościowych w dniach:', {str(k): int(v.jak.sum()) for k, v in sorted(aa.items())[::4]}); POCZ = min(k for k in aa if aa[k].jak.sum() >= 40); print('ocena aplikacji od', POCZ); start2(yy, aa, mo)
    NZ = ['samo momentum (500)', *PJ, 'samo momentum (1000)', *PA]; A = [(n, k, fr, None) for n in NZ for k, fr in UST]; PN = ['jakość S&P, górna 1/3', 'bez najgorszej 1/3 jakości', 'zysk brutto ÷ aktywa, górna 1/3', 'ROIC, górna 1/3', 'aplikacja „Jakościowa”']; AP = [(n, k, fr, z) for n in PN for z in range(100) for k, fr in UST]
    with mp.Pool(initializer=start2, initargs=(yy, aa, mo)) as p: R = dict(zip([a[:3] for a in A], p.map(zad2, A, 2))); PL = dict(zip(AP, p.map(zad2, AP, 20)))
    ser = lambda r, a='2012-02', b='2026-11': pd.Series(r, MR).loc[a:b].values; sh = lambda r: r.mean() / r.std() * 12 ** .5; O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11')); T = []
    for n in NZ:
        od0 = str(POCZ + 1) if n in PA else '2012-02'; bz = 'samo momentum (1000)' if n in PA or '1000' in n else 'samo momentum (500)'; X = [ser(R[n, *u], od0) for u in UST]; Bz = [ser(R[bz, *u], od0) for u in UST]; ss = s.loc[od0:].values; c, b = np.array([cagr(x) for x in X]), np.array([cagr(x) for x in Bz]); w = dict(pula=n, od=od0, CAGR=np.median(c), min=c.min(), max=c.max(), DD=np.median([dd(x) for x in X]), Sharpe=np.median([sh(x) for x in X]), SPY=cagr(ss), bije_SPY=int((c > cagr(ss)).sum()), bije_mom=int((c > b).sum()), plytszy=sum(dd(x) > dd(y) for x, y in zip(X, Bz)), lepszy_Sh=sum(sh(x) > sh(y) for x, y in zip(X, Bz)), t_mom=nw(np.mean(X, 0) - np.mean(Bz, 0)) if n != bz else np.nan, t_SPY=nw(np.mean(X, 0) - ss), mom_ten_okres=np.median(b))
        w |= {o: np.median([cagr(ser(R[n, *u], max(a, od0), z)) for u in UST]) - cagr(s.loc[max(a, od0):z]) for o, a, z in O}
        if n in PN: Q9 = [[ser(PL[(n, *u, z)], od0) for u in UST] for z in range(100)]; w |= dict(pl_CAGR=100 * np.mean([np.median([cagr(x) for x in q]) < np.median(c) for q in Q9]), pl_Sh=100 * np.mean([np.median([sh(x) for x in q]) < w['Sharpe'] for q in Q9]), pl_DD=100 * np.mean([np.median([dd(x) for x in q]) < w['DD'] for q in Q9]))
        T.append(w)
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r238_jakosc_momentum.csv', index=False)
    print('CAGR wg ustawień'); print(pd.DataFrame({n: {f'{k} / {fr}': cagr(R[n, k, fr]) for k, fr in UST} for n in NZ}).T.round(1).to_string()); V = {}
    for n, k in (('jakość S&P', 'sp'), ('zysk brutto ÷ aktywa', 'gpa'), ('ROIC', 'roic')):
        V[f'20 najlepszych: {n}'] = lambda m, k=k: yy[dzien(m)].nlargest(N0, k).L.values; V[f'górna 1/3 po równo: {n}'] = lambda m, k=k: yy[dzien(m)].L.values[yy[dzien(m)]['r_' + k] > 2 / 3]
        for q in MOMY: V[f'suma rang: {n} + {q}'] = lambda m, k=k, q=q: (lambda x: x.L.values[np.argsort(-(x['r_' + k] + pd.Series(mo[m][q][x.L.values], x.index).rank(pct=True)).fillna(-9).values, kind='stable')[:N0]])(yy[dzien(m)])
    Z = []
    for n, f in V.items(): r = [przebieg(f, fr)[0] for fr in FR]; R['V', n, 3] = r[1]; Z.append(dict(wybor=n, **{f'co {fr}': cagr(x) for fr, x in zip(FR, r)}, DD=dd(r[1]), Sharpe=sh(r[1]), **{o: cagr(ser(r[1], a, z)) - cagr(s.loc[a:z]) for o, a, z in O}))
    Z = pd.DataFrame(Z); print(Z.round(2).to_string(index=False)); Z.round(3).to_csv('../wyniki/r238_bez_i_rangi.csv', index=False); pd.to_pickle((R, s), f'{E}/wyn188.pkl')
    m = pd.Period('2026-10', 'M'); v = mo[m][MOMY[2]]; [print(n, [TK[j] for j in top_mom(pula(n, m), v)]) for n in NZ]; y = yy[dzien(m)].set_index('L'); a = aa[m].set_index('L'); print({t: (y.loc[KO[t], ['r_sp', 'r_gpa', 'r_roic']].round(2).tolist(), a.loc[KO[t], ['wynik', 'jak']].tolist()) for t in ('PANW', 'AVGO', 'NVDA', 'MU')})
