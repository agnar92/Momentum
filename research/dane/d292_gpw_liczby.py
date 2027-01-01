"""Etap 273: na jakie liczby można liczyć na GPW z 30 tygodni; kontrola odniesienia dla USA."""
import d274_gpw_kanal as GP
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_, tyg
I = GP.IDX; R = np.nan_to_num(GP.RW); sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in GP.W.columns]); NG = [t[:-3] for t in GP.W.columns]; kon = I.get_loc(pd.Period('2026-11', 'M')) + 1; Z, RG, PO = [], {}, {}
with np.errstate(all='ignore'):
    for m in pd.period_range('2009-12', '2026-11', freq='M'):
        i = I.get_loc(m); P = np.nonzero(ix & GP.FIN[i])[0]; j = GP.KON[m]; r, c, dz, _ = tyg(GP.LC[j - 29:j + 1][:, P]); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz)[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]; RG[m] = P[q].tolist()
        for g, l in (('10', P[q[:10]]), ('pula', P)):
            for t in l:
                e = np.cumprod(1 + R[i + 1:min(i + 13, kon), t])
                if len(e): Z.append((g, m.year, NG[t], len(e), *[e[h - 1] - 1 if len(e) >= h else np.nan for h in (1, 3, 6, 12)], *[x for h in (3, 6, 12) for x in ((e[:h].max() - 1, e[:h].min() - 1) if len(e) >= h else (np.nan, np.nan))]))
K = ['g', 'rok', 't', 'n', 'r1', 'r3', 'r6', 'r12', 'mx3', 'mn3', 'mx6', 'mn6', 'mx12', 'mn12']; Z = pd.DataFrame(Z, columns=K); T = []
for g in ('10', 'pula'):
    for h in (1, 3, 6, 12): x = 100 * Z[Z.g == g][f'r{h}'].dropna(); T.append(dict(grupa=g, po=h, przyp=len(x), najg10=x.quantile(.1), najg25=x.quantile(.25), srodek=x.median(), najl25=x.quantile(.75), najl10=x.quantile(.9), srednia=x.mean(), strata=100 * (x < 0).mean()))
T = pd.DataFrame(T); print(T.round(0).to_string(index=False)); T.round(2).to_csv('../wyniki/r324_gpw_zwroty.csv', index=False)
for g in ('10', 'pula'):
    a = Z[Z.g == g]; print(g, {h: {**{f'+{c}': round(100 * (a[f'mx{h}'].dropna() >= c / 100).mean()) for c in (10, 20, 30, 50)}, **{f'-{c}': round(100 * (a[f'mn{h}'].dropna() <= -c / 100).mean()) for c in (10, 20, 30)}} for h in (3, 6, 12)})
a = Z[Z.g == '10']; b = Z[Z.g == 'pula']; print('środek po 3 mies. wg roku', {int(y): (round(100 * v.r3.median()), round(100 * b[b.rok == y].r3.median()), len(v)) for y, v in a.groupby('rok')})
TR = []
for prz in (1, 2, 3):
    w = {}
    for m in pd.period_range('2010-01', '2026-11', freq='M'):
        i = I.get_loc(m)
        if (m.month - prz) % 3 == 0:
            for t in [t for t in w if t not in RG[m][:10]]: k = w.pop(t); TR.append((NG[t], str(k), i - I.get_loc(k), .997 ** 2 * np.prod(1 + R[I.get_loc(k) + 1:i + 1, t]) - 1))
            for t in RG[m][:10]:
                if t not in w: w[t] = m
X = pd.DataFrame(TR, columns=['t', 'kupno', 'mies', 'w']); print('transakcje', len(X), 'na plus', round(100 * (X.w > 0).mean()), 'środek', round(100 * X.w.median(), 1), 'średnia', round(100 * X.w.mean(), 1), 'bez 3 najlepszych', round(100 * X.w.sort_values()[:-3].mean(), 1), 'śr. zysk', round(100 * X[X.w > 0].w.mean(), 1), 'śr. strata', round(100 * X[X.w <= 0].w.mean(), 1), 'mies.', X.mies.mean().round(1), X.mies.median(), 'kwantyle', (100 * X.w.quantile([.05, .1, .25, .75, .9, .95])).round(0).to_dict()); print(X.sort_values('w').iloc[[0, 1, 2, -5, -4, -3, -2, -1]].round(2).to_string(index=False))
H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, O = {}, []; L = np.log1p(np.where(np.isfinite(RW), RW, 0)); ss = np.log1p(SR.reindex(IDX).fillna(0).values); KN = IDX.get_loc(pd.Period('2026-11', 'M')) + 1
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
with np.errstate(all='ignore'):
    for m in pd.period_range('2012-01', '2025-11', freq='M'):
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; h = H[k - 120:k + 1][:, P]; r, c, dz = mies_(h, 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz & np.isfinite(h[0]))[0]; q = q[np.argsort(-(r * c)[q], kind='stable')][:10]
        for hz in (12, 24, 60):
            if i + hz >= KN: continue
            M = np.cumsum(L[i + 1:i + 1 + hz], 0).max(0); sM = np.cumsum(ss[i + 1:i + 1 + hz]).max(); E = np.expm1(np.cumsum(L[i + 1:i + 1 + hz], 0)[-1] * 12 / hz)
            for s in q: g_ = np.log1p(r[s]); O.append((hz, M[P[s]] >= g_, (M[P] >= g_).mean(), sM >= g_, E[P[s]], np.median(E[P])))
O = pd.DataFrame(O, columns=['hz', 'dziesiatka', 'setka', 'spy', 'rok10', 'rok100']); print('ten sam cel, % osiągnięć'); print((100 * O.groupby('hz')[['dziesiatka', 'setka', 'spy']].mean()).round(0)); print('na rok, mediana', (100 * O.groupby('hz')[['rok10', 'rok100']].median()).round(0).to_dict())
