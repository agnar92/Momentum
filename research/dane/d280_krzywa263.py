"""Krzywa kapitału: lista USA 10 lat, pół na pół z S&P 500 i sam S&P 500 (etap 263)."""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; RA = {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M')
for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
with np.errstate(all='ignore'):
    for m in pd.period_range('2012-01', IDX[-1], freq='M'):
        i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]; r, uu, dz = mies_(H[k - 120:k + 1][:, P], 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (uu > .8) & dz)[0]; RA[m] = P[q[np.argsort(-(r * uu)[q], kind='stable')]].tolist()
import d257_tempo as DT
DT.RN, DT.WN = {'r': RA}, {}; X = [DT.bieg48(('r', 10, 10, 3, p, 0, T0, False, ()))[0] for p in (1, 2, 3)]; x = X[int(np.argsort([cagr(z) for z in X])[1])]; s = SR.loc[T0[0]:T0[1]].values
a, b, o = .5, .5, []
for i, m in enumerate(OK):
    if m.month == 1: a = b = (a + b) / 2
    t = a + b; a *= 1 + x[i]; b *= 1 + s[i]; o.append((a + b) / t - 1)
K = {'Lista USA, 10 lat': (x, '#2a78d6', 2.4), 'Pół lista, pół S&P 500': (np.array(o), '#eb6834', 2.4), 'S&P 500': (s, '#6b6a65', 1.8)}; dt_ = [pd.Timestamp('2012-01-31')] + [m.to_timestamp(how='end') for m in OK]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': '#1a1a19', 'axes.labelcolor': '#5f5e5a', 'xtick.color': '#5f5e5a', 'ytick.color': '#5f5e5a'})
f, (A, B) = plt.subplots(2, 1, figsize=(11, 8.4), height_ratios=[2.4, 1], sharex=True, facecolor='#fcfcfb'); KON = []; R = []
for n, (r, c, w) in K.items():
    e = np.append(1, np.cumprod(1 + r)) * 10; d = e / np.maximum.accumulate(e) - 1; A.plot(dt_, e, color=c, lw=w, solid_capstyle='round'); B.plot(dt_, 100 * d, color=c, lw=w * .8); KON.append((e[-1], n)); R.append(dict(co=n, koniec=e[-1], CAGR=cagr(r), DD=100 * d.min(), dolek=str(dt_[int(d.argmin())])[:7], najdluzej_pod_szczytem_mies=max(len(q) for q in ''.join('1' if z < 0 else ' ' for z in d).split())))
    A.annotate(f'{n}\n{e[-1]:.0f} tys. zł', (dt_[-1], e[-1]), xytext=(9, 0), textcoords='offset points', va='center', fontsize=11, weight='bold')
A.set_yscale('log'); A.set_yticks([10, 20, 50, 100, 200]); A.set_yticklabels(['10', '20', '50', '100', '200']); A.minorticks_off(); A.set_ylim(8.5, 260)
A.text(0, 1.115, 'Ile byłoby dziś z 10 tys. zł włożonych na początku 2012 roku', transform=A.transAxes, fontsize=16, weight='bold'); A.text(0, 1.05, 'W tys. zł, skala logarytmiczna. Test historyczny, przed podatkiem, bez zmian kursu dolara.', transform=A.transAxes, color='#5f5e5a')
B.text(0, 1.06, 'Spadek od ostatniego szczytu, %', transform=B.transAxes, weight='bold'); B.set_yticks([0, -10, -20, -30, -40, -50]); B.set_ylim(-54, 2)
for n, (r, c, w) in K.items():
    e = np.append(1, np.cumprod(1 + r)); d = 100 * (e / np.maximum.accumulate(e) - 1); i = int(d.argmin()); B.plot(dt_[i], d[i], 'o', color=c, ms=7, mec='#fcfcfb', mew=1.5)
B.text(1.015, .62, 'Najgłębiej, IX 2022\n' + '\n'.join(f'{n}: −{-w["DD"]:.0f} %' for n, w in zip(('lista', 'pół na pół', 'S&P 500'), R)), transform=B.transAxes, va='center', linespacing=1.45, weight='bold')
for q in (A, B): q.set_facecolor('#fcfcfb'); q.grid(axis='y', color='#e4e3de', lw=.8); q.set_axisbelow(True); [q.spines[z].set_visible(False) for z in ('top', 'right', 'left')]; q.spines['bottom'].set_color('#c9c8c2'); q.tick_params(length=0)
A.set_xlim(dt_[0], dt_[-1]); f.subplots_adjust(left=.06, right=.8, top=.89, bottom=.05, hspace=.17); f.savefig(sys.argv[1], dpi=180, facecolor=f.get_facecolor()); print('dziś od szczytu', {n: round(100 * (np.cumprod(1 + r)[-1] / np.cumprod(1 + r).max() - 1)) for n, (r, _, _) in K.items()}); print(pd.DataFrame(R).round(1).to_string(index=False)); Y = np.array([m.year for m in OK]); print({int(y): tuple(round(100 * (np.prod(1 + r[Y == y]) - 1)) for r, _, _ in K.values()) for y in np.unique(Y)})
