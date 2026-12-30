"""Etap 234: pochylenie i stabilność osobno i razem; mniejsza kwota dla nerwowych."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
from d236_spokojne import spokoj, m24
def ini17(*a): global DD_; DD_ = a[0]
def portfel(a):   # nerwowe (albo spokojne) za pół kwoty; dok=1: dokupuj kolejne z 30, aż pieniądze pracują
    kr, okr, koszt, gr, dok, bez = a; rk, R, G = DD_[kr]; bz = set(bez); w, cash, out, n_ = {}, 1., [], []
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; r = [t for t in rk[d] if t not in bz][:30]; r30 = set(r); tot = cash + sum(w.values()); ob = 0.
        for t in [t for t in w if t not in r30]: x = w.pop(t); cash += x; ob += x
        for t in r:
            if t in w or (len(w) >= 10 and not dok): continue
            x = tot / 10 * (.5 if gr is not None and G[d].get(t) == gr else 1)
            if cash < .5 * x: break
            x = min(x, cash); cash -= x; w[t] = x; ob += x
        n_.append(len(w)); w = {t: v * (1 + R[m][t]) for t, v in w.items()}; cash -= koszt * ob; out.append((cash + sum(w.values())) / tot - 1)
    return np.array(out), np.mean(n_)
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, _, KO, _ = Z4.gpw(); rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); K = {m: km[IDX.get_loc(m)] for m in rk}; gk = GP_['WIG20+40+80']; Ru = {m: np.nan_to_num(RW[IDX.get_loc(m)]) for m in IDX}
    with np.errstate(all='ignore'): CU, CG = spokoj(Lw_, K, rk), spokoj(zl['L'], zl['km'], zl['ms'])
    DAN = {}; T = []; ST = ('spokojna', 'zwykła', 'nerwowa')
    for kr, C, v, R, okr, gor in (('USA', CU, rk, Ru, T1, 100), ('GPW', CG, gk[0], gk[1], ('2010-02', '2026-11'), 60)):
        G = {}; X = {}; IND = {}; mk = pd.period_range(*okr, freq='M')
        for m, x in v.items():
            t = np.array(x, int)
            if not len(t): G[m] = {}; continue
            q = C[m][1][74][t]; b = C[m][0][t]; s = np.digitize(q, np.quantile(q, [1 / 3, 2 / 3])); G[m] = dict(zip(t.tolist(), s.tolist()))
            if m + 1 not in mk: continue
            p = np.arange(len(t)); poch = np.where(p < 10, 0, np.where(p < 30, 1, np.where(p < gor, 2, np.where(b > 0, 3, 4)))); r = R[m + 1][t]
            for i in (*range(5), 'top30', 'wsz'):
                for j in (*range(3), 'wsz'): u = (poch == i if isinstance(i, int) else (p < 30) | (i == 'wsz')) & ((s == j) if j != 'wsz' else True); X.setdefault((i, j), {})[m + 1] = r[u].mean() if u.sum() else np.nan; IND.setdefault((i, j), []).append(r[u])
        nz = {0: '1–10', 1: '11–30', 2: f'31–{gor}', 3: 'dalej, rosnące', 4: 'opadające', 'top30': '1–30', 'wsz': 'cała pula'}
        for (i, j), z in X.items(): a = pd.Series(z).reindex(mk).fillna(0).values; h = len(a) // 2; q = np.concatenate(IND[i, j]); T.append(dict(kraj=kr, pochylenie=nz[i], stabilnosc=ST[j] if j != 'wsz' else 'wszystkie', spolek=len(q) / len(mk), CAGR=cagr(a), zm=a.std() * 1200 ** .5 * 10 ** .5 if False else a.std() * 12 ** .5 * 100, Sh=sh(a), DD=dd(a), I=cagr(a[:h]), II=cagr(a[h:]), spad15=100 * np.mean(q < -.15), wzr15=100 * np.mean(q > .15)))
        a, b = (pd.Series(X['top30', j]).reindex(mk).fillna(0).values for j in (0, 2)); print(kr, 'pierwsza 30: spokojne − nerwowe', round((a - b).mean() * 1200, 1), 'pp/rok, t', round(nw(a - b), 1)); DAN[kr] = (v, R, G)
    T = pd.DataFrame(T); T.round(3).to_csv('../wyniki/r284_siatka.csv', index=False)
    for kr, g in T.groupby('kraj', sort=False): print(kr); print(g.drop(columns='kraj').round(1).assign(Sh=g.Sh.round(2)).to_string(index=False))
    V = [('baza', None, 0), ('nerwowe za pół, reszta gotówka', 2, 0), ('nerwowe za pół, dokupuj kolejne', 2, 1), ('kontrola: spokojne za pół, dokupuj kolejne', 0, 1)]; P = []
    with mp.Pool(initializer=ini17, initargs=(DAN,)) as p:
        for kr, okr, o8, k, nt in (('USA', T1, T8, .001, len(TK)), ('GPW', ('2010-02', '2026-11'), ('2007-02', '2009-12'), .003, len(KO))):
            g = np.random.default_rng(219); PL = [tuple(np.nonzero(g.random(nt) < .5)[0].tolist()) for _ in range(40)]; R = p.map(portfel, [(kr, okr, k, a, b, ()) for _, a, b in V], 1); R8 = p.map(portfel, [(kr, o8, k, a, b, ()) for _, a, b in V], 1); H_ = p.map(portfel, [(kr, okr, k, a, b, q) for _, a, b in V for q in PL], 4)
            for j, ((n, _, _), r, z) in enumerate(zip(V, R, R8)): h = len(r[0]) // 2; H = [x[0] for x in H_[40 * j:40 * j + 40]]; P.append(dict(kraj=kr, n=n, spolek=r[1], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:h]), II=cagr(r[0][h:]), r21_23=cagr(r[0][-71:-35]), minus24=m24(r[0]), dd08=dd(z[0]), pol50=np.median([cagr(x) for x in H]), polSh=np.median([sh(x) for x in H]), t=nw(r[0] - R[0][0]) if j else np.nan))
    P = pd.DataFrame(P); print(P.round(1).assign(Sh=P.Sh.round(2), polSh=P.polSh.round(2)).to_string(index=False)); P.round(3).to_csv('../wyniki/r284_kwoty.csv', index=False)
