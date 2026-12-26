"""Etap 181 E: dawka wolumenu - pojedyncze transakcje (wejście w pierwszy szczyt, wyjście pod SMA10) według obrotu ÷ średnia 12 mies."""
from d146_obalanie import *   # noqa: F403
def tr(M, a=2012, b=2026):
    w = []; lsp = np.log(SPY.reindex(IDX)).values
    for i in range(len(IDX) - 2):
        if not a <= IDX[i].year <= b or not ok_[i]: continue
        L = LI['1000'][IDX[i].year]
        for t in L[M[i, L]]:
            j = i + 1; v = 1 + Rv[j, t]
            while j < len(IDX) - 1 and Gv[j, t] >= Sv[j, t]: j += 1; v *= 1 + Rv[j, t]
            w.append((IDX[i].year, OB[i, t], v - 1, j - i, v / np.exp(lsp[j] - lsp[i]) - 1, i))
    return pd.DataFrame(w, columns=['rok', 'ob', 'zw', 'mies', 'ex', 'i'])
if __name__ == '__main__':
    for n, M in (('PIERWSZY SZCZYT', masz('W3', 0)), ('PÓŹNE R6 > 30 % (pierwszy raz)', S1v & ~(pd.DataFrame(S1v).astype(float).shift(1).rolling(6).max() > 0).values), ('SMA10', masz('W5', 0))):
        T = tr(M); T['kubek'] = pd.cut(T.ob, [0, .75, 1, 1.25, 1.5, 2, 99]); o = []
        for k, g in T.groupby('kubek', observed=True):
            m = g.groupby('i').ex.mean(); o.append(dict(obrot=str(k), n=len(g), sr=100 * g.zw.mean(), sr_ex=100 * g.ex.clip(-1, 3).mean(), t=m.mean() / m.std() * len(m) ** .5, mediana=100 * g.zw.median(), zyskowne=100 * (g.zw > 0).mean(), ponad50=100 * (g.zw >= .5).mean(), strata15=100 * (g.zw <= -.15).mean(), mies=g.mies.mean(), ex_12_18=100 * g.ex[g.rok <= 2018].clip(-1, 3).mean(), ex_19_26=100 * g.ex[g.rok > 2018].clip(-1, 3).mean()))
        print(n); print(pd.DataFrame(o).round(1).to_string(index=False)); pd.DataFrame(o).round(2).to_csv(f'../wyniki/r231_dawka_{n.split()[0].lower()}.csv', index=False)
