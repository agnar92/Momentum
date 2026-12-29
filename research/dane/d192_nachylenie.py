"""Etap 202: kąt nachylenia linii regresji (36/48/60 mies.) - trzymaj, gdy stały lub rośnie; redukuj, gdy maleje; wyjdź przy wypłaszczeniu."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
OK3 = (36, 48, 60); M = pd.period_range('2012-02', '2026-11', freq='M'); PT = pd.Period('2019-07', 'M')
def nach(i, W):
    if i - W + 1 < 0: return np.full(len(TK), np.nan)
    Y = np.where(np.isfinite(Gx[i - W + 1:i + 1]), CUM[i - W + 1:i + 1], np.nan); x = np.arange(W) - (W - 1) / 2; return np.expm1((x @ (Y - Y.mean(0))) / (x @ x) * 12) * 100
def dn_(m): i = IDX.get_loc(m); return m, {W: (nach(i, W), nach(i, W) - nach(i - 12, W)) for W in OK3}
def jl(m): k = m - ((m.month - 1) % 3); L = Q.get(k, np.array([], int)); return L[np.isfinite(Gx[IDX.get_loc(m), L])]
def portf(W, regula, we=10., wy=5., wolne=False, n20=None, pula=None):
    w = {}; r = np.empty(len(M)); il = []; ob = 0; trz = set(); zd = []
    for q, m in enumerate(M):
        d = m - 1; i = IDX.get_loc(m); s, z = NA[d][W]; L = (pula or jl)(d); zyw = {t for t in trz if np.isfinite(Gx[i - 1, t])}
        if regula == 'wszystkie': c = {t: 1. for t in L}
        elif regula == '> 0': c = {t: 1. for t in L if s[t] > 0}
        elif regula == 'nie maleje': c = {t: 1. for t in L if s[t] > 0 and z[t] >= -2}
        elif regula == 'maleje': c = {t: 1. for t in L if s[t] > 0 and z[t] < -2}
        elif regula == 'strome': j = [t for t in L if np.isfinite(s[t])]; c = {t: 1. for t in sorted(j, key=lambda t: -s[t])[:20]}
        else:
            for t in list(zyw):
                if not s[t] >= wy or (regula == 'wyjdź gdy maleje' and z[t] < -2): zyw.discard(t); zd.append((d, t, 'wyjście'))
            for t in L:
                if s[t] >= we and z[t] >= -2: zyw.add(t)
            trz = zyw; c = {t: (.5 if regula == 'użytkownik' and z[t] < -2 else 1.) for t in trz}
        if wolne: v = {t: a / max(len(c), 20) for t, a in c.items()}
        else: su = sum(c.values()); v = {t: a / su for t, a in c.items()} if su else {}
        k = sum(abs(v.get(t, 0) - w.get(t, 0)) for t in set(v) | set(w)); ob += k; x = RW[i]; sp = 1 - sum(v.values()); g = sum(a * x[t] for t, a in v.items()) + sp * sr_[i]; r[q] = g - .001 * k; w = {t: a * (1 + x[t]) / (1 + g) for t, a in v.items()}; il.append(len(v))
    return r, np.mean(il), ob / len(M) * 6, zd
if __name__ == '__main__':
    Q = pd.read_pickle(f'{E}/jakosciowe.pkl')
    with mp.Pool() as p: NA = dict(p.map(dn_, [m - 1 for m in M], 4))
    f_ = lambda i, L, h: np.expm1(CUM[i + h, L] - CUM[i, L]) if i + h < len(IDX) else np.full(len(L), np.nan); T = []; KZ = {}
    for pn, pf in (('jakościowe', jl), ('1000', lambda m: (lambda L: L[np.isfinite(Gx[IDX.get_loc(m), L])])(MAJ[m.year]))):
        for W in OK3:
            o = []
            for m in [x - 1 for x in M]: i = IDX.get_loc(m); L = pf(m); s, z = NA[m][W]; o.append(pd.DataFrame(dict(m=m, t=L, s=s[L], z=z[L], f6=f_(i, L, 6), f12=f_(i, L, 12))))
            o = pd.concat(o).dropna(subset=['s', 'z'])
            for h in (6, 12): o[f'e{h}'] = 100 * (o[f'f{h}'] - o.groupby('m')[f'f{h}'].transform('mean'))
            KZ[pn, W] = o; ro, st, ma = o.z > 2, o.z.abs() <= 2, o.z < -2
            for n, q in [('nachylenie ≤ 0', o.s <= 0), ('0–5 %', (o.s > 0) & (o.s <= 5)), ('5–10 %', (o.s > 5) & (o.s <= 10)), ('10–20 %', (o.s > 10) & (o.s <= 20)), ('20–30 %', (o.s > 20) & (o.s <= 30)), ('> 30 %', o.s > 30), ('kąt rośnie', ro), ('kąt stały ±2', st), ('kąt maleje', ma), ('≥ 10 % i nie maleje', (o.s >= 10) & ~ma), ('≥ 10 % i maleje', (o.s >= 10) & ma), ('< 5 % i maleje (wypłaszcza)', (o.s < 5) & ma), ('< 5 % i rośnie (odbija)', (o.s < 5) & ro)]:
                g = o[q]; e = g.groupby('m').e6.mean().dropna(); T.append(dict(spolki=pn, okno=W, co=n, udzial=100 * q.mean(), e6=g.e6.mean(), e12=g.e12.mean(), t6=nw(e.values), I6=e[e.index < PT].mean(), II6=e[e.index >= PT].mean(), strata30=100 * (g.f12.dropna() < -.3).mean()))
    T = pd.DataFrame(T); T.round(3).to_csv('../wyniki/r252_nachylenie.csv', index=False); print(T.round(2).to_string(index=False))
    s = SR.loc['2012-02':'2026-11'].values; P_ = []; KR = {}
    def dod(n, W, x): r = x[0]; KR[n, W] = r; b = KR['wszystkie jakościowe', W]; P_.append(dict(portfel=n, okno=W, spolek=x[1], CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, I=cagr(r[:89]), II=cagr(r[89:]), t_jak=nw(r - b) if n != 'wszystkie jakościowe' else np.nan, obrot=x[2])); return x
    for W in OK3:
        dod('wszystkie jakościowe', W, portf(W, 'wszystkie')); dod('nachylenie > 0', W, portf(W, '> 0')); dod('> 0 i nie maleje', W, portf(W, 'nie maleje')); dod('> 0 i maleje', W, portf(W, 'maleje')); dod('20 najbardziej stromych', W, portf(W, 'strome')); U_ = dod('TWOJA REGUŁA (10/5, redukcja)', W, portf(W, 'użytkownik')); dod('Twoja, wolne w SPY', W, portf(W, 'użytkownik', wolne=True)); dod('bez redukcji (10/5)', W, portf(W, 'trzymaj')); dod('wyjście już gdy maleje', W, portf(W, 'wyjdź gdy maleje'))
        for a, b in ((5, 0), (10, 0), (15, 5), (15, 8), (20, 10)): dod(f'Twoja {a}/{b}', W, portf(W, 'użytkownik', a, b))
        dod('Twoja na wszystkich 1000', W, portf(W, 'użytkownik', pula=lambda m: (lambda L: L[np.isfinite(Gx[IDX.get_loc(m), L])])(MAJ[m.year])))
        o = []; 
        for d, t, _ in U_[3]:
            i = IDX.get_loc(d); o.append((100 * (f_(i, [t], 6)[0] - np.nanmean(f_(i, jl(d), 6))), 100 * (f_(i, [t], 12)[0] - np.nanmean(f_(i, jl(d), 12))), 100 * f_(i, [t], 12)[0]))
        o = np.array(o); print(W, 'wyjść', len(o), 'po wyjściu vs jakościowe 6/12 mies.:', np.nanmean(o, 0)[:2].round(1), 'mediana', np.nanmedian(o, 0)[:2].round(1), 'sama spółka 12 mies. śr./med.', np.nanmean(o[:, 2]).round(1), np.nanmedian(o[:, 2]).round(1))
    P_ = pd.DataFrame(P_); print('SPY', round(cagr(s), 1), round(dd(s)), 'Sharpe', round(s.mean() / s.std() * 12 ** .5, 2), 'połowy', round(cagr(s[:89]), 1), round(cagr(s[89:]), 1)); print(P_.round(2).to_string(index=False)); P_.round(3).to_csv('../wyniki/r252_portfele.csv', index=False); pd.to_pickle((KR, s), f'{E}/nach202.pkl')
