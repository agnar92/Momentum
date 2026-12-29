"""Etap 207: czy okno 9 mies. jest dobrane pod dane (wszystkie okna 3-18, wybór bez podglądania, podział spółek na pół)."""
import multiprocessing as mp
import d200_kat_beta as K2
from d200_kat_beta import *   # noqa: F403
OK = list(range(3, 19)); T1, T8 = ('2012-02', '2026-11'), ('2008-02', '2012-01'); VT = dict(K=3, vt=.25); sh = lambda x: x.mean() / x.std() * 12 ** .5
def lw(a): m, W = a; return (m, W, 6), linia(IDX.get_loc(m), W, min(W, 6))
def sred(LN, m):  # średnie miejsce kąta z okien 6-12
    k = np.nanmean([pd.Series(LN[m, W, 6][0]).rank(pct=True).values for W in range(6, 13)], 0); return k, LN[m, 9, 6][1], None
def mac(AM):
    with mp.Pool() as p: LN = dict(p.map(lw, [(m, W) for m in AM for W in OK], 32)); BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    with np.errstate(all='ignore'): LN |= {(m, 'śr. 6–12', 6): sred(LN, m) for m in AM}
    return LN, BT
def init(*a): s6(*a); Z.LN, Z.PU, Z.BT = a
def krocz(X, W_, lat0=48, okno=None):  # X: okno -> pełna seria od II 2008; co 12 mies. najlepszy Sharpe z przeszłości
    out, wyb = [], []
    for q in range(lat0, len(X[W_[0]]), 12): a = 0 if okno is None else max(0, q - okno); b = max(W_, key=lambda w: sh(X[w][a:q])); out.append(X[b][q:q + 12]); wyb.append(b)
    return np.concatenate(out), wyb
def tabela(R, KL, s, H=89):
    T = []
    for l in ('bez bety', '< 2'):
        for W in [*OK, 'śr. 6–12']:
            X, X8 = ([R[t, W, N, l][0] for N in NN] for t in ('T1', 'T8')); md = lambda f, X: float(np.median([f(x) for x in X])); T.append(dict(beta=l, okno=W, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(sh, X), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), ShI=md(lambda x: sh(x[:H]), X), ShII=md(lambda x: sh(x[H:]), X), c08=md(cagr, X8), dd08=md(dd, X8), **{f'N{N}': cagr(x) for N, x in zip(NN, X)}, **{f'dd{N}': dd(x) for N, x in zip(NN, X)}))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False))
    for l, g in T.groupby('beta', sort=False): g = g[g.okno != 'śr. 6–12'].set_index('okno'); a, b = g.ShI.idxmax(), g.ShII.idxmax(); print(l, '| najlepsze na I:', a, f'-> w II {g.II[a]:.1f}, miejsce', int(g.ShII.rank(ascending=False)[a]), '| na II:', b, f'-> w I {g.I[b]:.1f}, miejsce', int(g.ShI.rank(ascending=False)[b]), '| 9: miejsca', int(g.ShI.rank(ascending=False)[9]), int(g.ShII.rank(ascending=False)[9]), '| mediana okien I/II', round(g.I.median(), 1), round(g.II.median(), 1), 'korelacja', round(g.ShI.corr(g.ShII, method='spearman'), 2))
    for l in ('bez bety', '< 2'):
        for W_ in (OK, list(range(6, 13))):
            for ok in (None, 60):
                o = []
                for N in NN: X = {W: np.r_[R['T8', W, N, l][0], R['T1', W, N, l][0]] for W in W_}; r, w = krocz(X, W_, okno=ok); o.append(r); ww = w if N == 10 else locals().get('ww')
                print('kroczący', l, f'okna {W_[0]}-{W_[-1]}', 'historia', ok or 'cała', 'mediana', round(np.median([cagr(x) for x in o]), 1), round(np.median([dd(x) for x in o])), 'Sharpe', round(np.median([sh(x) for x in o]), 2), '| 5/10/20:', [round(cagr(x), 1) for x in o], 'wybory (10):', ww)
    return T
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); LN, BT = mac(AM); PU = {m: pula('10mld', m) for m in AM}; s = SR.loc[T1[0]:T1[1]].values
    KL = [(t, W, N, l) for t in ('T1', 'T8') for W in [*OK, 'śr. 6–12'] for N in NN for l in ('bez bety', '< 2')]
    rng = np.random.default_rng(7); PO = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0]) for _ in range(30)]; PO = [(p, tuple(np.setdiff1d(np.arange(len(TK)), p))) for p in PO]
    B = [(*T1, W, 10, VT, 2, h) for p in PO for h in p for W in OK]
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: R = dict(zip(KL, p.map(go, [(*dict(T1=T1, T8=T8)[t], W, N, VT, LIM[l], ()) for t, W, N, l in KL], 4))); Y = p.map(go, B, 16)
    T = tabela(R, KL, s); T.round(3).to_csv('../wyniki/r257_okna.csv', index=False); pd.to_pickle(R, f'{E}/okna207.pkl')
    C = np.array([cagr(y[0]) for y in Y]).reshape(30, 2, 16); Q = np.array([sh(y[0]) for y in Y]).reshape(30, 2, 16); b = Q.argmax(2); poza = np.array([[C[i, 1 - h, b[i, h]] for h in (0, 1)] for i in range(30)]).ravel()
    print('podział spółek: wybrane na 1. połowie -> wynik na 2.', np.median(poza).round(1), '| stałe 9', np.median(C[:, :, 6]).round(1), '| mediana okien', np.median(C).round(1), '| zawyżony (na tej samej)', np.median([C[i, h, b[i, h]] for i in range(30) for h in (0, 1)]).round(1), '| najczęściej wybierane', dict(pd.Series([OK[x] for x in b.ravel()]).value_counts())); print('mediana wg okna', dict(zip(OK, np.median(C, (0, 1)).round(1))))
