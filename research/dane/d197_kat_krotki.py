"""Etap 204, dopisek: kąt z 6-12 mies. - sąsiednie okna i 2008-2011."""
import multiprocessing as mp
import d194_ranking_kata as Z
from d194_ranking_kata import *   # noqa: F403
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); M0 = M; M8 = pd.period_range('2008-02', '2012-01', freq='M'); WS = (6, 7, 8, 9, 10, 11, 12)
    with mp.Pool() as p: LN = dict(p.map(lin, [(m, W, 6) for m in AM for W in WS], 16)); BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    for m in AM: LN[m, 0, 0] = (zwrot(IDX.get_loc(m), np.arange(len(TK)), 6), np.zeros(len(TK)), None)
    PU = {('10mld', m): pula('10mld', m) for m in AM}; PU |= {('b2', m): PU['10mld', m][np.nan_to_num(BT[m][PU['10mld', m]], nan=9) < 2] for m in AM}; Z.LN, Z.PU = LN, PU; s = SR.loc['2012-02':'2026-11'].values; T = []
    for p in ('10mld', 'b2'):
        for W in (0, *WS):
            X = []; X8 = []
            for N in (10, 20):
                for tr in (0, 1): a = (p, W, 6 if W else 0, 'bez warunku', N, tr, (), None); Z.M = M0; X.append(Z.bk5(a)[0]); Z.M = M8; X8.append(Z.bk5(a)[0])
            md = lambda f, Y: float(np.median([f(y) for y in Y])); T.append(dict(pula=p, kat=W or 'wzrost 6', CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(lambda x: x.mean() / x.std() * 12 ** .5, X), l12_16=md(lambda x: cagr(x[:59]), X), l17_23=md(lambda x: cagr(x[59:143]), X), l24_26=md(lambda x: cagr(x[143:]), X), r2026=md(lambda x: 100 * (np.prod(1 + x[-11:]) - 1), X), okna36=md(lambda x: okna(pd.Series(x), pd.Series(s), 36), X), c08=md(cagr, X8), dd08=md(dd, X8)))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r254_kat_krotki.csv', index=False); s8 = SR.loc['2008-02':'2012-01'].values; print('SPY 12-16/17-23/24-26', [round(cagr(x), 1) for x in (s[:59], s[59:143], s[143:])], '2008-11', round(cagr(s8), 1), round(dd(s8)))
