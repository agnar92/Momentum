"""Etap 208: ranking po kącie linii z 26-52 tygodni (kursy tygodniowe), >= 10 mld USD."""
from d201_okna import *   # noqa: F403
import os
WT = list(range(26, 53))
def tygodnie():
    D = pd.read_pickle(os.environ['TYG']); ix = pd.date_range('2006-01-01', '2026-12-27', freq='W'); me = IDX.to_timestamp(how='end').normalize(); xm = me.values.astype('datetime64[D]').astype(float); xw = ix.values.astype('datetime64[D]').astype(float); L = np.full((len(ix), len(TK)), np.nan); zr = np.zeros(len(TK), int)
    LM = np.where(FIN, CUM, np.nan); km = np.searchsorted(xw - 2, xm, side='right') - 1   # tydzień (etykieta = niedziela po nim) jest znany, gdy jego piątek nie wypada po końcu miesiąca
    for t, n in enumerate(TK):
        f = np.nonzero(FIN[:, t])[0]
        if len(f) < 3: continue
        q = D.get(n); ok = False
        if q is not None:
            y = np.log(q.where(q > 0)).reindex(ix).ffill(limit=2).values; a = np.diff(y[np.clip(km, 0, len(ix) - 1)]); b = np.diff(LM[:, t]); g = np.isfinite(a) & np.isfinite(b); ok = g.sum() >= 6 and np.isfinite(y[km[f[-1]]]) and np.median(np.abs(a[g] - b[g])) < .05 and np.corrcoef(a[g], b[g])[0, 1] > .8
        if ok: L[:, t] = y; zr[t] = 2
        else: w = (xw >= xm[f[0]]) & (xw <= xm[f[-1]] + 6); L[w, t] = np.interp(xw[w] - 2, xm[f], LM[f, t]); zr[t] = 1
    return L, km, zr
def katy(a):
    m, i = a; o = {}
    for W in WT:
        Y = Lw[i - W + 1:i + 1]; g = np.isfinite(Y); n = g.sum(0); x = np.arange(W)[:, None] * g; Y0 = np.where(g, Y, 0); xs = x.sum(0); ys = Y0.sum(0); nn = np.maximum(n, 1); b = ((x * Y0).sum(0) - xs * ys / nn) / np.maximum((x * x).sum(0) - xs * xs / nn, 1e-9); o[m, W, 6] = (np.where((n >= 26) & g[-1], b * 52, np.nan), np.zeros(len(TK)), None)
    k = np.nanmean([pd.Series(o[m, W, 6][0]).rank(pct=True).values for W in WT], 0); o[m, 'śr. 26–52', 6] = (k, np.zeros(len(TK)), None); return o
