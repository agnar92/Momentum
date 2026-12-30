"""Etap 237: rozrzut 12-miesięcznych wyników wg zmienności – GPW (dzisiejszy skład) i S&P 500 (dla ETF-ów)."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, wi, KO, _ = Z4.gpw(); L, K, R = zl['L'], zl['km'], GP_['WIG20+40+80'][1]; sk = json_sklad(); t = np.array([j for j, x in enumerate(KO) if x[:-3] in sk]); dL = np.vstack([np.full((1, L.shape[1]), np.nan), np.diff(L, axis=0)]); W = []
    with np.errstate(all='ignore'):
        for m in pd.period_range('2008-01', '2025-11', freq='M'): k = K[m]; v = np.nanstd(dL[k - 51:k + 1][:, t], 0); ok = (np.isfinite(dL[k - 51:k + 1][:, t]).sum(0) >= 40) & np.isfinite(L[k, t]); c = np.cumprod(1 + np.array([R[m + i][t] for i in range(1, 13)]), 0); W.append(pd.DataFrame(dict(m=m, v=v, r=c[-1] - 1, sp=c.min(0) <= .8))[ok])
    D = pd.concat(W); D['vg'] = np.digitize(D.v, [.035, .045, .06]); f = lambda g: pd.Series(dict(n=len(g), wyzej=100 * (g.r > 0).mean(), spadek=100 * g.sp.mean(), p10=100 * g.r.quantile(.1), p50=100 * g.r.median(), p90=100 * g.r.quantile(.9))); T = pd.concat([D.groupby('vg').apply(f), f(D).to_frame('wszystkie').T]); print('GPW <3,5 / 3,5–4,5 / 4,5–6 / >6 %'); print(T.round(0).to_string())
    x = pd.read_parquet('gspc_hlc.parquet').c.values; i = np.arange(300, len(x) - 52); S_ = pd.DataFrame(dict(r=x[i + 52] / x[i] - 1, sp=[x[a:a + 53:4].min() <= .8 * x[a] for a in i])); print('S&P 500 od 1956', f(S_).round(0).to_dict()); T.loc['S&P 500'] = f(S_); T.round(2).to_csv('../wyniki/r287_zakres_gpw_sp500.csv')
