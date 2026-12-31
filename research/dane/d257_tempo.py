"""Etap 248: równy długi wzrost w kanale (bez najlepszego roku × R²), faworyzowanie przyspieszających."""
import sys
from d251_large_cap import *   # noqa: F403
def ini48(a, w): global RN, WN; RN = a; WN = w
def bieg48(a):   # lista, N, sprzedaż poza, co ile mies., przesunięcie, podatek, okres, wagi, bez
    n, N, poza, co, prz0, pod, okr, wagi, bez = a; w, bs, cash, out, zak, strata, brut, wk = {}, {}, 1., [], 0, 0., 0., {}; ms = pd.period_range(*okr, freq='M')
    for q, m in enumerate(ms):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; prz = q == 0 or (d.month - prz0) % co == 0; r = [t for t in RN[n][d] if t not in bez]; top = set(r[:poza])
        for t in list(w):
            if not FIN[i, t] or (prz and t not in top): x = w.pop(t); cash += x; ob += x; brut += x - bs.pop(t)
        if prz or len(w) < N:
            nowe = [t for t in r if t not in w][:N - len(w)]
            if wagi and prz:
                sk = list(w) + nowe; f = {t: WN[d][t] for t in sk}; sf = max(sum(f.values()), 1e-9); u = tot * min(len(sk) / N, 1)
                for t in sk:
                    c, s = u * f[t] / sf, w.get(t, 0.)
                    if c < s: brut += (s - c) * (1 - bs[t] / s); bs[t] *= c / s
                    else: bs[t] = bs.get(t, 0.) + c - s
                    zak += t not in w; w[t] = c; cash -= c - s; ob += abs(c - s)
            else:
                for t in nowe:
                    x = min(tot / N, cash)
                    if x <= 1e-9: break
                    cash -= x; w[t] = bs[t] = x; ob += x; zak += 1
        for t, v in w.items(): wk[t] = wk.get(t, 0) + v / tot * RW[i + 1][t]
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs, cash = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}, cash * f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), zak / len(out) * 12, sorted(wk, key=wk.get)[::-1]
def nach(H, k, n):   # nachylenie z ostatnich n miesięcy
    Y = H[k - n + 1:k + 1]; x = np.arange(n) - (n - 1) / 2; return (x[:, None] * Y).sum(0) / (x ** 2).sum()
def cechy(H, M12, k):
    x = np.arange(k + 1)[:, None].astype(float); g = np.isfinite(H[:k + 1]); n = np.maximum(g.sum(0), 1); Y = np.where(g, H[:k + 1], 0); X = np.where(g, x, 0); mx, my = X.sum(0) / n, Y.sum(0) / n; vx, vy = (X ** 2).sum(0) / n - mx ** 2, (Y ** 2).sum(0) / n - my ** 2; b = ((X * Y).sum(0) / n - mx * my) / np.maximum(vx, 1e-9); r2 = b ** 2 * vx / np.maximum(vy, 1e-12); p = np.where(g.any(0), g.argmax(0), k); z = (H[k] - my - b * (k - mx)) / np.sqrt(np.maximum(vy * (1 - r2), 1e-9))
    return np.where((g.sum(0) >= 36) & g[k], b, np.nan), r2, (k - p) / 12, z, (H[k] - H[p, np.arange(H.shape[1])] - M12[k]) / np.maximum(k - p - 12, 1)
