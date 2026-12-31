"""Etap 236: układ linii z 30 / 52 / 104 / 260 tygodni a częstość dalszego wzrostu."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
OKN = (30, 52, 104, 260)
def nach(L, k):   # nachylenia czterech linii; NaN = za krótka historia
    o = []
    for W in OKN:
        if k - W + 1 < 0: o.append(np.full(L.shape[1], np.nan)); continue
        x = np.arange(W) - (W - 1) / 2; Y = L[k - W + 1:k + 1]; g = np.isfinite(Y); ok = (g.sum(0) >= .95 * W) & g[-1] & g[:3].any(0); my = np.nanmean(Y, 0); o.append(np.where(ok, np.nansum(x[:, None] * (Y - my), 0) / (x @ x), np.nan))
    return np.array(o)
def uklad(b):   # (krótka rośnie, 0–3 ile dłuższych rośnie)
    d = b[1:]; n = np.isfinite(d).sum(0); u = np.where(n > 0, np.round(3 * (np.where(np.isfinite(d), d > 0, 0)).sum(0) / np.maximum(n, 1)), -1); return np.where(np.isfinite(b[0]) & (n > 0), (b[0] > 0) * 4 + u, -1).astype(int)
def tabela(D, n):   # D: m, s, w6, w12, lep
    o = []; f = lambda g: dict(n=len(g), wyzej6=100 * g.w6.mean(), wyzej12=100 * g.w12.mean(), lepsza12=100 * g.lep.mean(), med12=100 * g.r12.median(), min_rok=100 * g.groupby(g.m.dt.year).w12.mean().quantile(.1), max_rok=100 * g.groupby(g.m.dt.year).w12.mean().quantile(.9))
    o.append(dict(rynek=n, krotka='wszystkie', dluzsze='', **f(D)))
    for s, g in D.groupby('s'): o.append(dict(rynek=n, krotka='rośnie' if s >= 4 else 'opada', dluzsze=s % 4, **f(g)))
    return o
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, wi, KO, _ = Z4.gpw(); Lw_, km, _ = tygodnie(); km = np.asarray(km); gk = GP_['WIG20+40+80']; sk = json_sklad(); O = []; DD = {}
    for n, L, K, Rf, If, ms, pu in (('USA', Lw_, {m: km[IDX.get_loc(m)] for m in IDX}, lambda m: np.where(FIN[IDX.get_loc(m)], RW[IDX.get_loc(m)], 0), lambda m: SR[m], pd.period_range('2008-01', '2025-11', freq='M'), lambda m: pula('10mld', m)), ('GPW', zl['L'], zl['km'], lambda m: gk[1][m], lambda m: wi[m], pd.period_range('2008-01', '2025-11', freq='M'), lambda m: np.array([j for j, t in enumerate(KO) if t[:-3] in sk]))):
        kon = ms[-1] + 12; mm = pd.period_range(ms[0] + 1, kon, freq='M'); RR = np.nan_to_num(np.array([Rf(m) for m in mm])); I = np.array([If(m) for m in mm]); W = []
        with np.errstate(all='ignore'):
            for q, m in enumerate(ms):
                t = pu(m); s = uklad(nach(L[:, t], K[m])); u = s >= 0; t, s = t[u], s[u]; r6, r12 = (np.prod(1 + RR[q:q + h][:, t], axis=0) - 1 for h in (6, 12)); W.append(pd.DataFrame(dict(m=m, s=s, w6=r6 > 0, w12=r12 > 0, r12=r12, lep=r12 > np.prod(1 + I[q:q + 12]) - 1)))
        D = pd.concat(W); D['m'] = pd.PeriodIndex(D.m, freq='M'); DD[n] = D; O += tabela(D, n)
    x = pd.read_parquet('gspc_hlc.parquet'); c = np.log(x.c.values)[:, None]; W = []
    with np.errstate(all='ignore'): W = [dict(m=pd.Period(pd.to_datetime(x.index[k]), 'M'), s=int(uklad(nach(c, k))[0]), r6=np.exp(c[k + 26, 0] - c[k, 0]) - 1, r12=np.exp(c[k + 52, 0] - c[k, 0]) - 1) for k in range(300, len(c) - 52)]
    D = pd.DataFrame(W); D['m'] = pd.PeriodIndex(D.m, freq='M'); D = D[(D.s >= 0) & (D.m >= '1957-01')]; D['w6'], D['w12'], D['lep'] = D.r6 > 0, D.r12 > 0, np.nan; DD['S&P 500'] = D; O += tabela(D, 'S&P 500')
    T = pd.DataFrame(O); print(T.round(1).to_string(index=False)); T.round(2).to_csv('../wyniki/r286_szansa.csv', index=False)
    for n, D in DD.items():
        sr = D.m.sort_values().iloc[len(D) // 2]; a, b = D[D.m <= sr], D[D.m > sr]; p, q = a.groupby('s').w12.mean() * 100, b.groupby('s').w12.mean() * 100; z = b.s.map(p / 100); bri = lambda y, e: ((y - e) ** 2).mean(); print(n, 'I → II połowa (', sr, ') układ:', {int(s): (round(p[s]), round(q[s])) for s in p.index if s in q.index}, 'wszystkie', round(a.w12.mean() * 100), round(b.w12.mean() * 100), '| Brier: tabela', round(bri(b.w12, z.fillna(a.w12.mean())), 4), 'sama średnia', round(bri(b.w12, a.w12.mean()), 4)); k = D[D.s.isin([0, 7])].groupby(['m', 's']).w12.mean().unstack().dropna(); d = (k[7] - k[0]).values if 7 in k and 0 in k else np.array([]); print('   zgodnie w górę − zgodnie w dół, pp:', round(100 * d.mean(), 1), 't', round(nw(d), 1)) if len(d) > 24 else None