def stw(a): global Lw; Lw = a
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); Lw_, km, zr = tygodnie(); s = SR.loc[T1[0]:T1[1]].values; PU = {m: pula('10mld', m) for m in AM}
    print('udział spółek z puli z prawdziwymi kursami tygodniowymi, %:', {y: round(100 * np.mean(np.concatenate([zr[PU[m]] == 2 for m in AM if m.year == y]))) for y in range(2008, 2027, 3)})
    with mp.Pool(initializer=stw, initargs=(Lw_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items()}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    KL = [(t, W, N, l) for t in ('T1', 'T8') for W in [*WT, 'śr. 26–52'] for N in NN for l in ('bez bety', '< 2')]; rng = np.random.default_rng(7); PO = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0]) for _ in range(15)]; PO = [(p, tuple(np.setdiff1d(np.arange(len(TK)), p))) for p in PO]; B = [(*T1, W, 10, VT, 2, h) for p in PO for h in p for W in WT]
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: R = dict(zip(KL, p.map(go, [(*dict(T1=T1, T8=T8)[t], W, N, VT, LIM[l], ()) for t, W, N, l in KL], 4))); Y = p.map(go, B, 16)
    T = []; md = lambda f, X: float(np.median([f(x) for x in X])); H = 89
    for l in ('bez bety', '< 2'):
        for W in [*WT, 'śr. 26–52']: X, X8 = ([R[t, W, N, l][0] for N in NN] for t in ('T1', 'T8')); T.append(dict(beta=l, tyg=W, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(sh, X), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), ShI=md(lambda x: sh(x[:H]), X), ShII=md(lambda x: sh(x[H:]), X), c08=md(cagr, X8), dd08=md(dd, X8), **{f'N{N}': cagr(x) for N, x in zip(NN, X)}))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r258_tygodnie.csv', index=False); MI = {}
    for l, g in T.groupby('beta', sort=False):
        g = g[g.tyg != 'śr. 26–52'].set_index('tyg'); a, b = g.ShI.idxmax(), g.ShII.idxmax(); print(l, 'najlepsze I:', a, '-> II miejsce', int(g.ShII.rank(ascending=False)[a]), '| II:', b, '-> I miejsce', int(g.ShI.rank(ascending=False)[b]), 'korelacja', round(g.ShI.corr(g.ShII, method='spearman'), 2), '| wg zysku I', g.I.idxmax(), 'II', g.II.idxmax(), 'mediana wszystkich', round(g.CAGR.median(), 1), 'min-max', round(g.CAGR.min(), 1), round(g.CAGR.max(), 1))
        Q = np.array([np.log1p([R['T1', W, N, l][0] for N in NN]) for W in WT]); n = Q.shape[2]; rg = np.random.default_rng(1); w = np.zeros(len(WT))
        for _ in range(4000): ii = np.concatenate([(np.arange(12) + z) % n for z in rg.integers(0, n, n // 12 + 1)])[:n]; w[np.median(Q[:, :, ii].sum(2), 1).argmax()] += 1
        w = 100 * w / 4000; MI[l] = w; print('  bootstrap, jak często wygrywa (%):', {W: round(v, 1) for W, v in zip(WT, w)}); print('  26-34', w[:9].sum().round(), '35-43', w[9:18].sum().round(), '44-52', w[18:].sum().round())
        for ok in (None, 60): o = [krocz({W: np.r_[R['T8', W, N, l][0], R['T1', W, N, l][0]] for W in WT}, WT, okno=ok) for N in NN]; print('  kroczący', ok or 'cała', [round(float(cagr(x[0])), 1) for x in o], 'mediana', round(md(cagr, [x[0] for x in o]), 1), round(md(dd, [x[0] for x in o])), 'wybory 10:', o[1][1])
    C, Q = (np.array([f(y[0]) for y in Y]).reshape(-1, 2, len(WT)) for f in (cagr, sh)); b = Q.argmax(2); print('podział spółek:', dict(pd.Series([WT[x] for x in b.ravel()]).value_counts()), 'wybrane -> druga połowa', round(np.median([C[i, 1 - h, b[i, h]] for i in range(len(C)) for h in (0, 1)]), 1), 'mediana wg okna', dict(zip(WT, np.median(C, (0, 1)).round(1).tolist())))
    f, ax = plt.subplots(figsize=(11, 5.5))
    for l, c, n in (('< 2', 'tab:blue', 'beta < 2'), ('bez bety', 'tab:red', 'bez bety')): g = T[(T.beta == l) & (T.tyg != 'śr. 26–52')]; ax.plot(WT, g.CAGR, 'o-', color=c, lw=2, label=n)
    ax.axhline(cagr(s), color='gray', ls='--', label=f'S&P 500: {cagr(s):.1f} %'.replace('.', ',')); ax.set_xticks(WT); ax.set_ylim(0); ax.grid(alpha=.3); ax.legend(); ax.set_xlabel('Z ilu tygodni liczony kąt'); ax.set_ylabel('Zysk rocznie, %'); ax.set_title('Zysk według długości linii, 2012–2026 (typowo dla 5 / 10 / 20 spółek)'); plt.tight_layout(); plt.savefig('../wyniki/r258_tygodnie.png', dpi=130)