if __name__ == '__main__':
    H, d0 = historia(); D12 = np.full_like(H, np.nan); D12[12:] = H[12:] - H[:-12]; M12 = np.fmax.accumulate(D12, 0); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}; WA = {}; WI = []; IL = {}; ss = SR.reindex(IDX).fillna(0).values
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); k = d0 + i; b, r2, l, z, bn = cechy(H, M12, k); rok = np.exp(12 * b) - 1; bez = np.exp(12 * bn) - 1; te = nach(H, k, 24) / b; t12 = nach(H, k, 12) / b; ok = np.isfinite(b) & np.isfinite(te) & (b > 0) & (bn > 0) & (l >= 2.95) & (np.abs(z) <= 2); f, f12 = np.clip(te, .5, 1.5), np.clip(t12, .5, 1.5); B = bez * r2; WA[m] = np.nan_to_num(f, nan=1.)
            PK = {'A linia×R²': rok * r2, 'B równy wzrost': B, 'C przyspieszające wyżej': B * f, 'C tempo 12 mies.': B * f12, 'E bez zwalniających': np.where(te >= .5, B, -1), 'F odwrotnie': B / f}; ko = np.argsort(-kap, kind='stable')
            for n_ in (100, 500):
                P = ko[:n_]; P = P[ok[P]]; IL.setdefault(n_, []).append(len(P))
                for a, v in PK.items(): Q = P[v[P] > 0]; RA.setdefault(f'{n_} {a}', {})[m] = Q[np.argsort(-v[Q], kind='stable')].tolist()
                if i + 12 < len(IDX):
                    fi = FIN[i + 1:i + 13]; zw = np.prod(1 + np.nan_to_num(np.where(fi, RW[i + 1:i + 13], ss[i + 1:i + 13][:, None])), 0); sp = np.prod(1 + ss[i + 1:i + 13]); WI += [(n_, te[t], 100 * (zw[t] - sp)) for t in RA[f'{n_} B równy wzrost'][m][:30]]
    op = lambda t: f'{TK[t]} {100 * B[t] * f[t]:.0f} (linia {100 * rok[t]:.0f}%, bez najl. roku {100 * bez[t]:.0f}%, R2 {r2[t]:.2f}, odch {z[t]:+.1f}, tempo {te[t]:.1f}, {l[t]:.0f} l.)'
    print('spełnia', {a: round(np.mean(v)) for a, v in IL.items()})
    for a in ('100 C przyspieszające wyżej', '500 C przyspieszające wyżej'): print(a, '\n   ' + '\n   '.join(op(t) for t in RA[a][IDX[-1]][:15]))
    print('inne:', '; '.join(op(j_[t]) for t in ('AAPL', 'AVGO', 'NVDA', 'MU', 'MRNA', 'SNDK', 'TSLA', 'PLTR', 'UNH') if t in j_)); WI = pd.DataFrame(WI, columns=['k', 't', 'n']); WI['tempo'] = pd.cut(WI.t, [-99, 0, .5, 1, 1.5, 2, 99]); print(WI.groupby(['k', 'tempo'], observed=True).n.agg(['size', 'mean', 'median', lambda x: 100 * (x > 0).mean()]).round(1).to_string())
    if len(sys.argv) > 1: sys.exit()
    V = [(f'100 {a}', c, 0) for a in ('A linia×R²', 'B równy wzrost', 'C przyspieszające wyżej', 'E bez zwalniających', 'F odwrotnie') for c in (12, 3)] + [('100 C tempo 12 mies.', 12, 0), ('100 B równy wzrost', 12, 1), ('100 B równy wzrost', 3, 1)] + [(f'500 {a}', 12, 0) for a in ('A linia×R²', 'B równy wzrost', 'C przyspieszające wyżej', 'E bez zwalniających')]; ST = pd.period_range('2012-02', '2021-12', freq='3M')
    zad = [(n, 10, 10, c, mr, pod, T1, wg, ()) for n, c, wg in V for pod in (0, 1) for mr in range(1, c + 1)]
    with mp.Pool(initializer=ini48, initargs=(RA, WA)) as p: R = p.map(bieg48, zad, 6); Z = p.map(bieg48, [(n, 10, 10, c, (m - 1).month, 0, (str(m), T1[1]), wg, ()) for n, c, wg in V for m in ST], 6); W3 = p.map(bieg48, [(*q[:8], tuple(x[2][:3])) for q, x in zip(zad, R) if q[5] == 0 and q[4] in (1, 7)], 3); B3 = {}; [B3.setdefault((q[0], q[3], q[7]), []).append(x) for q, x in zip([q for q in zad if q[5] == 0 and q[4] in (1, 7)], W3)]
    G = lambda v, pod: [x for q, x in zip(zad, R) if (q[0], q[3], q[7]) == v and q[5] == pod]; md = lambda f, X: np.median([f(x[0]) for x in X]); nad = lambda j: np.array([cagr(Z[j * len(ST) + q][0]) - cagr(SR.loc[str(m):T1[1]].values) for q, m in enumerate(ST)])
    T = pd.DataFrame([dict(wersja=v[0] + (' + wielkość wg tempa' if v[2] else ''), co=v[1], CAGR=md(cagr, G(v, 0)), mn=min(cagr(x[0]) for x in G(v, 0)), mx=max(cagr(x[0]) for x in G(v, 0)), DD=md(dd, G(v, 0)), Sh=md(sh, G(v, 0)), po_pod=md(cagr, G(v, 1)), I=md(lambda x: cagr(x[:89]), G(v, 1)), II=md(lambda x: cagr(x[89:]), G(v, 1)), bez3=md(cagr, B3[v]), zak=np.mean([x[1] for x in G(v, 0)]), starty=100 * np.mean(nad(j) > 0), nadSPY=np.median(nad(j)), p10=np.quantile(nad(j), .1)) for j, v in enumerate(V)]); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r298_tempo.csv', index=False)
    Y = np.array([m.year for m in pd.period_range(*T1, freq='M')]); [print(v, {int(q): round(100 * (np.prod(1 + np.mean([x[0] for x in G(v, 0)], 0)[Y == q]) - 1)) for q in np.unique(Y)}, [TK[t] for t in G(v, 0)[0][2][:5]]) for v in V[2:6]]; [print(m, ' '.join(TK[t] for t in RA['100 C przyspieszające wyżej'][pd.Period(m, 'M')][:10])) for m in ('2012-01', '2016-01', '2020-01', '2021-10', '2024-01')]
