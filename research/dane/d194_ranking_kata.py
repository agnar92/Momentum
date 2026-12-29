"""Etap 203: 10-20 spółek o największym kącie linii regresji (5 lat lub od początku notowań), zakup w ±1 odch., okazja < -1."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
M = pd.period_range('2012-02', '2026-11', freq='M'); PT = pd.Period('2019-07', 'M'); FIN = np.isfinite(Gx); ST_ = np.where(FIN.any(0), FIN.argmax(0), 10 ** 6)
def linia(i, W, mn):
    kat, z, dl = (np.full(len(TK), np.nan) for _ in range(3)); L = np.nonzero(FIN[i])[0]
    for t in L:
        a = max(i - W + 1, ST_[t]); n = i - a + 1
        if n < mn: continue
        y = CUM[a:i + 1, t]; x = np.arange(n) - (n - 1) / 2; b = x @ (y - y.mean()) / (x @ x); e = y - y.mean() - b * x; s = np.sqrt((e ** 2).mean()); kat[t] = np.expm1(min(b * 12, 5)) * 100; z[t] = e[-1] / s if s > 1e-9 else np.nan; dl[t] = n
    return kat, z, dl
def lin(a): m, W, mn = a; return a, linia(IDX.get_loc(m), W, mn)
def pula(p, m):
    i = IDX.get_loc(m)
    if p == 'jak': k = m - ((m.month - 1) % 3); L = Q.get(k, np.array([], int))
    elif p == '10mld': c = cechy(m); L = c['L'][c['kap']]
    else: L = MAJ[m.year]
    return L[FIN[i, L]]
def st5(*a): global LN, PU, Q; LN, PU, Q = a
WAR = {'bez warunku': lambda z: np.ones(len(z), bool), '±1': lambda z: np.abs(z) <= 1, 'od −1 do 0': lambda z: (z >= -1) & (z <= 0), 'okazja < −1': lambda z: z < -1, 'z ≤ 1': lambda z: z <= 1, 'z ≤ 1, okazja ×2': lambda z: z <= 1}
def bk5(a):
    p, W, mn, war, N, trz, bez_, zi = a; rng = np.random.default_rng(zi) if zi is not None else None; w = {}; r = np.empty(len(M)); il = []; wk = {}; ob = 0
    for q, m in enumerate(M):
        L = PU[p, m - 1]; k, z, _ = LN[m - 1, W, mn]; L = L[np.isfinite(k[L]) & np.isfinite(z[L])]
        if bez_: L = L[~np.isin(L, bez_)]
        L = rng.permutation(L) if rng is not None else L[np.argsort(-k[L], kind='stable')]; ok = WAR[war](z[L]); D_ = [t for t in w if t in set(L[:3 * N])] if trz else []; kand = list(L[ok])
        if '×2' in war: kand = [t for t in L[:3 * N] if z[t] < -1] + [t for t in kand if not (t in set(L[:3 * N]) and z[t] < -1)]
        c = D_ + [t for t in kand if t not in set(D_)][:N - len(D_)]; wg = {t: 2. if '×2' in war and z[t] < -1 else 1. for t in c}; su = max(sum(wg.values()), N if len(c) < N else 0); v = {t: a_ / su for t, a_ in wg.items()}; kk = sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); ob += kk; i = IDX.get_loc(m); x = RW[i]; g = sum(a_ * x[t] for t, a_ in v.items()) + (1 - sum(v.values())) * sr_[i]; r[q] = g - .001 * kk; il.append(len(v))
        for t, a_ in v.items(): wk[t] = wk.get(t, 0) + a_ * x[t]
        w = {t: a_ * (1 + x[t]) / (1 + g) for t, a_ in v.items()}
    return r, np.mean(il), sorted(wk, key=wk.get)[-3:], ob / len(M) * 6
if __name__ == '__main__':
    Q = pd.read_pickle(f'{E}/jakosciowe.pkl'); MM = [m - 1 for m in M]; UL = ((60, 12), (60, 24), (36, 12))
    with mp.Pool() as p: LN = dict(p.map(lin, [(m, *u) for m in MM for u in UL], 8))
    PU = {(p, m): pula(p, m) for p in ('jak', '10mld', '1000') for m in MM}; s = SR.loc['2012-02':'2026-11'].values; T = []
    KL = [(p, 60, 12, w, N, tr) for p in ('jak', '10mld', '1000') for w in WAR for N in (10, 20) for tr in (0, 1)] + [('jak', W, mn, w, N, tr) for W, mn in UL[1:] for w in ('±1', 'okazja < −1') for N in (10, 20) for tr in (0, 1)]; A = [(*a, (), None) for a in KL]; AL = [(p, 60, 12, 'bez warunku', N, 0, (), z) for p in ('jak', '10mld', '1000') for N in (10, 20) for z in range(40)]
    with mp.Pool(initializer=st5, initargs=(LN, PU, Q)) as p: R = p.map(bk5, A, 2); B_ = p.map(bk5, [(*a[:6], tuple(r[2]), None) for a, r in zip(A, R)], 2); LO = p.map(bk5, AL, 5)
    LOS = {(p, N): [cagr(LO[(pi * 2 + ni) * 40 + z][0]) for z in range(40)] for pi, p in enumerate(('jak', '10mld', '1000')) for ni, N in enumerate((10, 20))}; BA = {p: np.array([RW[IDX.get_loc(m), PU[p, m - 1]].mean() for m in M]) for p in ('jak', '10mld', '1000')}
    for a, (r, il, top, ob), b in zip(KL, R, B_): p, W, mn, w, N, tr = a; T.append(dict(pula=p, okno=f'{W}/{mn}', zakup=w, N=N, trzymaj='3N' if tr else 'co mies.', spolek=il, CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, I=cagr(r[:89]), II=cagr(r[89:]), t_SPY=nw(r - s), t_pula=nw(r - BA[p]), centyl=100 * np.mean(np.array(LOS[p, N]) < cagr(r)), bez3=cagr(b[0]), top=' '.join(TK[t] for t in top[::-1]), obrot=ob))
    T = pd.DataFrame(T); print('SPY', round(cagr(s), 1), round(dd(s)), '; pule po równo', {k: (round(cagr(v), 1), round(dd(v)), round(cagr(v[:89]), 1), round(cagr(v[89:]), 1)) for k, v in BA.items()}, 'losowe', {k: np.quantile(v, [.1, .5, .9]).round(1).tolist() for k, v in LOS.items()}); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r253_ranking_kata.csv', index=False); E_ = []
    for p in ('jak', '10mld', '1000'):
        o = []
        for m in MM:
            i = IDX.get_loc(m); L = PU[p, m]; k, z, n = LN[m, 60, 12]; L = L[np.isfinite(z[L])]; o.append(pd.DataFrame(dict(m=m, k=pd.Series(k[L]).rank(pct=True).values, z=z[L], n=n[L], **{f'f{h}': 100 * np.expm1(CUM[i + h, L] - CUM[i, L]) if i + h < len(IDX) else np.nan for h in (6, 12)})))
        o = pd.concat(o)
        for h in (6, 12): o[f'e{h}'] = o[f'f{h}'] - o.groupby('m')[f'f{h}'].transform('mean')
        for g in (.8, .9):
            for n_, q in (('wszystkie', o.z > -99), ('< −2', o.z < -2), ('−2…−1', (o.z >= -2) & (o.z < -1)), ('−1…0', (o.z >= -1) & (o.z < 0)), ('0…1', (o.z >= 0) & (o.z < 1)), ('> 1', o.z >= 1), ('młode < 5 lat', o.n < 60)): x = o[q & (o.k > g)]; e = x.groupby('m').e6.mean().dropna(); E_.append(dict(pula=p, kat=f'górne {100 - g * 100:.0f} %', poz=n_, n=len(x), e6=x.e6.mean(), e12=x.e12.mean(), med12=x.f12.median(), t6=nw(e.values), I6=e[e.index < PT].mean(), II6=e[e.index >= PT].mean(), strata30=100 * (x.f12.dropna() < -30).mean(), wzrost50=100 * (x.f12.dropna() > 50).mean()))
    E_ = pd.DataFrame(E_); print(E_.round(1).to_string(index=False)); E_.round(2).to_csv('../wyniki/r253_zdarzenia.csv', index=False); pd.to_pickle(({a: r[0] for a, r in zip(KL, R)}, BA, s), f'{E}/kat203.pkl')
