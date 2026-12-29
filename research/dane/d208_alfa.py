"""Etap 213: alfa (regresja do SPY) jako ranking lub warunek na liście z kątem 30 tygodni."""
from d204_cem10_kat import *   # noqa: F403
OA = (7, 12, 24, 36, 60)
def alfa(m):
    i = IDX.get_loc(m); o = {}
    for W in OA:
        a = max(0, i - W + 1); y = RW[a:i + 1]; g = FIN[a:i + 1] & np.isfinite(y); x = np.broadcast_to(np.asarray(sr_)[a:i + 1, None], y.shape); n = g.sum(0); nn = np.maximum(n, 3); Y = np.where(g, y, 0.); X = np.where(g, x, 0.); mx, my = X.sum(0) / nn, Y.sum(0) / nn; xc = np.where(g, x - mx, 0); yc = np.where(g, y - my, 0.); sx = np.maximum((xc ** 2).sum(0), 1e-12); b = (xc * yc).sum(0) / sx; al = my - b * mx; e = np.where(g, yc - b * xc, 0); se = np.sqrt((e ** 2).sum(0) / np.maximum(n - 2, 1) * (1 / nn + mx ** 2 / sx)); ok_ = (n >= min(W, 24)) & g[-1]; o[W] = (np.where(ok_, al, np.nan), np.where(ok_, al / np.maximum(se, 1e-9), np.nan))
    return o
def w8(a):
    n, N, W, wa, lim = a; o = dict(K=3, vt=.25); Z.PU = PULE[wa]; bt0 = Z.BT
    if lim: Z.BT = {m: np.zeros(len(TK)) for m in bt0}
    r, top, *_ = kat(T1, N, o, W=W); r8 = kat(T8, N, o, W=W)[0]; b3 = kat(T1, N, o, W=W, bez_=top[:3])[0]; Z.BT = bt0; return n, N, r, r8, b3, [TK[t] for t in top[:3]]
def ini(LN, PULE_, BT): global PULE; PULE = PULE_; init(LN, PULE['baza'], BT)
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); L_, km, zr = tygodnie(); s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=stw, initargs=(L_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items() if k[1] == 30}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM]))); AL = dict(zip(AM, p.map(alfa, AM, 8)))
    P0 = {m: pula('10mld', m) for m in AM}; PULE = {'baza': P0}; zer = np.zeros(len(TK)); rk = lambda v, L: pd.Series(v[L]).rank(pct=True).values
    for W in OA:
        PULE[f'>0 {W}'] = {m: P0[m][AL[m][W][0][P0[m]] > 0] for m in AM}; PULE[f'pół {W}'] = {m: P0[m][rk(AL[m][W][0], P0[m]) > .5] for m in AM}
        for m in AM: LN[m, f'a{W}', 6] = (AL[m][W][0], zer, None); LN[m, f't{W}', 6] = (AL[m][W][1], zer, None); k = np.full(len(TK), np.nan); L = P0[m]; k[L] = (rk(LN[m, 30, 6][0], L) + rk(AL[m][W][0], L)) / 2; LN[m, f's{W}', 6] = (k, zer, None)
    K_ = [('kąt (baza)', 30, 'baza', 0), ('kąt bez bety', 30, 'baza', 1)] + [q for W in OA for q in ((f'ranking alfa {W}', f'a{W}', 'baza', 0), (f'ranking alfa {W}, bez bety', f'a{W}', 'baza', 1), (f'ranking t alfy {W}', f't{W}', 'baza', 0), (f'kąt + alfa > 0 z {W}', 30, f'>0 {W}', 0), (f'kąt + górna połowa alfy {W}', 30, f'pół {W}', 0), (f'średnia miejsc kąt i alfa {W}', f's{W}', 'baza', 0))]
    with mp.Pool(initializer=ini, initargs=(LN, PULE, BT)) as p: O = p.map(w8, [(n, N, W, wa, l) for n, W, wa, l in K_ for N in (5, 10, 20)], 1)
    B = {N: r for n, N, r, *_ in O if n == 'kąt (baza)'}; md = lambda f, X: float(np.median([f(x) for x in X])); T = []
    for j, (n, *_) in enumerate(K_):
        q = O[3 * j:3 * j + 3]; X = [x[2] for x in q]; X8 = [x[3] for x in q]; df = np.mean([x[2] - B[x[1]] for x in q], 0); c = X[1]
        T.append(dict(n=n, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(sh, X), I=md(lambda x: cagr(x[:89]), X), II=md(lambda x: cagr(x[89:]), X), bez3=md(cagr, [x[4] for x in q]), c08=md(cagr, X8), dd08=md(dd, X8), rozn=df.mean() * 1200, t=nw(df) if n != 'kąt (baza)' else 0, rI=df[:89].mean() * 1200, rII=df[89:].mean() * 1200, N10=cagr(c), N10dd=dd(c), N10Sh=sh(c), top=' '.join(q[1][5])))
    T = pd.DataFrame(T); print('SPY', round(cagr(s), 1), round(dd(s)), round(sh(s), 2)); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r263_alfa.csv', index=False)
    d = AM; kor = {W: np.mean([pd.Series(LN[m, 30, 6][0][P0[m]]).corr(pd.Series(AL[m][W][0][P0[m]]), method='spearman') for m in d]) for W in OA}; wsp = {W: np.mean([np.mean(AL[m][W][0][(L := P0[m][np.nan_to_num(BT[m][P0[m]], nan=9) < 2])[np.argsort(-np.nan_to_num(LN[m, 30, 6][0][L], nan=-9))[:10]]] > 0) for m in d]) for W in OA}; print('korelacja rang kąt–alfa', {k: round(float(v), 2) for k, v in kor.items()}, 'udział pierwszej 10 z alfą > 0', {k: round(float(v), 2) for k, v in wsp.items()})
