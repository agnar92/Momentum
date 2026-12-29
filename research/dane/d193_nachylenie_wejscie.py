"""Etap 202, uzupełnienie: wejście pod linią przy stromym, niemalejącym kącie; redukcja i wyjście wg kąta."""
import multiprocessing as mp
import d192_nachylenie as Z
from d192_nachylenie import *   # noqa: F403
def poz(i, W):
    if i - W + 1 < 0: return np.full(len(TK), np.nan)
    Y = np.where(np.isfinite(Gx[i - W + 1:i + 1]), CUM[i - W + 1:i + 1], np.nan); x = np.arange(W) - (W - 1) / 2; m = Y.mean(0); e = Y - m - x[:, None] * ((x @ (Y - m)) / (x @ x)); return e[-1] / np.sqrt((e ** 2).mean(0))
def pz(m): return m, {W: poz(IDX.get_loc(m), W) for W in OK3}
def reg(W, wej, we=10., wy=5., red=True, wolne=False, n0=0):
    w, trz, r, il, ob, tr = {}, {}, np.empty(len(M)), [], 0, []
    for q, m in enumerate(M):
        d = m - 1; i = IDX.get_loc(m); s, z = Z.NA[d][W]; p = PZ[d][W]
        for t in list(trz):
            if not np.isfinite(Gx[i - 1, t]) or not s[t] >= wy: a = trz.pop(t); tr.append((a, i - 1, t))
        for t in jl(d):
            if t not in trz and s[t] >= we and z[t] >= -2 and wej(p[t]): trz[t] = i - 1
        c = {t: .5 if red and z[t] < -2 else 1. for t in trz}; su = max(sum(c.values()), n0); v = {t: a / su for t, a in c.items()} if su else {}
        k = sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); ob += k; x = RW[i]; sp = 1 - sum(v.values()); g = sum(a * x[t] for t, a in v.items()) + sp * sr_[i]; r[q] = g - .001 * k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in v.items()}; il.append(len(v))
    tr += [(a, IDX.get_loc(M[-1]), t) for t, a in trz.items()]; return r, np.mean(il), ob / len(M) * 6, tr
if __name__ == '__main__':
    Z.Q = pd.read_pickle(f'{E}/jakosciowe.pkl')
    with mp.Pool() as p: Z.NA = dict(p.map(dn_, [m - 1 for m in M], 4)); PZ = dict(p.map(pz, [m - 1 for m in M], 4))
    s = SR.loc['2012-02':'2026-11'].values; b = portf(36, 'wszystkie')[0]; T = []; KR = {}
    WE = {'POD linią': lambda p: p < 0, 'głęboko pod (< −1)': lambda p: p < -1, 'NAD linią': lambda p: p >= 0, 'bez warunku': lambda p: True}
    for W in OK3:
        for n, f in WE.items():
            for red, wo in ((True, 0), (False, 0), (True, 20)):
                r, il, ob, tr = reg(W, f, red=red, n0=wo); KR[W, n, red, wo] = r; x = np.array([(np.expm1(CUM[e, t] - CUM[a, t]), np.expm1(lsp[e] - lsp[a]), (e - a)) for a, e, t in tr if e > a]); T.append(dict(okno=W, wejscie=n, redukcja=red, reszta='SPY' if wo else 'w spółkach', spolek=il, CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, I=cagr(r[:89]), II=cagr(r[89:]), t_jak=nw(r - b), transakcji=len(x), zysk_med=100 * np.median(x[:, 0]), spy_med=100 * np.median(x[:, 1]), bije=100 * np.mean(x[:, 0] > x[:, 1]), mies=x[:, 2].mean()))
    T = pd.DataFrame(T); print('jakościowe', round(cagr(b), 1), round(dd(b)), 'SPY', round(cagr(s), 1), round(dd(s))); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r252_wejscie.csv', index=False)
    for W in OK3:   # samo położenie przy stromym, niemalejącym kącie
        o = []
        for m in [x - 1 for x in M]: i = IDX.get_loc(m); L = jl(m); a, z = Z.NA[m][W]; p = PZ[m][W]; u = L[(a[L] >= 10) & (z[L] >= -2)]; o.append(pd.DataFrame(dict(m=m, pod=p[u] < 0, f=100 * np.expm1(CUM[i + 12, u] - CUM[i, u]) if i + 12 < len(IDX) else np.nan)))
        o = pd.concat(o).dropna(); q = o.groupby(['m', 'pod']).f.mean().unstack().dropna(); y = q[True] - q[False]; print(W, 'strome i niemalejące, 12 mies.: pod', round(o[o.pod].f.mean(), 1), 'nad', round(o[~o.pod].f.mean(), 1), 'różnica', round(y.mean(), 1), 't', round(nw(y.values, 12), 1))
    x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in (('S&P 500', s, 'gray'), ('Wszystkie jakościowe po równo', b, 'tab:cyan'), ('Twoja reguła, linia z 3 lat', KR[36, 'POD linią', True, 0], 'tab:green'), ('Twoja reguła, linia z 4 lat', KR[48, 'POD linią', True, 0], 'tab:orange'), ('Twoja reguła, linia z 5 lat', KR[60, 'POD linią', True, 0], 'tab:blue')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Kąt nachylenia: kup pod linią przy stromym, niemalejącym kącie; redukuj, gdy maleje; wyjdź przy wypłaszczeniu'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r252_nachylenie.png', dpi=130)
