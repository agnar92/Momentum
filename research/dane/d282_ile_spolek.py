"""Etap 265: ile spółek na rynek przy 50 % USA (10 lat) + 50 % GPW (30 tygodni)."""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yfinance as yf
import d257_tempo as DT
import d274_gpw_kanal as GP
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_, tyg
T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M'); H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA, RG, PU = {}, {}, {}; sk = GP.json_sklad(); ix = np.array([t[:-3] in sk for t in GP.W.columns])
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
rank = lambda P, r, c, dz: P[(q := np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz)[0])[np.argsort(-(r * c)[q], kind='stable')]].tolist()
with np.errstate(all='ignore'):
    for m in pd.period_range('2012-01', '2026-11', freq='M'):
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; RA[m] = rank(P, *mies_(H[k - 120:k + 1][:, P], 1))
        P = np.nonzero(ix & GP.FIN[GP.IDX.get_loc(m)])[0]; j = GP.KON[m]; RG[m] = rank(P, *tyg(GP.LC[j - 29:j + 1][:, P])[:3]); PU[m] = P
NN = (3, 4, 5, 6, 8, 10, 12, 15, 20); fx = yf.download('USDPLN=X', start='2011-12-01', end='2026-12-02', progress=False)['Close'].squeeze().dropna(); fx = fx.groupby(fx.index.to_period('M')).last(); f = fx.pct_change().loc[T0[0]:T0[1]].values; zl = lambda x: (1 + x) * (1 + f) - 1
s = SR.loc[T0[0]:T0[1]].values; wig = GP.WI.loc[T0[0]:T0[1]].values; pula = np.array([GP.RW[GP.IDX.get_loc(m)][PU[m - 1]].mean() for m in OK]); STY = np.array([m.month == 1 for m in OK])
def pol(a, b):
    x, y, o = .5, .5, []
    for i in range(len(a)):
        if STY[i]: x = y = (x + y) / 2
        t = x + y; x *= 1 + a[i]; y *= 1 + b[i]; o.append((x + y) / t - 1)
    return np.array(o)
DT.RN, DT.WN = {'r': RA}, {}; GP.ini({'r': RG}, {}); US, GG, UB, GB = {}, {}, {}, {}
for N in NN:
    for p in (1, 2, 3):
        z = DT.bieg48(('r', N, N, 3, p, 0, T0, False, ())); US[N, p] = zl(z[0]); UB[N, p] = zl(DT.bieg48(('r', N, N, 3, p, 0, T0, False, (z[2][0],)))[0]); z = GP.biegG(('r', N, N, 3, p, 0, T0, False, ())); GG[N, p] = z[0]; GB[N, p] = GP.biegG(('r', N, N, 3, p, 0, T0, False, (z[2][0],)))[0]
zaj = {N: 100 * np.mean([min(len(RG[m]), N) / N for m in OK - 1]) for N in NN}; PA = [(p, q) for p in (1, 2, 3) for q in (1, 2, 3)]; ost = lambda g: (1 + g) * (1 + wig) / (1 + pula) - 1
def wiersz(a, b):
    X = [pol(US[a, p], GG[b, q]) for p, q in PA]; Z = [pol(UB[a, p], GB[b, q]) for p, q in PA]; O = [pol(US[a, p], ost(GG[b, q])) for p, q in PA]; c = [cagr(x) for x in X]; md = lambda fn, Q=X: np.median([fn(x) for x in Q])
    return dict(USA=a, GPW=b, CAGR=np.median(c), mn=min(c), mx=max(c), DD=md(dd), DDmin=min(dd(x) for x in X), Sh=md(sh), I=md(lambda x: cagr(x[:89])), II=md(lambda x: cagr(x[89:])), bez_naj=md(cagr, Z), bez_naj_DD=md(dd, Z), bez_naj_Sh=md(sh, Z), ostroznie=md(cagr, O), ostroznie_DD=md(dd, O), GPW_zajete=zaj[b])
R = pd.DataFrame([wiersz(N, N) for N in NN]); print(R.round(1).assign(Sh=R.Sh.round(2), bez_naj_Sh=R.bez_naj_Sh.round(2)).to_string(index=False)); G = pd.DataFrame([wiersz(a, b) for a in NN for b in NN]); R.round(3).to_csv('../wyniki/r316_ile_spolek.csv', index=False); G.round(3).to_csv('../wyniki/r316_siatka.csv', index=False)
for k, d in (('CAGR', 0), ('DD', 0), ('bez_naj', 1), ('bez_naj_Sh', 2)): print(k, 'wiersze USA, kolumny GPW'); print(G.pivot(index='USA', columns='GPW', values=k).round(d).to_string())
for n, D in (('USA', US), ('GPW', GG), ('USA bez najl.', UB), ('GPW bez najl.', GB)): print(n, {N: f"{np.median([cagr(D[N, p]) for p in (1, 2, 3)]):.1f}/{np.median([dd(D[N, p]) for p in (1, 2, 3)]):.0f}" for N in NN})
import pickle; pickle.dump(dict(X={N: sorted([pol(US[N, p], GG[N, q]) for p, q in PA], key=cagr)[4] for N in NN}, idx=pol(zl(s), wig), OK=OK), open(sys.argv[1], 'wb'))
