"""Etap 186: GARP - prawdziwe fundusze, replika S&P 500 GARP, PEG, siatka wzrost × cena, losowania, French."""
import d163_growth_sym as Y_
from d163_growth_sym import *   # noqa: F403
from d161_etf_style import blok
Q_ = pd.read_parquet('garp186.parquet'); DQ = {D: g.set_index('t') for D, g in Q_.groupby('D')}; CX = {}
def G_(D):
    if D in CX: return CX[D]
    X = W_(D).copy(); d = DB[D].reindex(X.t); f = lambda k: d[k].values.astype(float); eg = np.full(len(X), np.nan)
    for n in (3, 2, 1):   # wzrost zysku na akcję rocznie, tylko z zysku dodatniego na obu końcach
        q = f('wad0') / f(f'wad{n}'); a, b = f('ni0'), f(f'ni{n}'); ok = (a > 0) & (b > 0) & (q > .2) & (q < 5); v = np.where(ok, (np.where(ok, a, 1) / np.where(ok, b, 1) / np.where(ok, q, 1)) ** (1 / n) - 1, np.nan); eg = np.where(np.isnan(eg), v, eg)
    eq = f('eq0'); dl = DQ[D].reindex(X.t).dlug.values.astype(float); X['eg'] = eg; X['lev'] = np.where(eq > 0, -dl / np.where(eq > 0, eq, 1), np.nan); X['roe'] = np.where(eq > 0, f('ni0') / np.where(eq > 0, eq, 1), np.nan)
    X['W'] = (z5(eg) + z5(X.sprz.values)) / 2; X['QV'] = (z5(X.lev.values) + z5(X.roe.values) + z5(X.ep.values)) / 3; pe = np.where(X.ep > 0, 1 / X.ep.where(X.ep > 0, 1), np.nan); X['peg'] = np.where((X.eg >= .05) & (X.eg <= .5), pe / (X.eg * 100), np.nan)
    for k, v in (('eg', 'r_eg'), ('sprz', 'r_sp'), ('ep', 'r_ep'), ('W', 'r_W')): X[v] = X[k].rank(pct=True)
    CX[D] = X; return X
Y_.W_ = G_   # sym() korzysta z rozszerzonej tabeli
def naj(X, m, k, n, mal=True): x = X[k].where(m).rank(ascending=not mal, method='first'); return x <= n
def limit(v, c=.05):
    v = np.asarray(v, float) / np.sum(v)
    for _ in range(50):
        h = v > c
        if not h.any(): break
        nad = (v[h] - c).sum(); v[h] = c; w = (v > 0) & (v < c); v[w] += nad * v[w] / v[w].sum()
    return v
def garp(X): a = naj(X, X.W > -9, 'W', 150); b = naj(X, a, 'QV', 75); g = np.where(X.W > 0, 1 + X.W, 1 / (1 - np.minimum(X.W, 0))); return limit(np.where(b, g, 0))
def garp_kap(X): return limit(np.where(naj(X, naj(X, X.W > -9, 'W', 150), 'QV', 75), X.kap, 0), .1)
kw = lambda m, k: (lambda X: m(X) * (X.kap if k else 1.))
V = {'S&P 500 GARP (jak SPGP)': (garp, (1, 6)), 'te same 75 spółek, wg wielkości': (garp_kap, (1, 6)), '150 najszybciej rosnących, po równo': (lambda X: naj(X, X.W > -9, 'W', 150) * 1., (1, 6))}
for k, o in ((False, 'po równo'), (True, 'wg wielkości')):
    V[f'PEG: 20 najniższych, {o}'] = (kw(lambda X: naj(X, X.peg.notna(), 'peg', 20, False), k), (1,)); V[f'PEG: 50 najniższych, {o}'] = (kw(lambda X: naj(X, X.peg.notna(), 'peg', 50, False), k), (1,)); V[f'PEG < 1, wszystkie, {o}'] = (kw(lambda X: X.peg < 1, k), (1,))
    V[f'1/3 wzrostu i 1/3 tanich, {o}'] = (kw(lambda X: (X.r_W > 2 / 3) & (X.r_ep > 2 / 3), k), (1,)); V[f'przychody 1/3 i tanie 1/3, {o}'] = (kw(lambda X: (X.r_sp > 2 / 3) & (X.r_ep > 2 / 3), k), (1,)); V[f'1/3 wzrostu i 1/3 drogich, {o}'] = (kw(lambda X: (X.r_W > 2 / 3) & (X.r_ep <= 1 / 3), k), (1,))
