"""Etap 201: kupowanie pod linią regresji (kanał odchylenia standardowego) na spółkach jakościowych."""
from d172_jakosc_momentum import *   # noqa: F403
OKN = (12, 24, 36, 60); M = pd.period_range('2012-02', '2026-11', freq='M')
def kanal(i, W):   # z i nachylenie linii dla wszystkich spółek na koniec miesiąca i
    Y = np.where(np.isfinite(Rx[i - W + 1:i + 1]) | (np.arange(W)[:, None] == 0), CUM[i - W + 1:i + 1], np.nan); x = np.arange(W) - (W - 1) / 2; m = Y.mean(0); b = (x @ (Y - m)) / (x @ x); e = Y - m - x[:, None] * b; s_ = np.sqrt((e ** 2).mean(0)); return e[-1] / np.where(s_ > 0, s_, np.nan), b
def kal(m): i = IDX.get_loc(m); return m, {W: kanal(i, W) for W in OKN if i - W + 1 >= 0}
def pf(wyb):
    w = {}; r = np.empty(len(M)); il = []; ob = 0
    for q, m in enumerate(M):
        v = wyb(m - 1, w); i = IDX.get_loc(m); k = sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); ob += k; x = RW[i]; sp = 1 - sum(v.values()); g = sum(a * x[t] for t, a in v.items()) + sp * sr_[i]; r[q] = g - .001 * k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in v.items()}; il.append(len(v))
    return r, np.mean(il), ob / len(M) * 6
sr_ = SR.values
if __name__ == '__main__':
    po = {}
    for r in pd.read_pickle(os.environ['OCENY']): po.setdefault(r['D'], []).append({k: r[k] for k in ('D', 't', 'jakosc', 'sk_us')})
    with mp.Pool() as p: aa = {D: v for D, v in p.map(aplik, list(po.values()), 1) if v is not None}; yy = dict(zip(DD_, p.map(jak, DD_))); KA = dict(p.map(kal, [m - 1 for m in M], 4))
    pd.to_pickle({k: v.L[v.jak].values for k, v in aa.items()}, f'{E}/jakosciowe.pkl')
    PU = {'Jakościowa (aplikacja)': lambda m: aa[kw(m)].L[aa[kw(m)].jak].values, 'jakość S&P 1/3': lambda m: PJ['jakość S&P, górna 1/3'](yy[dzien(m)]).values, 'wszystkie 1000': lambda m: MAJ[m.year]}; KB = ['< −2', '−2…−1', '−1…0', '0…1', '1…2', '> 2']; T = []
    for pn, pf_ in PU.items():
        for W in OKN:
            o = []
            for m in [x - 1 for x in M]:
                i = IDX.get_loc(m); L = np.asarray(pf_(m)); L = L[np.isfinite(Gx[i, L])]; z, b = KA[m][W]; o.append(pd.DataFrame(dict(m=m, z=z[L], b=b[L], **{f'f{h}': (np.expm1(CUM[i + h, L] - CUM[i, L]) if i + h < len(IDX) else np.nan) for h in (1, 3, 6, 12)})))
            o = pd.concat(o).dropna(subset=['z']); o['k'] = pd.cut(o.z, [-99, -2, -1, 0, 1, 2, 99], labels=KB)
            for h in (1, 3, 6, 12): o[f'e{h}'] = 100 * (o[f'f{h}'] - o.groupby('m')[f'f{h}'].transform('mean'))
            for nn, q in [(k, o.k == k) for k in KB] + [('pod linią', o.z < 0), ('pod, linia rośnie', (o.z < 0) & (o.b > 0)), ('pod, linia spada', (o.z < 0) & (o.b <= 0)), ('< −1, linia rośnie', (o.z < -1) & (o.b > 0))]:
                g = o[q]; e6 = g.groupby('m').e6.mean().dropna(); e1 = g.groupby('m').e1.mean().dropna(); c = pd.Period('2019-07', 'M'); T.append(dict(spolki=pn, okno=W, poz=nn, udzial=100 * len(g) / len(o), **{f'{h}m': g[f'e{h}'].mean() for h in (1, 3, 6, 12)}, t1=nw(e1.values), t6=nw(e6.values, 6), I6=e6[e6.index < c].mean(), II6=e6[e6.index >= c].mean(), plus12=100 * (g.f12.dropna() > 0).mean()))
    T = pd.DataFrame(T); T.round(3).to_csv('../wyniki/r251_regresja.csv', index=False); print(T[T.spolki == 'Jakościowa (aplikacja)'].round(2).to_string(index=False)); print(T[(T.spolki != 'Jakościowa (aplikacja)') & T.poz.isin(['pod linią', '< −1, linia rośnie', '> 2'])].round(2).to_string(index=False))
    s = SR.loc['2012-02':'2026-11'].values; H = 89; P_ = []; KR = {}; J0 = PU['Jakościowa (aplikacja)']
    def dod(n, r, il, ob): KR[n] = r; P_.append(dict(portfel=n, spolek=il, CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, I=cagr(r[:H]), II=cagr(r[H:]), t_jak=nw(r - KR['wszystkie jakościowe']) if n != 'SPY' and n != 'wszystkie jakościowe' else np.nan, obrot=ob))
    zyw = lambda m: (lambda L: L[np.isfinite(Gx[IDX.get_loc(m), L])])(np.asarray(J0(m))); row = lambda L: {t: 1 / len(L) for t in L} if len(L) else {}
    dod('wszystkie jakościowe', *pf(lambda m, w: row(zyw(m)))); dod('SPY', s, 0, 0)
    for W in OKN:
        def sort(m, zn, n=20, W=W): L = zyw(m); z = KA[m][W][0][L]; L, z = L[np.isfinite(z)], z[np.isfinite(z)]; return L[np.argsort(zn * z, kind='stable')[:n]]
        def reg(m, w, W=W):
            L = zyw(m); z, b = KA[m][W]; tr = [t for t in w if t in set(L) and not z[t] > 1]; kn = [t for t in sorted(L, key=lambda t: z[t] if np.isfinite(z[t]) else 9) if z[t] < -1 and b[t] > 0 and t not in tr]; return {t: .05 for t in (tr + kn)[:20]}
        dod(f'{W} m: 20 najniżej pod linią', *pf(lambda m, w: row(sort(m, 1)))); dod(f'{W} m: 20 najwyżej nad linią', *pf(lambda m, w: row(sort(m, -1)))); dod(f'{W} m: wszystkie pod linią', *pf(lambda m, w: row([t for t in zyw(m) if KA[m][W][0][t] < 0]))); dod(f'{W} m: wszystkie nad linią', *pf(lambda m, w: row([t for t in zyw(m) if KA[m][W][0][t] >= 0]))); dod(f'{W} m: kup < −1 (rośnie), sprzedaj > +1', *pf(reg))
    rng = np.random.default_rng(201); lo = [cagr(pf(lambda m, w: row(rng.permutation(zyw(m))[:20]))[0]) for _ in range(40)]; P_ = pd.DataFrame(P_); print(P_.round(2).to_string(index=False)); print('losowe 20 jakościowych 10/50/90:', np.quantile(lo, [.1, .5, .9]).round(1)); P_.round(3).to_csv('../wyniki/r251_portfele.csv', index=False); pd.to_pickle(KR, f'{E}/reg201.pkl')
