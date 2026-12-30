"""Etap 220: linia i Ichimoku w obu rolach - jako „tak / nie” i jako ranking."""
from d217_trzy_uzycia import *   # noqa: F403
if __name__ == '__main__':
    rk, en, ex = przygotuj(); Lw_, km, _ = tygodnie(); ci = cechy_i(Lw_, km); AM = list(rk['kąt']); s = SR.loc[T1[0]:T1[1]].values; MM = pd.period_range(*T1, freq='M')
    for q in ('od Kijun', 'od chmury', 'Tenkan − Kijun'): rk[q] = {m: (lambda P, v: P[np.isfinite(v)][np.argsort(-v[np.isfinite(v)], kind='stable')])(rk['kąt'][m], ci[q][IDX.get_loc(m), rk['kąt'][m]]) for m in AM}
    W30 = {m: Lw_[km[IDX.get_loc(m)] - 29:km[IDX.get_loc(m)] + 1] for m in AM}; x = np.arange(30) - 14.5
    def tn(f):
        o, il = [], []
        for m in MM: d = m - 1; P = rk['kąt'][d]; L = P[f(d, P)]; o.append(RW[IDX.get_loc(m), L].mean()); il.append(len(L) / len(P))
        return np.array(o), 100 * np.mean(il)
    TN = [('cała pula', *tn(lambda d, P: np.ones(len(P), bool))), ('linia rośnie: tak', *tn(lambda d, P: x @ W30[d][:, P] > 0)), ('Ichimoku: nad chmurą i Tenkan > Kijun', *tn(lambda d, P: en['W1'][IDX.get_loc(d), P]))]
    rng = np.random.default_rng(219); PL = [np.nonzero(rng.random(len(TK)) < .5)[0] for _ in range(40)]; V = [(q, N) for q in ('kąt', 'od Kijun', 'od chmury', 'Tenkan − Kijun') for N in (10, 20)]
    with mp.Pool(initializer=ini10, initargs=(rk, en, ex, ci, {})) as p: R = p.map(bieg10, [(dict(mix=[(q, N, 'brak')]), T1, (), 0) for q, N in V], 1); H_ = p.map(bieg10, [(dict(mix=[(q, N, 'brak')]), T1, tuple(z), 0) for q, N in V for z in PL], 8)
    T = [dict(rola='tak / nie', n=n, CAGR=cagr(r), DD=dd(r), Sh=sh(r), I=cagr(r[:89]), II=cagr(r[89:]), spelnia=u) for n, r, u in TN] + [dict(rola='ranking', n=f'{q}, {N}', CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), pol=np.median([cagr(h[0]) for h in H_[40 * j:40 * j + 40]]), t=nw(r[0] - TN[0][1])) for j, ((q, N), r) in enumerate(zip(V, R))]
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r270_role.csv', index=False); w = lambda a, b: np.mean([np.isin(rk[a][m][:10], rk[b][m][:10]).mean() for m in AM if m.year >= 2012]); print('wspólne w pierwszej 10 z linią %:', {q: round(100 * w('kąt', q)) for q in ('od Kijun', 'od chmury', 'Tenkan − Kijun')}); print('dziś', {q: [TK[t] for t in rk[q][AM[-1]][:10]] for q in ('kąt', 'od Kijun', 'od chmury', 'Tenkan − Kijun')})
