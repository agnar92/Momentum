"""Etap 238: „równo przez 5 lat” – udział pojedynczych spółek, rok po roku, mieszanka z listą 30 tyg., dzisiejsza dziesiątka."""
import d242_dlugoterminowe as D
from d242_dlugoterminowe import *   # noqa: F403
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); K, W_ = {}, {}
    with np.errstate(all='ignore'):
        for m in [m for m in rk if m.year >= 2011]: P = np.array(rk[m]); l = linie5(Lw_[:, P], km[IDX.get_loc(m)]); ro = l[260][0] / np.maximum(l[260][1], .01); g = np.isfinite(l[260][0]) & np.all([l[w][0] > 0 for w in (30, 52, 104, 260)], axis=0); K[m] = P[g][np.argsort(-ro[g], kind='stable')].tolist(); W_[m] = set(P[~(l[104][0] <= 0)].tolist())
    ini18({'r': K, 'l': {m: v.tolist() for m, v in rk.items()}}, W_); s = SR.loc[T1[0]:T1[1]].values; r = bieg18((('r', '2 lata', 0), T1, (), 0))[0]; a = bieg18((('l', 'rank', 0), T1, (), 0))[0]; w, wk, sk = {}, {}, []
    for m in pd.period_range(*T1, freq='M'):   # skład i wkład
        d = m - 1; i = IDX.get_loc(d); w = {t: v for t, v in w.items() if FIN[i, t] and t in W_[d]}; tot = max(sum(w.values()), 1e-9) if len(w) == 10 else None
        for t in [t for t in K[d][:30] if t not in w][:10 - len(w)]: w[t] = np.mean(list(w.values())) if w else 1.
        z = sum(w.values()); [wk.__setitem__(t, wk.get(t, 0) + v / z * RW[i + 1][t]) for t, v in w.items()]; w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; sk = list(w)
    top = sorted(wk, key=wk.get)[::-1]; print('najwięcej dały', [(TK[t], round(100 * wk[t])) for t in top[:10]]); print('bez 3 / 10 najlepszych', [round(cagr(bieg18((('r', '2 lata', 0), T1, tuple(top[:n]), 0))[0]), 1) for n in (3, 10)])
    y = np.array([m.year for m in pd.period_range(*T1, freq='M')]); mx = (r + a) / 2; print(pd.DataFrame({n: {v: round(100 * (np.prod(1 + q[y == v]) - 1)) for v in np.unique(y)} for n, q in (('równe 5 lat', r), ('lista 30 tyg.', a), ('pół na pół', mx), ('SPY', s))}).T.to_string()); [print(n, round(cagr(q), 1), round(dd(q)), round(sh(q), 2), [round(float(x), 1) for x in dod(q)], 'połowy', round(cagr(q[:89]), 1), round(cagr(q[89:]), 1)) for n, q in (('równe', r), ('lista', a), ('pół na pół', mx), ('lista + SPY', (a + s) / 2), ('SPY', s))]; print('t wobec SPY', round(nw(r - s), 2), 'korelacja z SPY', round(np.corrcoef(r, s)[0, 1], 2))
    m = max(K); print('dziś', m, 'spełnia', len(K[m]), 'najrówniejsze:', [TK[t] for t in K[m][:15]], '| trzymane w teście', [TK[t] for t in sk])
