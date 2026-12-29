"""Etap 214, dopisek: stabilność średniej miejsc 26-39 tyg. przy przesuniętym oknie i tydzień do tygodnia."""
from d209_krawedz import *   # noqa: F403
def stl(a): global Lw; Lw = a
def st(a):
    m, i, P, bt = a; L = P[np.nan_to_num(bt[P], nan=9) < 2]
    def rk(j, Q):
        o = []
        for W in Q: b, k = nach(Lw[j - W + 1:j + 1][:, L], np.ones(W)); o.append(pd.Series(np.where(k, b, np.nan)).rank(ascending=False).values)
        return pd.Series(np.nanmean(o, 0)).rank().values
    A = {n: rk(i, Q) for n, Q in (('30', [30]), ('30-', [26]), ('30+', [34]), ('s', range(26, 40)), ('s-', range(22, 36)), ('s+', range(30, 44)))}; w = {n: rk(i - 1, Q) for n, Q in (('30', [30]), ('s', range(26, 40)))}
    wsp = lambda x, y, k=10: np.mean(y[x <= 10] <= k); return [np.mean([wsp(A[n], A[n + c]) for c in '-+']) for n in ('30', 's')] + [np.mean([1 - wsp(A[n], A[n + c], 30) for c in '-+']) for n in ('30', 's')] + [wsp(w[n], A[n]) for n in ('30', 's')]
if __name__ == '__main__':
    AM = pd.period_range('2012-01', '2026-10', freq='M'); L_, km, zr = tygodnie()
    with mp.Pool(initializer=stl, initargs=(L_,)) as p, np.errstate(all='ignore'): BT = p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM]); X = np.array(p.map(st, [(m, km[IDX.get_loc(m)], pula('10mld', m), b) for m, b in zip(AM, BT)], 4))
    print('zwykłe 30 / średnia 26–39, %: wspólne w top10 przy oknie ±4 tyg.; z top10 poza 30 przy ±4; top10 bez zmian po tygodniu', (100 * X.mean(0)).round(1))
