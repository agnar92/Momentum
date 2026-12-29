"""Etap 203: wykres i dzisiejszy ranking kąta (karty, tygodniowo, do 5 lat)."""
import os, json, numpy as np, pandas as pd
from d161_etf_style import cagr, dd
K, BA, s = pd.read_pickle(f"{os.environ['E181']}/kat203.pkl"); M = pd.period_range('2012-02', '2026-11', freq='M')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); g = lambda p, w, n, t: K[p, 60, 12, w, n, t]
for l, r, c in (('S&P 500', s, 'gray'), ('Wszystkie jakościowe po równo', BA['jak'], 'tab:cyan'), ('20 o największym kącie, zakup w ±1 odchyleniu', g('jak', '±1', 20, 1), 'tab:green'), ('20 o największym kącie, tylko okazje (< −1)', g('jak', 'okazja < −1', 20, 1), 'tab:orange'), ('10 o największym kącie, zakup w ±1 odchyleniu', g('jak', '±1', 10, 1), 'tab:red')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Spółki jakościowe z największym kątem linii regresji (5 lat lub od początku notowań)'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r253_kat.png', dpi=130)
R = json.load(open('../../docs/data/lista.json'))['rows']; o = []
for r in R:
    c = json.load(open(f"../../docs/data/spolki/{r['t']}.json"))['ceny'] or {}; y = np.log(np.array([q for q in c.get('c') or [] if q], float))[-260:]; n = len(y)
    if n < 52: continue
    q = np.arange(n) - (n - 1) / 2; b = q @ (y - y.mean()) / (q @ q); e = y - y.mean() - b * q; o.append((r['t'], r['wd'], r['mc'] / 1e9, 100 * np.expm1(b * 52), e[-1] / e.std(), n))
o = pd.DataFrame(o, columns=['t', 'wd', 'mc', 'kat', 'z', 'tyg']).sort_values('kat', ascending=False); j = o[o.wd == 'spelnia'].reset_index(drop=True); j.index += 1; print(len(j)); print('±1:', [(t, round(k), round(z, 1)) for t, k, z in j[j.z.abs() <= 1].head(12)[['t', 'kat', 'z']].values]); print('okazje w pierwszych 40:', [(t, round(k), round(z, 1)) for t, k, z in j.head(40)[j.head(40).z < -1][['t', 'kat', 'z']].values]); print(o[o.t.isin(['PANW', 'AVGO'])].round(1).to_string()); o.round(2).to_csv('../wyniki/r253_dzis.csv', index=False)
