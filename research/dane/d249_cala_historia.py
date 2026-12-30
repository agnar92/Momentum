"""Etap 242: wybór według wzrostu z całej historii z premią za staż, trzymanie 5 lat."""
from d234_zmniejszanie import *   # noqa: F403
PKT = {'sama stromość': lambda b, s, l: b, 'stromość × √staż': lambda b, s, l: b * np.sqrt(np.minimum(l / 30, 1)), 'stromość × staż': lambda b, s, l: b * np.minimum(l / 30, 1), 'równość × √staż': lambda b, s, l: b / np.maximum(s, .02) * np.sqrt(np.minimum(l / 30, 1)), 'równość × staż': lambda b, s, l: b / np.maximum(s, .02) * np.minimum(l / 30, 1)}
def regr(H, k, t0=0):   # nachylenie mies., odchylenie, staż w latach; H: log kursu (mies. × spółki)
    x = np.arange(k + 1)[:, None].astype(float); g = np.isfinite(H[:k + 1]) & (x >= t0); n = np.maximum(g.sum(0), 1); Y = np.where(g, H[:k + 1], 0); X = np.where(g, x, 0); mx, my = X.sum(0) / n, Y.sum(0) / n; sxx = (X ** 2).sum(0) - n * mx ** 2; b = ((X * Y).sum(0) - n * mx * my) / np.maximum(sxx, 1e-9); s = np.sqrt(np.maximum((Y ** 2).sum(0) / n - my ** 2 - b ** 2 * sxx / n, 0)); p = np.where(g.any(0), g.argmax(0), k); return np.where((g.sum(0) >= 58) & g[k], b, np.nan), s, (k - p) / 12
if __name__ == '__main__':
    h = pd.read_parquet('historia242.parquet'); h['m'] = pd.PeriodIndex(h.m, freq='M'); Hp = h.pivot_table(index='m', columns='t', values='c', aggfunc='last'); osM = pd.period_range('1962-01', IDX[-1], freq='M'); Hp = np.log(Hp.where(Hp > 0)).reindex(osM); d0 = len(osM) - len(IDX); LM = np.where(FIN, CUM, np.nan); H = np.full((len(osM), len(TK)), np.nan); zY = 0; j_ = {t: j for j, t in enumerate(TK)}
    for t, j in j_.items():
        H[d0:, j] = LM[:, j]
        if t in Hp:
            y = Hp[t].values; a, b = np.diff(y[d0:]), np.diff(LM[:, j]); g = np.isfinite(a) & np.isfinite(b)
            if g.sum() >= 12 and np.corrcoef(a[g], b[g])[0, 1] > .8: q = np.nonzero(np.isfinite(LM[:, j]) & np.isfinite(y[d0:]))[0][0]; H[:d0 + q, j] = y[:d0 + q] + LM[q, j] - y[d0 + q]; zY += 1
    print('spółek z historią od debiutu', zY)
    ST = pd.period_range('2008-01', '2021-11', freq='M'); W = []; SZ = {}; rng = np.random.default_rng(242); ss = SR.reindex(IDX).fillna(0).values
    with np.errstate(all='ignore'):
        for m in ST:
            i = IDX.get_loc(m); P = np.array(pula('10mld', m)); P = P[FIN[i, P]]; R = RW[i + 1:i + 61][:, P]; f = FIN[i + 1:i + 61][:, P]; R = np.where(f, R, ss[i + 1:i + 61][:, None]); zw = np.prod(1 + np.nan_to_num(R), 0); spy = np.prod(1 + ss[i + 1:i + 61]); r5 = lambda v: (np.mean(v) ** .2 - 1) * 100; o = dict(m=m, SPY=(spy ** .2 - 1) * 100)
            for kon, t0 in (('od debiutu', 0), ('od 2006', d0)):
                b, s, l = regr(H[:, P], d0 + i, t0); ok = np.isfinite(b) & (l >= 4.9)
                if ok.sum() < 60: continue
                if t0 == 0: o['pula'] = r5(zw[ok]); o['los'] = [r5(zw[rng.choice(np.nonzero(ok)[0], 10, replace=False)]) for _ in range(200)] if m == ST[-1] else 0
                for n, pk in PKT.items():
                    v = np.where(ok, pk(b, s, l), -9); q = np.argsort(-v, kind='stable'); o[kon, n, 10], o[kon, n, 20] = r5(zw[q[:10]]), r5(zw[q[:20]])
                    if m == ST[-1] and t0 == 0: SZ[n] = [(TK[P[t]], round(((np.exp(12 * b[t])) - 1) * 100), round(l[t]), round(100 * (zw[t] - 1))) for t in q[:10]]
            W.append(o)
    D = pd.DataFrame(W); print('punkt', ST[-1], 'następne 5 lat, % rocznie: SPY', round(D.SPY.iloc[-1], 1), 'pula', round(D.pula.iloc[-1], 1), 'losowe 10 (10/50/90 %)', np.quantile(D.los.iloc[-1], [.1, .5, .9]).round(1)); [print(' ', n, round(D['od debiutu', n, 10].iloc[-1], 1), '/ 20 spółek', round(D['od debiutu', n, 20].iloc[-1], 1), v) for n, v in SZ.items()]
    T = []
    for c in [c for c in D if isinstance(c, tuple)]: x = D[[c, 'SPY', 'pula', 'm']].dropna(); d = x[c] - x.SPY; hf = x.m <= pd.Period('2014-12', 'M'); T.append(dict(historia=c[0], punkty=c[1], spolek=c[2], startow=len(x), zysk=x[c].median(), nadSPY=d.median(), p10=d.quantile(.1), p90=d.quantile(.9), wygrywa=100 * (d > 0).mean(), wygr_08_14=100 * (d[hf] > 0).mean(), wygr_15_21=100 * (d[~hf] > 0).mean(), nad_pula=(x[c] - x.pula).median()))
    T = pd.DataFrame(T); d = D.pula - D.SPY; print('SPY mediana', round(D.SPY.median(), 1), 'pula − SPY', round(d.median(), 1), 'wygrywa', round(100 * (d > 0).mean())); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r292_cala_historia.csv', index=False)
