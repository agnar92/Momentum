"""Etap 262: przebicie GLB i dół kanału z 10 lat jako sygnał kupna, sprzedaż poza pierwszą 30."""
import sys
import inspect
import d274_gpw_kanal as GP
import d257_tempo as DT
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import tyg, mies_
def poloz(h):   # położenie w kanale 10 lat: (kurs − prosta) ÷ połowa kanału
    T = np.arange(len(h))[:, None].astype(float); g = np.isfinite(h); n = np.maximum(g.sum(0), 1); Y = np.where(g, h, 0); mx = (T * g).sum(0) / n; my = Y.sum(0) / n; vx = (T ** 2 * g).sum(0) / n - mx ** 2; b = ((T * Y).sum(0) / n - mx * my) / np.maximum(vx, 1e-9); e = h[-1] - my - b * (len(h) - 1 - mx); sz = 2 * np.abs(b) * np.sqrt((36 ** 2 - 1.) / 12); return np.where((n >= 36) & (b > 0), e / np.maximum(sz, 1e-9), np.nan)
def glb(H, k):   # przebicie w miesiącu k szczytu niepobitego ≥ 3 miesiące
    p = np.where(np.isfinite(H[:k]), H[:k], -np.inf); m = p.max(0); i = k - 1 - p[::-1].argmax(0); return (H[k] > m) & np.isfinite(m) & (k - 1 - i >= 3)
