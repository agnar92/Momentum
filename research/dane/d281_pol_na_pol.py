"""Etap 264: 50 % USA (10 lat) + 50 % GPW (30 tygodni), krzywa kapitału i spadki w złotych."""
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
sr = lambda X: X[int(np.argsort([cagr(z) for z in X])[1])]
DT.RN, DT.WN = {'r': RA}, {}; us = sr([DT.bieg48(('r', 10, 10, 3, p, 0, T0, False, ()))[0] for p in (1, 2, 3)]); GP.ini({'r': RG}, {}); gXs = [GP.biegG(('r', 10, 10, 3, p, 0, T0, False, ())) for p in (1, 2, 3)]; gp = sr([x[0] for x in gXs])
NG = [t[:-3] for t in GP.W.columns]; jb = [i for i in range(3) if gXs[i][0] is gp][0]; top = gXs[jb][2]
print('przesunięcia GPW', [(round(cagr(x[0]), 1), round(dd(x[0]))) for x in gXs], 'najwięcej dały', [NG[t] for t in top[:6]]); mm = OK[int(np.argmax(gp))]; k_ = GP.IDX.get_loc(mm); print('najlepszy miesiąc', mm, round(100 * gp.max()), '%:', [(NG[t], round(100 * GP.RW[k_][t])) for t in np.argsort(-GP.RW[k_] * ix)[:4]]); print([(str(m), NG[top[0]], round(float(GP.W.iloc[GP.IDX.get_loc(m), top[0]]), 2)) for m in pd.period_range('2019-12', '2021-02', freq='M')])
bz = {q: sr([GP.biegG(('r', 10, 10, 3, p, 0, T0, False, tuple(top[:q])))[0] for p in (1, 2, 3)]) for q in (1, 3)}
s = SR.loc[T0[0]:T0[1]].values; wig = GP.WI.loc[T0[0]:T0[1]].values; pula = np.array([GP.RW[GP.IDX.get_loc(m)][PU[m - 1]].mean() for m in OK]); fx = yf.download('USDPLN=X', start='2011-12-01', end='2026-12-02', progress=False)['Close'].squeeze().dropna(); fx = fx.groupby(fx.index.to_period('M')).last(); assert not set(OK) - set(fx.index); f = fx.pct_change().loc[T0[0]:T0[1]].values
print('dolar', round(fx['2012-01'], 2), '->', round(fx['2026-11'], 2), 'średnio spółek GPW', round(np.mean([min(len(RG[m]), 10) for m in OK - 1]), 1)); zl = lambda x: (1 + x) * (1 + f) - 1
def pol(a, b):
    x, y, o = .5, .5, []
    for i, m in enumerate(OK):
        if m.month == 1: x = y = (x + y) / 2
        t = x + y; x *= 1 + a[i]; y *= 1 + b[i]; o.append((x + y) / t - 1)
    return np.array(o)