def sym2(f, mies, zw=None, koszt=.001, od='2012-02'):
    zw = RW if zw is None else zw; w = np.zeros(len(TK)); r = []; ob = 0; n = []; D_ = {pd.Period(D, 'M') + 1: D for D in DB if D.month in mies}; M_ = MR[MR >= max(min(D_), pd.Period(od, 'M'))]
    for m in M_:
        k = 0
        if m in D_: X = G_(D_[m]); v = np.asarray(f(X), float); v = v / v.sum(); nw_ = np.zeros(len(TK)); nw_[X.L.values] = v; o = np.abs(nw_ - w).sum(); ob += o; k = koszt * o; w = nw_; n.append((v > 0).sum())
        x = zw[IDX.get_loc(m)]; p = w @ x; r.append(p - k); w = w * (1 + x) / (1 + p)
    return pd.Series(r, M_), ob / len(r) * 6, np.mean(n)
if __name__ == '__main__':
    e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); e = e.pct_change(fill_method=None).loc[MR]; s = e.SPY; q = pd.read_parquet('etf_garp186.parquet'); q.index = q.index.to_period('M'); q = q.pct_change(fill_method=None).loc[:'2026-11']; O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11'))
    print('1. FUNDUSZE'); W = []
    for t, a in (('SPGP', '2019-07'), ('IVW', '2019-07'), ('QQQ', '2019-07'), ('GARP', '2020-02'), ('IVW', '2020-02'), ('QQQ', '2020-02')): r, x = q[t].loc[a:].dropna(), q.SPY.loc[a:]; W.append(dict(fundusz=t, od=a, CAGR=cagr(r), SPY=cagr(x), DD=dd(r), DD_SPY=dd(x), Sharpe=r.mean() / r.std() * 12 ** .5, Sh_SPY=x.mean() / x.std() * 12 ** .5, t=nw((r - x).values), bez3=bez(r, x)))
    W = pd.DataFrame(W); print(W.round(2).to_string(index=False)); W.round(3).to_csv('../wyniki/r236_fundusze.csv', index=False); yy = lambda r: ((1 + r).groupby([m.year for m in r.index]).prod() - 1) * 100; print(pd.DataFrame({t: yy(q[t].loc['2019-07':].dropna()) for t in ('SPGP', 'GARP', 'SPY')}).round(1).T.to_string())
    bn = RW.copy(); bn[:, KO['NVDA']] = SR.reindex(IDX).fillna(0).values; RS, T_ = {}, []
    for n, (f, m) in V.items(): r, o, c = sym2(f, m); RS[n] = r; T_.append(dict(co=n, sztuk=c, obrot=o, CAGR=cagr(r), ponad=cagr(r) - cagr(s), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, t=nw((r - s).values), bez3=bez(r, s), bez_NVDA=cagr(sym2(f, m, bn)[0]) - cagr(s), **{a: cagr(r.loc[b:c]) - cagr(s.loc[b:c]) for a, b, c in O}))
    for n, r in (('SPY', s), ('RSP (S&P po równo)', e.RSP), ('IVW', e.IVW), ('QQQ', e.QQQ), ('SPGP (do VI 2019 inny indeks)', q.SPGP.loc[MR])): T_.append(dict(co=n, CAGR=cagr(r), ponad=cagr(r) - cagr(s), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, **{a: cagr(r.loc[b:c]) - cagr(s.loc[b:c]) for a, b, c in O}))
    T = pd.DataFrame(T_); print('\n2-4. PORTFELE II 2012 - XI 2026'); print(T.sort_values('CAGR', ascending=False).round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r236_garp.csv', index=False); a = RS['S&P 500 GARP (jak SPGP)'].loc['2019-07':]; b = q.SPGP.loc['2019-07':]; print('kontrola vs SPGP od VII 2019: kor', round(a.corr(b), 3), 'ponad SPY', round((a - s.loc['2019-07':]).corr(b - s.loc['2019-07':]), 2), 'CAGR', round(cagr(a), 1), round(cagr(b), 1))
    print('\nSIATKA: następne 12 mies., pp ponad średnią spółkę z 500 (po równo); wiersz = wzrost, kolumna = cena (ep: 1 = droga, 3 = tania)')
    P_ = []
    for D in DB:
        if D.month != 1: continue
        X = G_(D); i = IDX.get_loc(pd.Period(D, 'M')); k = min(i + 12, len(IDX) - 1); z = np.expm1(CUM[k, X.L.values] - CUM[i, X.L.values]); P_.append(X[['t', 'r_W', 'r_sp', 'r_eg', 'r_ep', 'peg']].assign(rok=D.year, z=(z - z.mean()) * 100, bije=z > cagr(s.loc[MR[0]:]) * 0 + np.prod(1 + SR.reindex(IDX).values[i + 1:k + 1]) - 1))
    P_ = pd.concat(P_)
    for k, o in (('r_W', 'wzrost zysku i przychodów'), ('r_sp', 'wzrost przychodów'), ('r_eg', 'wzrost zysku')):
        x = P_.dropna(subset=[k, 'r_ep']); x = x.assign(g=np.ceil(x[k] * 3).clip(1, 3), c=np.ceil(x.r_ep * 3).clip(1, 3)); m = x.groupby(['rok', 'g', 'c']).z.mean(); M = m.groupby(['g', 'c']).mean().unstack(); d = (m.xs((3, 3), level=('g', 'c')) - m.xs((3, 1), level=('g', 'c'))); print(o); print(M.round(1).to_string(), '| bije SPY %:', x.groupby(['g', 'c']).bije.mean().mul(100).round(0).unstack().values.tolist()); print('  rosnące tanie minus rosnące drogie: śr.', round(d.mean(), 1), 't', round(d.mean() / d.std() * len(d) ** .5, 1), 'lat na plus', int((d > 0).sum()), 'z', len(d)); M.round(2).to_csv(f'../wyniki/r236_siatka_{k}.csv')
    x = P_.dropna(subset=['peg']); x = x.assign(kw=x.groupby('rok').peg.rank(pct=True).mul(5).apply(np.ceil)); print('PEG kwintyle (1 = najniższy):', x.groupby(['rok', 'kw']).z.mean().groupby('kw').mean().round(1).to_dict())
    rng = np.random.default_rng(186); lo = {(n, k): [cagr(sym2(lambda X: np.isin(np.arange(len(X)), rng.choice(len(X), n, replace=False)) * (X.kap.values if k else 1.), (1,))[0]) for _ in range(250)] for n in (20, 50, 75) for k in (False, True)}; print('\nLOSOWE (10/50/90 centyl):', {k: np.quantile(v, [.1, .5, .9]).round(1).tolist() for k, v in lo.items()})
    M = pd.DataFrame({n: {k: cagr(sym2(f, k if len(m) == 2 else k[:1], od='2012-10')[0]) - cagr(s.loc['2012-10':]) for k in ((1, 6), (3, 9), (6, 1), (9, 3))} for n, (f, m) in V.items()}).T; print('\nINNE MIESIĄCE WYMIANY, pp ponad SPY od X 2012'); print(M.round(1).to_string()); M.round(2).to_csv('../wyniki/r236_miesiace.csv')
    L = [x.split(',') for x in open(f'{S}/kf/F-F_Research_Data_Factors.csv', encoding='latin1').read().splitlines()]; rf = pd.Series({pd.Period(x[0].strip(), 'M'): (float(x[1]) + float(x[4])) / 100 for x in L if len(x[0].strip()) == 6 and x[0].strip().isdigit()}).loc['1963-07':]; h = 'Value Weighted Returns -- Monthly'; o_, i_ = blok('32_Portfolios_ME_BEME_OP_2x4x4', h).loc['1963-07':], blok('32_Portfolios_ME_BEME_INV_2x4x4', h).loc['1963-07':]
    F = {'tanie i rentowne (BM4 OP3-4)': o_[['ME2 BM4 OP3', 'BIG HiBM HiOP']].mean(axis=1), 'dość tanie i rentowne (BM3 OP4)': o_['ME2 BM3 OP4'], 'drogie i rentowne': o_['BIG LoBM HiOP'], 'tanie, szybko rosnące aktywa': i_['BIG HiBM HiINV'], 'dość tanie, szybko rosnące aktywa': i_['ME2 BM3 INV4'], 'drogie, szybko rosnące aktywa': i_['BIG LoBM HiINV']}
    Z = pd.DataFrame([dict(co=k, braki=int(v.isna().sum()), **{n: cagr(v.fillna(rf).loc[a:b]) - cagr(rf.loc[a:b]) for n, a, b in (('63-26', '1963-07', '2026-10'), ('63-99', '1963-07', '1999-12'), ('00-26', '2000-01', '2026-10'), ('12-26', '2012-02', '2026-10'))}, t=nw((v.fillna(rf) - rf).values)) for k, v in F.items()]); print('\n6. FRENCH, duże spółki, pp ponad rynek'); print(Z.round(2).to_string(index=False)); Z.round(3).to_csv('../wyniki/r236_french.csv', index=False)
    X = G_(max(DB)); g = garp(X); print('\nDZIŚ replika GARP:', X.assign(w=g * 100).nlargest(20, 'w')[['t', 'w']].round(1).values.tolist()); print('PEG najniższy:', X.nsmallest(20, 'peg')[['t', 'peg']].round(2).values.tolist()); print(X[X.t.isin(['PANW', 'AVGO', 'NVDA', 'MU'])].assign(w=g[X.t.isin(['PANW', 'AVGO', 'NVDA', 'MU'])] * 100)[['t', 'W', 'QV', 'eg', 'sprz', 'ep', 'peg', 'w']].round(2).to_string(index=False)); pd.to_pickle((RS, e, q), f'{E}/garp186.pkl')