SRC = inspect.getsource(DT.bieg48).replace('def bieg48', 'def biegS').replace('[t for t in r if t not in w][:N - len(w)]', '[t for t in RB[syg][d] if t not in w and t not in bez][:N - len(w)]').replace('n, N, poza, co, prz0, pod, okr, wagi, bez = a', 'n, N, poza, co, prz0, pod, okr, wagi, bez, syg, wol = a').replace('w = {t: v * (1 + RW[i + 1][t])', 'cash *= 1 + (RYN[i + 1] if wol else 0); INW.append(1 - cash / max(cash + sum(w.values()), 1e-9)); w = {t: v * (1 + RW[i + 1][t])').replace('w, bs, cash, out,', 'INW = []; w, bs, cash, out,').replace('sorted(wk, key=wk.get)[::-1]', 'sorted(wk, key=wk.get)[::-1], np.mean(INW)')
if __name__ == '__main__':
    gpw = sys.argv[1] == 'GPW'
    if gpw: IDX, RW, FIN, TK = GP.IDX, GP.RW, GP.FIN, [t[:-3] for t in GP.W.columns]; H = np.log(GP.W.values); d0 = 0; sk = GP.json_sklad(); ix = np.array([t in sk for t in TK]); T0 = ('2010-02', '2026-11'); start = '2009-08'; RYN = np.nan_to_num(np.append(GP.WI.values, 0)); SRC = SRC.replace('.001 * ob', '.003 * ob')
    else:
        H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); KA = {}; T0 = ('2012-02', '2026-11'); start = '2012-01'; RYN = np.append(SR.reindex(IDX).fillna(0).values, 0); j_ = {t: j for j, t in enumerate(TK)}
        for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    exec(SRC); RN, RB, EV = {'r': {}}, {}, []; MS = pd.period_range(start, IDX[-1], freq='M'); L12 = np.log1p(np.where(np.isfinite(RW), RW, 0))
    with np.errstate(all='ignore'):
        GL = {m: glb(H, d0 + IDX.get_loc(m)) for m in pd.period_range(MS[0] - 3, MS[-1], freq='M')}
        for m in MS:
            i = IDX.get_loc(m); k = d0 + i
            if gpw: P = np.nonzero(ix & FIN[i])[0]; j = GP.KON[m]; r, u_, d_, _ = tyg(GP.LC[j - 29:j + 1][:, P]); ok = np.isfinite(r) & (r > 0)
            else: y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; r, u_, d_ = mies_(H[k - 120:k + 1][:, P], 1); ok = np.isfinite(r) & (r > 0) & (u_ > .8) & d_
            q = np.nonzero(ok)[0]; R30 = P[q[np.argsort(-(r * u_)[q], kind='stable')]].tolist(); RN['r'][m] = R30; po = poloz(H[max(k - 120, 0):k + 1]); g1 = GL[m]; g3 = g1 | GL[m - 1] | GL[m - 2]; T30 = R30[:30]
            S = {'bez sygnału': lambda t: True, 'A: GLB': lambda t: g1[t], 'A3: GLB z 3 mies.': lambda t: g3[t], 'B: dół kanału ≤ −0,5': lambda t: -1 <= po[t] <= -.5, 'B ≤ −0,3': lambda t: -1 <= po[t] <= -.3, 'B ≤ −0,7': lambda t: -1 <= po[t] <= -.7, 'C: A albo B': lambda t: g1[t] or -1 <= po[t] <= -.5}
            for s, f in S.items():
                RB.setdefault(s, {})[m] = L = [t for t in T30 if f(t)]
                for hz in (3, 12):
                    if s != 'bez sygnału' and L and i + hz < len(RW) and m >= pd.Period(T0[0], 'M') - 1: z = np.expm1(L12[i + 1:i + 1 + hz].sum(0)); EV.append((s, hz, m, len(L), z[L].mean() - z[T30].mean()))
    if len(sys.argv) > 2:   # kontrola losowa
        rng = np.random.default_rng(7); okr = pd.period_range(T0[0], T0[1], freq='M'); n2 = len(okr) // 2; O = []
        wyn = lambda s: (lambda x: (cagr(x[0]), dd(x[0]), sh(x[0]), cagr(x[0][:n2]), cagr(x[0][n2:])))(biegS(('r', 10, 30, 1, 1, 0, T0, False, (), s, 0)))
        for q in (-.3, -.7): RB[f'C próg {q}'] = {m: [t for t in RN['r'][m][:30] if t in RB['A: GLB'][m] or t in RB[f"B ≤ −{str(-q).replace('.', ',')}"][m]] for m in MS}
        for s in ('A: GLB', 'C: A albo B', 'C próg -0.3', 'C próg -0.7'):
            p = np.mean([len(RB[s][m]) / max(len(RN['r'][m][:30]), 1) for m in MS[1:]]); w0 = wyn(s); Z = []
            for z in range(200): RB['los'] = {m: [t for t in RN['r'][m][:30] if rng.random() < p] for m in MS}; Z.append(wyn('los'))
            Z = np.array(Z); print(s, f'częstość {p:.2f}', 'wynik', np.round(w0, 2), '| losowe: środek', np.round(np.median(Z, 0), 2), '10–90 % zysku', np.round(np.quantile(Z[:, 0], [.1, .9]), 1), 'spadku', np.round(np.quantile(Z[:, 1], [.1, .9]), 0), '| lepszy zysk od % losowych', round(100 * np.mean(Z[:, 0] < w0[0])), 'płytszy spadek', round(100 * np.mean(Z[:, 1] < w0[1])), 'Sharpe', round(100 * np.mean(Z[:, 2] < w0[2])))
        sys.exit()
    E = pd.DataFrame(EV, columns=['s', 'hz', 'm', 'n', 'r']); W = []
    for (s, hz), g in E.groupby(['s', 'hz'], sort=False): b = g.groupby(g.m.dt.year).r.mean(); W.append((s, hz, g.n.sum(), len(g), 100 * g.r.mean(), 100 * b.std() / np.sqrt(len(b)), 100 * (b > 0).mean()))
    print('po sygnale wobec średniej pierwszej 30 (pp)'); W = pd.DataFrame(W, columns=['sygnal', 'mies', 'przypadkow', 'miesiecy', 'roznica', 'blad', 'lat_na_plus']); print(W.round(1).to_string(index=False)); W.round(3).to_csv(f'../wyniki/r312_{sys.argv[1].lower()}_po_sygnale.csv', index=False)
    baz = tuple(TK.index(t) for t in (() if gpw else ('AVGO', 'NVDA'))); V = [('obecna 10/10 co 3 mies.', 10, 3, 'bez sygnału', 0, ())] + [(s, 30, 1, s, w, ()) for s in RB for w in (0, 1)] + ([] if gpw else [(s + ' bez AVGO i NVDA', 30, 1, s, 0, baz) for s in ('bez sygnału', 'A: GLB', 'B: dół kanału ≤ −0,5', 'C: A albo B')])
    ST = pd.period_range(T0[0], '2021-12', freq='M')[::3]; T = []; r0 = {}; n2 = len(pd.period_range(*T0, freq='M')) // 2
    B = lambda v, okr, pod, prz: biegS(('r', 10, v[1], v[2], prz, pod, okr, False, v[5], v[3], v[4]))
    for v in V:
        X = [B(v, T0, 0, p) for p in range(1, v[2] + 1)]; Y = [B(v, T0, 1, p) for p in range(1, v[2] + 1)] if not v[4] else None; md = lambda f, Q=X: np.median([f(x[0]) for x in Q]); st = np.array([cagr(B(v, (str(m), T0[1]), 0, (m - 1).month)[0]) for m in ST]); r0.setdefault((v[4], v[5]), st if v[3] == 'bez sygnału' and v[1] == 30 else None)
        if v[3] == 'bez sygnału' and v[1] == 30: r0[(v[4], v[5])] = st
        o = r0[(v[4], v[5])]; T.append(dict(wersja=v[0], wolne='indeks' if v[4] else 'gotówka', CAGR=md(cagr), DD=md(dd), Sh=md(sh), po_pod=md(cagr, Y) if Y else np.nan, I=md(lambda x: cagr(x[:n2])), II=md(lambda x: cagr(x[n2:])), w_akcjach=100 * np.mean([x[3] for x in X]), zak=np.mean([x[1] for x in X]), starty_vs_bez=100 * np.mean(st > o) if o is not None else np.nan))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv(f'../wyniki/r312_{sys.argv[1].lower()}.csv', index=False); s = RYN[[IDX.get_loc(m) for m in pd.period_range(*T0, freq='M')]]; print('indeks', round(cagr(s), 1), round(dd(s)), round(cagr(s[:n2]), 1), round(cagr(s[n2:]), 1))
