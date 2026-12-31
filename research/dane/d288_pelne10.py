"""Etap 270: liczby do opisu na stronie: pełne 10 lat historii, USA (też bez AVGO i NVDA) i GPW."""
import d274_gpw_kanal as GP
import d257_tempo as DT
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, RA, RG = {}, {}, {}; sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in GP.W.columns]); HG = np.log(GP.W.values)
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
def lista(h, P): r, c, dz = mies_(h, 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz & np.isfinite(HH[:len(HH)]).any() & (np.isfinite(h).argmax(0) == 0))[0]; return P[q[np.argsort(-(r * c)[q], kind='stable')]].tolist()
with np.errstate(all='ignore'):
    for m in pd.period_range('2009-12', '2026-11', freq='M'):
        i = GP.IDX.get_loc(m); P = np.nonzero(ix & GP.FIN[i])[0]; HH = HG; pr = lambda A, k: np.where(np.isfinite(A[:max(k - 120, 0) + 1]).any(0), 1, 0); h = HG[i - 120:i + 1][:, P] if i >= 120 else None; RG[m] = [t for t in lista(h, P)] if h is not None else []
        if m < pd.Period('2012-01', 'M'): continue
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; RA[m] = lista(H[k - 120:k + 1][:, P], P)
DT.RN, DT.WN = {'r': RA}, {}; GP.ini({'r': RG}, {}); T0 = ('2012-02', '2026-11'); Y = np.array([m.year for m in pd.period_range(*T0, freq='M')]); med = lambda f, X: round(float(np.median([f(x) for x in X])), 1)
for n, bez in (('USA', ()), ('bez AVGO', (j_['AVGO'],)), ('bez AVGO i NVDA', (j_['AVGO'], j_['NVDA']))):
    X = [DT.bieg48(('r', 10, 10, 3, p, 0, T0, False, bez))[0] for p in (1, 2, 3)]; Z = [DT.bieg48(('r', 10, 10, 3, p, 1, T0, False, bez))[0] for p in (1, 2, 3)]; print(n, med(cagr, X), med(dd, X), 'po podatku', med(cagr, Z), '2022', med(lambda x: 100 * (np.prod(1 + x[Y == 2022]) - 1), X), 'połowy', med(lambda x: cagr(x[:89]), X), med(lambda x: cagr(x[89:]), X))
X = [GP.biegG(('r', 10, 10, 3, p, 0, ('2010-02', '2026-11'), False, ()))[0] for p in (1, 2, 3)]; print('GPW od 2010', med(cagr, X), med(dd, X), 'spełnia śr.', np.mean([len(v) for v in RG.values()]).round(1), 'dane GPW od', GP.IDX[0], 'miesięcy bez pełnych 10 lat', sum(GP.IDX.get_loc(m) < 120 for m in RG))
print('min. spełnia USA', min(map(len, RA.values())))
