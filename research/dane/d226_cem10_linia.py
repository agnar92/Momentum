"""Etap 226: CEM10 wobec listy z linią 30 tyg. – ten sam kod, z podatkiem i bez."""
from d217_trzy_uzycia import *   # noqa: F403
def ini13(*a): global RK, PU, MA; RK, PU, MA = a
def bieg13(a):
    met, okr, bez, pod = a; N = 10; bz = set(bez); w, bs, cash, out, wk, zak, strata, brut = {}, {}, 1., [], {}, 0, 0., 0.; ms = pd.period_range(*okr, freq='M')
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; r = [t for t in (RK if met != 'cem' else PU)[d] if t not in bz]; r30 = set(r[:30])
        for t in list(w):
            if not ((GW[i, t] > SM10[i, t] and FIN[i, t]) if met == 'cem' else (t in r30 and FIN[i, t])): x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if met == 'cem':
            K = []
            if lsp[i] > np.log(np.exp(lsp[i - 11:i + 1]).mean()): mo = {t: np.exp(CUM[i, t] - CUM[i - 6, t]) - 1 for t in r if FIN[i, t] and FIN[i - 6, t] and GW[i, t] > SM10[i, t]}; K = sorted((t for t in mo if mo[t] > .3), key=lambda t: -mo[t])
        else: K = r[:30] if met == 'linia' or not MA['tydz., pod chmurą'].get(d, False) else []
        for t in [t for t in K if t not in w][:N - len(w)]:
            x = min(tot / N, cash)
            if x <= 1e-9: break
            cash -= x; w[t] = bs[t] = x; ob += x; zak += 1
        for t, v in w.items(): wk[t] = wk.get(t, 0) + v / tot * RW[i + 1][t]
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), sorted(wk, key=wk.get)[::-1], zak / len(out) * 12
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; pu = {m: pula('10mld', m) for m in rk}; ma = spy_ich(); s = SR.loc[T1[0]:T1[1]].values; V = ('linia', 'linia + hamulec', 'cem'); rng = np.random.default_rng(219); PL = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0]) for _ in range(40)]
    with mp.Pool(initializer=ini13, initargs=(rk, pu, ma)) as p: R = p.map(bieg13, [(v, T1, (), 0) for v in V], 1); P_ = p.map(bieg13, [(v, T1, (), 1) for v in V], 1); R8 = p.map(bieg13, [(v, T8, (), 0) for v in V], 1); B = {n: p.map(bieg13, [(v, T1, tuple(q[1][:n]), 0) for v, q in zip(V, R)], 1) for n in (3, 10)}; H_ = p.map(bieg13, [(v, T1, q, 0) for v in V for q in PL], 4)
    h = lambda j: [x[0] for x in H_[40 * j:40 * j + 40]]; W = pd.DataFrame([dict(n=v, CAGR=cagr(R[j][0]), DD=dd(R[j][0]), Sh=sh(R[j][0]), I=cagr(R[j][0][:89]), II=cagr(R[j][0][89:]), bez3=cagr(B[3][j][0]), bez10=cagr(B[10][j][0]), pol50=np.median([cagr(x) for x in h(j)]), pol10=np.quantile([cagr(x) for x in h(j)], .1), polDD=np.median([dd(x) for x in h(j)]), c08=cagr(R8[j][0]), dd08=dd(R8[j][0]), po_podatku=cagr(P_[j][0]), t_SPY=nw(R[j][0] - s), zakupy=R[j][2], top=' '.join(TK[t] for t in R[j][1][:5])) for j, v in enumerate(V)])
    g = np.prod(1 + s); print('SPY', round(cagr(s), 1), round(dd(s)), round(sh(s), 2), 'po podatku', round(((1 + .81 * (g - 1)) ** (12 / len(s)) - 1) * 100, 1)); print(W.round(1).assign(Sh=W.Sh.round(2)).to_string(index=False)); W.round(3).to_csv('../wyniki/r276_cem10_linia.csv', index=False)
    for a in (0, 1): q = R[a][0] - R[2][0]; print(V[a], '− CEM10', round(q.mean() * 1200, 1), 'pp/rok, t', round(nw(q), 2), 'połowy', round(q[:89].mean() * 1200, 1), round(q[89:].mean() * 1200, 1), 'połówki wygrane %', round(100 * np.mean([cagr(x) > cagr(y) for x, y in zip(h(a), h(2))])), 'płytszy spadek %', round(100 * np.mean([dd(x) > dd(y) for x, y in zip(h(a), h(2))])))
    y = np.array([m.year for m in pd.period_range(*T1, freq='M')]); print(pd.DataFrame({k: {v: round(100 * (np.prod(1 + r[y == v]) - 1)) for v in np.unique(y)} for k, r in zip((*V, 'SPY'), (*[r[0] for r in R], s))}).T.to_string())
