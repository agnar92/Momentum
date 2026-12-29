"""Etap 214: sposoby na ostrą krawędź okna 30 tygodni (średnie z okien, regresja ważona, łagodniejsza sprzedaż)."""
from d204_cem10_kat import *   # noqa: F403
OKN = list(range(22, 57)); HL = (5, 7, 8, 10, 11, 13, 14, 16, 17, 20, 23, 26, 29); N5 = (5, 8, 10, 15, 20)
def nach(Y, w):   # ważone nachylenie log kursu na tydzień, najnowszy tydzień = ostatni wiersz
    g = np.isfinite(Y); wg = w[:, None] * g; x = np.arange(len(w))[:, None]; Y0 = np.where(g, Y, 0); S = np.maximum(wg.sum(0), 1e-12); mx = (wg * x).sum(0) / S; my = (wg * Y0).sum(0) / S; b = (wg * (x - mx) * (Y0 - my)).sum(0) / np.maximum((wg * (x - mx) ** 2).sum(0), 1e-12); return b, (g.sum(0) >= min(26, len(w))) & g[-1]
def stl(a): global Lw; Lw = a
def met(a):
    m, i, P = a; o = {}; z0 = np.zeros(len(TK)); f = lambda k: (k, z0, None)
    for W in OKN: b, ok_ = nach(Lw[i - W + 1:i + 1], np.ones(W)); o[m, W, 6] = f(np.where(ok_, b, np.nan))
    n = min(104, i + 1)
    for h in HL: b, ok_ = nach(Lw[i - n + 1:i + 1], .5 ** (np.arange(n)[::-1] / h)); o[m, f'w{h}', 6] = f(np.where(ok_, b, np.nan))
    def sr(Q): k = np.full(len(TK), np.nan); k[P] = np.nanmean([pd.Series(o[m, W, 6][0][P]).rank(pct=True).values for W in Q], 0); return f(k)
    o[m, 'śr 26–39', 6] = sr(range(26, 40)); o[m, 'śr 26–52', 6] = sr(range(26, 53)); o[m, 'śr 30/39/52', 6] = sr((30, 39, 52)); o[m, 'nach 26–52', 6] = f(np.nanmean([o[m, W, 6][0] for W in range(26, 53)], 0)); return o
def ranmin(d, Lb, ran):
    r = dict(ran)
    for W in (30, 39, 52):
        k = Z.LN[d, W, 6][0]; q = Lb[np.isfinite(k[Lb])]
        for j, t in enumerate(q[np.argsort(-k[q], kind='stable')]): r[t] = min(r.get(t, 9999), j)
    return r
def w9(a):
    n, W, lag, N = a; import d204_cem10_kat as D4
    s0 = D4.SRC; D4.SRC = s0.replace('ran = {t: j for j, t in enumerate(Lb)}', 'ran = RANMIN(d, Lb, {t: j for j, t in enumerate(Lb)})') if lag else s0; Z.RANMIN = ranmin
    try: r, top, _, _, tr = kat(T1, N, dict(K=3, vt=.25), W=W); r8 = kat(T8, N, dict(K=3, vt=.25), W=W)[0]; b3 = kat(T1, N, dict(K=3, vt=.25), W=W, bez_=top[:3])[0]
    finally: D4.SRC = s0
    return r, r8, b3, len(tr) / 14.83
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); L_, km, zr = tygodnie(); s = SR.loc[T1[0]:T1[1]].values; PU = {m: pula('10mld', m) for m in AM}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    with mp.Pool(initializer=stl, initargs=(L_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(met, [(m, km[IDX.get_loc(m)], PU[m]) for m in AM], 4) for k, v in d.items()}
    K_ = [('30 tygodni (strona)', 30, 0), ('39 tygodni', 39, 0), ('średnia miejsc 26–39', 'śr 26–39', 0), ('średnia miejsc 26–52', 'śr 26–52', 0), ('średnia miejsc 30/39/52', 'śr 30/39/52', 0), ('średnie nachylenie 26–52', 'nach 26–52', 0)] + [(f'ważona, połowa po {h} tyg.', f'w{h}', 0) for h in (8, 10, 13, 17, 20, 26)] + [('30 tyg., łagodna sprzedaż', 30, 1), ('30/39/52, łagodna sprzedaż', 'śr 30/39/52', 1), ('ważona 13, łagodna sprzedaż', 'w13', 1)]
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: O = p.map(w9, [(n, W, g, N) for n, W, g in K_ for N in N5], 1)
    def top(m, W, k): L = PU[m]; v = LN[m, W, 6][0]; L = L[np.isfinite(v[L]) & (np.nan_to_num(BT[m][L], nan=9) < 2)]; return L[np.argsort(-v[L], kind='stable')][:k]
    SAS = {30: (26, 34), 39: (35, 43)} | {f'w{h}': (f'w{h - 3}', f'w{h + 3}') for h in (8, 10, 13, 17, 20, 26)}; am = [m for m in AM if m.year >= 2012]; B = [O[j][0] for j in range(5)]; md = lambda f, X: float(np.median([f(x) for x in X])); T = []
    for j, (n, W, g) in enumerate(K_):
        q = O[5 * j:5 * j + 5]; X = [x[0] for x in q]; df = np.mean([a - b for a, b in zip(X, B)], 0); zost = np.mean([np.isin(top(m, W, 10), top(m + 1, W, 30)).mean() for m in am[:-1]]); sa = np.mean([np.isin(top(m, W, 10), top(m, V, 10)).mean() for m in am for V in SAS[W]]) if W in SAS else np.nan
        T.append(dict(n=n, CAGR=md(cagr, X), najg=min(map(cagr, X)), DD=md(dd, X), DDnajg=min(map(dd, X)), Sharpe=md(sh, X), I=md(lambda x: cagr(x[:89]), X), II=md(lambda x: cagr(x[89:]), X), bez3=md(cagr, [x[2] for x in q]), c08=md(cagr, [x[1] for x in q]), dd08=md(dd, [x[1] for x in q]), rozn=df.mean() * 1200, t=nw(df) if j else 0, rI=df[:89].mean() * 1200, rII=df[89:].mean() * 1200, zakupy10=q[2][3], N10=cagr(X[2]), N10dd=dd(X[2]), zostaje=100 * zost, sasiad=100 * sa))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r264_krawedz.csv', index=False)
    print('wspólne z sąsiadem ±4/±3 dla 30:', round(np.mean([np.isin(top(m, 30, 10), top(m, 39, 10)).mean() for m in am]), 2), '30 vs 39')