ost = (1 + gp) * (1 + wig) / (1 + pula) - 1; K = {'USA + GPW po połowie': (pol(zl(us), gp), '#f47230', 3), 'GPW, 30 tygodni': (gp, '#00b894', 1.8), 'USA, 10 lat': (zl(us), '#257de0', 1.8), 'Pół S&P 500, pół WIG': (pol(zl(s), wig), '#6b6a65', 1.8)}
W = {n: r for n, (r, _, _) in K.items()} | {'50/50 bez zmian dolara': pol(us, gp), 'USA w dolarach': us, 'S&P 500 w zł': zl(s), 'WIG': wig, 'GPW ostrożnie': ost, '50/50, GPW ostrożnie': pol(zl(us), ost), 'GPW bez najlepszej': bz[1], '50/50 bez najlepszej z GPW': pol(zl(us), bz[1]), 'GPW bez 3 najlepszych': bz[3], '50/50 bez 3 z GPW': pol(zl(us), bz[3]), '50/50 USA lista + S&P 500 (zł)': pol(zl(us), zl(s))}; Y = np.array([m.year for m in OK]); R = []
for n, r in W.items(): e = np.append(1, np.cumprod(1 + r)); d = e / np.maximum.accumulate(e) - 1; R.append(dict(co=n, koniec=10 * e[-1], CAGR=cagr(r), DD=100 * d.min(), dolek=str((OK[0] - 1) + int(d.argmin())), Sh=sh(r), pod_szczytem=max(len(q) for q in ''.join('1' if z < -1e-12 else ' ' for z in d).split()), dzis=100 * d[-1], I=cagr(r[:89]), II=cagr(r[89:]), najg_rok=min(100 * (np.prod(1 + r[Y == q]) - 1) for q in np.unique(Y))))
R = pd.DataFrame(R); print(R.round(2).to_string(index=False)); R.round(3).to_csv('../wyniki/r315_pol_na_pol.csv', index=False); print('korelacja miesięczna USA–GPW', round(np.corrcoef(zl(us), gp)[0, 1], 2)); print({int(q): tuple(round(100 * (np.prod(1 + r[Y == q]) - 1)) for r, _, _ in K.values()) for q in np.unique(Y)})
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': '#191919', 'xtick.color': '#5f5e5a', 'ytick.color': '#5f5e5a'}); dt_ = [pd.Timestamp('2012-01-31')] + [m.to_timestamp(how='end') for m in OK]
F, (A, B) = plt.subplots(2, 1, figsize=(11, 8.8), height_ratios=[2.2, 1.2], sharex=True, facecolor='#fcfcfb'); pod = []
for n, (r, c, w) in K.items(): e = 10 * np.append(1, np.cumprod(1 + r)); d = 100 * (e / np.maximum.accumulate(e) - 1); A.plot(dt_, e, color=c, lw=w, zorder=2 + w); B.plot(dt_, d, color=c, lw=w * .75, zorder=2 + w); i = int(d.argmin()); B.plot(dt_[i], d[i], 'o', color=c, ms=7, mec='#fcfcfb', mew=1.5, zorder=9); pod.append([np.log10(e[-1]), f'{n}\n{e[-1]:.0f} tys. zł', c, f'{n.replace("USA + GPW po połowie", "po połowie").replace("Pół S&P 500, pół WIG", "same indeksy").split(",")[0]}: −{-d[i]:.0f} %'])
A.set_yscale('log'); mx = 1.25 * max(10 ** p[0] for p in pod); mxe = max((10 * np.cumprod(1 + r)).max() for r, _, _ in K.values()) * 1.15; A.set_ylim(8, max(mx, mxe)); t = [v for v in (10, 20, 50, 100, 200, 500, 1000) if v < A.get_ylim()[1]]; A.set_yticks(t); A.set_yticklabels([str(v) for v in t]); A.minorticks_off(); od = np.log10(A.get_ylim()[1] / 8) * .115; q = sorted(pod, key=lambda p: p[0]); yy = []
for p in q: yy.append(max(p[0], yy[-1] + od) if yy else p[0])
for p, y in zip(q, yy): A.annotate(p[1], (dt_[-1], 10 ** p[0]), xytext=(1.03, 10 ** y), textcoords=('axes fraction', 'data'), va='center', weight='bold', arrowprops=dict(arrowstyle='-', color=p[2], lw=1.2, shrinkA=2, shrinkB=0), annotation_clip=False)
iM = 1 + list(OK).index(pd.Period('2020-07', 'M')); A.annotate('Lipiec 2020: Mercator\nMedical +316 %', (dt_[iM], 10 * np.cumprod(1 + gp)[iM - 1]), xytext=(-14, 28), textcoords='offset points', ha='right', va='center', fontsize=10, color='#5f5e5a', arrowprops=dict(arrowstyle='-', color='#8a8984', lw=1))
A.text(0, 1.115, 'Ile byłoby dziś z 10 tys. zł włożonych na początku 2012 roku', transform=A.transAxes, fontsize=16, weight='bold'); A.text(0, 1.05, 'W tys. zł, skala logarytmiczna. Test historyczny, przed podatkiem. Wynik GPW zawyżony (dzisiejszy skład indeksów).', transform=A.transAxes, color='#5f5e5a', fontsize=10.5)
B.text(0, 1.05, 'Spadek od ostatniego szczytu, %', transform=B.transAxes, weight='bold'); B.text(1.03, .55, 'Najgłębszy spadek\n' + '\n'.join(p[3] for p in pod), transform=B.transAxes, va='center', linespacing=1.5, weight='bold')
for q in (A, B): q.set_facecolor('#fcfcfb'); q.grid(axis='y', color='#e4e3de', lw=.8); q.set_axisbelow(True); [q.spines[z].set_visible(False) for z in ('top', 'right', 'left')]; q.spines['bottom'].set_color('#c9c8c2'); q.tick_params(length=0)
A.set_xlim(dt_[0], dt_[-1]); F.subplots_adjust(left=.06, right=.775, top=.89, bottom=.05, hspace=.16); F.savefig(sys.argv[1], dpi=180, facecolor=F.get_facecolor())
