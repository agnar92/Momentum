"""Etap 180 F: wejście po raporcie z przyspieszeniem (E2), różne wyjścia; krzywe kapitału."""
from w180 import *   # noqa: F403
Z = pd.read_pickle(f'{E}/raporty.pkl'); CV = C.values; IX = {t: i for i, t in enumerate(T)}; N = len(DNI); XR = np.expm1(R.values) - np.expm1(RS.values)[:, None]; DR = np.nan_to_num(np.expm1(R.values)); LIS = {y: [IX[t] for t in set(g.t.str.replace('.', '-')) if t in IX] for y, g in pd.read_parquet('uniwersum178.parquet').groupby('rok')}
ZLE = {}
for t, g in EPST.items():
    if t in IX: ZLE[t] = np.array([k for k, s in zip(g.k, g.sue) if 0 < k < N and (s <= 0 or XR[k, IX[t]] <= -.05)])
S = Z[(Z.sue > 0) & (Z.reakcja >= .05) & (Z.acc >= .05)].sort_values('k'); print('wejść', len(S))
def wyjscie(t, a, w):
    i = IX[t]; kon = min(a + 504, N - 1); p = CV[a:kon + 1, i]; c = [kon]
    if w == '126 sesji': return min(a + 126, N - 1)
    if 'strata' in w: q = np.where(p <= .85 * p[0])[0]; c += [a + q[0] + 1] if len(q) else []
    if '−25' in w: q = np.where(p <= .75 * np.fmax.accumulate(p))[0]; c += [a + q[0] + 1] if len(q) else []
    if 'raport' in w: q = ZLE.get(t, np.array([])); q = q[q > a]; c += [int(q[0]) + 1] if len(q) else []
    return min(min(c), N - 1)
k0 = DNI.searchsorted(pd.Timestamp('2013-06-01')); H = DNI[k0 + 1:] < '2020-01-01'; res, wy = {}, []
def stat(n, r, **k):
    e = np.cumprod(1 + r); f = lambda x: 100 * (np.prod(1 + x) ** (252 / len(x)) - 1); return dict(portfel=n, CAGR=f(r), do2019=f(r[H]), od2020=f(r[~H]), DD=100 * (e / np.maximum.accumulate(e) - 1).min(), Sharpe=r.mean() / r.std() * 252 ** .5, **k)
for w in ('126 sesji', 'strata −15 %', '−25 % od szczytu', 'pierwszy zły raport', 'zły raport lub −25 % od szczytu'):
    M = np.zeros((N, len(T)), bool); tr = []
    for t, k in zip(S.t, S.k):
        a = int(k) + 2; i = IX[t]
        if a >= N - 1 or M[a, i]: continue
        b = wyjscie(t, a, w); M[a:b, i] = True; tr.append((b - a, CV[b, i] / CV[a, i] - 1, SPY.iloc[b] / SPY.iloc[a] - 1))
    n = M.sum(1); W = M / np.maximum(n, 1)[:, None]; r = (W[:-1] * DR[1:]).sum(1); ob = np.abs(np.diff(W, axis=0, prepend=0)).sum(1)[:-1]; r = (r - .001 * ob)[k0:]; res[w] = r; tr = np.array(tr)
    wy.append(stat('E2, wyjście: ' + w, r, transakcji=len(tr), sesji=np.median(tr[:, 0]), zysk=100 * (tr[:, 1] > 0).mean(), sr=100 * tr[:, 1].mean(), mediana=100 * np.median(tr[:, 1]), ponad50=100 * (tr[:, 1] >= .5).mean(), otwartych=np.median(n[k0:])))
s = np.expm1(RS.values)[k0 + 1:]; u = np.array([np.nanmean(np.expm1(R.values[k, LIS[max(2012, DNI[k].year)]])) for k in range(k0 + 1, N)]); wy += [stat('S&P 500 (SPY)', s), stat('wszystkie spółki po równo', u)]; pd.set_option('display.width', 250); X = pd.DataFrame(wy).round(2); print(X.to_string(index=False)); X.to_csv('../wyniki/r230_trzymaj.csv', index=False)
for w, r in res.items(): e = r - u; print(w, 'vs wszystkie po równo t %.2f, vs SPY t %.2f' % (e.mean() / e.std() * len(e) ** .5, (r - s).mean() / (r - s).std() * len(e) ** .5))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1])
for (n, r, kw) in [('Kup po przyspieszeniu, sprzedaj po złym raporcie', res['pierwszy zły raport'], dict(color='tab:blue', lw=1.8)), ('Kup po przyspieszeniu, trzymaj 6 miesięcy', res['126 sesji'], dict(color='tab:orange', lw=1.4)), ('Wszystkie spółki po równo', u, dict(color='black', lw=1, ls='--')), ('S&P 500 (SPY)', s, dict(color='gray', lw=2.2))]:
    v = np.cumprod(1 + r); h = (v / np.maximum.accumulate(v) - 1) * 100; q = stat(n, r); ax[0].plot(DNI[k0 + 1:], v, label=f'{n}: {q["CAGR"]:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(DNI[k0 + 1:], h, **kw)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Raport lepszy od prognoz + skok ≥ 5 % + szybsze przychody (USA, VI 2013 – XII 2026)'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r230_krzywe.png', dpi=130)
