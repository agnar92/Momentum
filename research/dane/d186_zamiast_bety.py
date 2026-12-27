"""Etap 198: inne filtry ryzyka zamiast bety i ochrona całego portfela, przy sortowaniu po 6 mies."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
J_ = pd.read_parquet('jakosc188.parquet').merge(pd.read_parquet('garp186.parquet')[['D', 't', 'akt']], on=['D', 't']).merge(pd.read_parquet('styl185.parquet')[['D', 't', 'ni0']], on=['D', 't']); J_ = {pd.Period(D, 'M'): {KO[t]: v for t, v in zip(g.t, (g.ocf - g.ni0) / g.akt) if t in KO} for D, g in J_.groupby('D')}; JD = sorted(J_)
SIC = {(r.rok, KO[r.t]): int(r.sic) // 100 if r.sic == r.sic else -1 for r in U.itertuples() if r.t in KO}; r2_ = r2().values; DVx = DV.values; CNT = np.isfinite(Rx).cumsum(0)
def miary(m):   # większa wartość = lepiej (odpadają najmniejsze)
    c = cechy(m); u = c['kap'] & (c['r6'] > -9); L = c['L'][u]; L = L[np.argsort(-c['r6'][u], kind='stable')][:100]; i = IDX.get_loc(m); X = Rx[i - 11:i + 1, L]; y = sr_[i - 11:i + 1]; b = beta(i, L, 60); b1 = np.nan_to_num(beta(i, L, 12), nan=1.); v = np.nanstd(X, 0); a = max(0, i - 59); Z, z = Rx[a:i + 1, L], sr_[a:i + 1]; dn = z < 0; G_ = np.exp(CUM[i - 12:i + 1, L] - CUM[i, L]); q = max([d for d in JD if d <= m and d.year == m.year], default=None)
    bd = np.nanmean(np.where(dn[:, None], Z, np.nan), 0) / z[dn].mean()
    M = {'beta': -b, 'niska beta': b, 'zmienność': -v, 'zmienność własna': -np.nanstd(X - b1 * y[:, None], 0), 'beta spadkowa': -bd, 'spadek w 12 mies.': (G_ / np.maximum.accumulate(G_, 0) - 1).min(0), 'gładkość wzrostu': r2_[i, L], 'miesiące na plusie': np.nanmean(X > 0, 0), 'blisko szczytu': 1 / G_.max(0), 'mały ostatni miesiąc': -Rx[i, L], 'rosnący obrót': np.nanmean(DVx[i - 2:i + 1, L], 0) / np.nanmean(DVx[i - 11:i + 1, L], 0), 'gotówka > zysk': np.array([J_[q].get(t, np.nan) if q else np.nan for t in L]), 'większa spółka': np.array([KAP.get((m.year, TK[t]), 0) for t in L], float) * np.exp(CUM[i, L] - CUM[IDX.get_loc(pd.Period(f'{m.year}-01', 'M')), L]), 'dłużej na giełdzie': np.minimum(CNT[i, L], 60).astype(float)}
    return m, (L, M, v, b)
def st0(d): global DM; DM = d
def bieg3(a):
    """(od, do, miara, odsetek, N, K, ziarno, opcje)"""
    od, do, mi, q, N, K, zi, op = a; MM_ = pd.period_range(od, do, freq='M'); w = {}; g0 = 1.; r = np.empty(len(MM_)); los = np.random.default_rng(zi).random(len(TK)) if zi is not None else None; hist = []
    for n, m in enumerate(MM_):
        L, M, v, b = DM[m - 1]; i = IDX.get_loc(m); x = los[L] if los is not None else M[mi] if mi else None
        if op.get('b2'): ok = np.nan_to_num(b, nan=9) < 2
        elif x is not None and q: f = np.isfinite(x); prog = np.nanquantile(x[f], q) if f.any() else -np.inf; ok = np.where(f, x >= prog, True); 
        else: ok = np.ones(len(L), bool)
        P_ = list(L[ok]); vv = dict(zip(L, v)); cel = [t for t in w if t in set(P_[:K * N])]
        for t in P_:
            if len(cel) >= N: break
            if t in cel: continue
            if op.get('sek') and sum(SIC.get((m.year, z), -1) == SIC.get((m.year, t), -2) for z in cel) >= op['sek']: continue
            cel.append(t)
        wg = np.array([1 / max(vv.get(t, .1), .02) if op.get('iv') else 1. for t in cel]); wg = wg / wg.sum() * len(cel) / N; eks = 1.
        if op.get('sma'): j = i - 1; eks = float(lsp[j] > np.log(np.exp(lsp[j - op['sma'] + 1:j + 1]).mean()))
        if op.get('vt'): h = np.mean([RW[i - 6:i, t] for t in cel], 0); eks = min(1., op['vt'] / max(h.std() * 12 ** .5, .01))
        nw_ = {t: a * eks for t, a in zip(cel, wg)}; k = .001 * sum(abs(nw_.get(t, 0) - w.get(t, 0)) for t in set(nw_) | set(w)); xr = RW[i]; g = sum(a * xr[t] for t, a in nw_.items()); r[n] = g - k; w = {t: a * (1 + xr[t]) / (1 + g) for t, a in nw_.items()}
        if op.get('sma') and not eks: w = {}
    return r
US6 = [(N, K) for N in (5, 10, 20) for K in (1, 3)]
if __name__ == '__main__':
    with mp.Pool() as p: dm = dict(p.map(miary, pd.period_range('2008-01', '2026-10', freq='M'), 4))
    MI = list(dm[pd.Period('2020-01', 'M')][1]); OP = {'nic': {}, 'beta < 2': dict(b2=1), 'SPY < śr. 10 → gotówka': dict(sma=10), 'SPY < śr. 12 → gotówka': dict(sma=12), 'wagi wg zmienności': dict(iv=1), 'cel zmienności 20 %': dict(vt=.2), 'max 2 z branży': dict(sek=2), 'max 3 z branży': dict(sek=3), 'beta < 2 + SPY śr. 12': dict(b2=1, sma=12), 'beta < 2 + max 2 z branży': dict(b2=1, sek=2)}; QS = (.2, .4, .6); T1, T8 = ('2012-02', '2026-11'), ('2008-02', '2012-01')
    KL = [(mi, q, None, {}) for mi in MI for q in QS] + [(None, 0, None, o) for o in OP.values()]; A = [(*T, mi, q, N, K, z, o) for T in (T1, T8) for mi, q, z, o in KL for N, K in US6]; AL = [(*T1, 'x', q, N, K, z, {}) for q in QS for z in range(40) for N, K in US6]
    with mp.Pool(initializer=st0, initargs=(dm,)) as p: R = p.map(bieg3, A + AL, 6)
    s = SR.loc['2012-02':'2026-11'].values; H = 89; md = lambda f, X: float(np.median([f(x) for x in X])); sh = lambda x: x.mean() / x.std() * 12 ** .5; n = len(KL); T = []
    def op_(X): return dict(CAGR=md(cagr, X), DD=md(dd, X), Sh=md(sh, X), Sh1=md(lambda x: sh(x[:H]), X), Sh2=md(lambda x: sh(x[H:]), X), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), do2023=md(lambda x: cagr(x[:143]), X), bijeSPY=sum(cagr(x) > cagr(s) for x in X))
    LO = {q: [op_(R[2 * n * 6 + (qi * 40 + z) * 6:][:6]) for z in range(40)] for qi, q in enumerate(QS)}
    for j, (mi, q, _, o) in enumerate(KL):
        w = dict(co=mi or list(OP)[j - len(MI) * 3], odpada=100 * q, **op_(R[j * 6:j * 6 + 6])); X8 = R[(n + j) * 6:(n + j) * 6 + 6]; w |= dict(c08=md(cagr, X8), dd08=md(dd, X8))
        if q: w |= dict(los_Sh=100 * np.mean([z['Sh'] < w['Sh'] for z in LO[q]]), los_DD=100 * np.mean([z['DD'] < w['DD'] for z in LO[q]]), los_CAGR=100 * np.mean([z['CAGR'] < w['CAGR'] for z in LO[q]]))
        T.append(w)
    T = pd.DataFrame(T); print('SPY', op_([s])); print('losowe mediany', {q: (round(np.median([z['CAGR'] for z in LO[q]]), 1), round(np.median([z['DD'] for z in LO[q]]), 1), round(np.median([z['Sh'] for z in LO[q]]), 2)) for q in QS}); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r248_zamiast_bety.csv', index=False); pd.to_pickle((KL, OP, R[:n * 6]), f'{E}/zb198.pkl')
