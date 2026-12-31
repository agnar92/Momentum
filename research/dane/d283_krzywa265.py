"""Krzywa kapitału i spadki: 3 / 10 / 20 spółek na rynek (etap 265)."""
import pickle
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
D = pickle.load(open(sys.argv[1], 'rb')); OK = D['OK']; dt_ = [pd.Timestamp('2012-01-31')] + [m.to_timestamp(how='end') for m in OK]
K = {'3 spółki na rynek': (D['X'][3], '#257de0', 1.8), '10 spółek na rynek': (D['X'][10], '#f47230', 3), '20 spółek na rynek': (D['X'][20], '#00b894', 1.8), 'Pół S&P 500, pół WIG': (D['idx'], '#6b6a65', 1.8)}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': '#191919', 'xtick.color': '#5f5e5a', 'ytick.color': '#5f5e5a'}); F, (A, B) = plt.subplots(2, 1, figsize=(11, 8.8), height_ratios=[2.2, 1.2], sharex=True, facecolor='#fcfcfb'); pod = []
for n, (r, c, w) in K.items():
    e = 10 * np.append(1, np.cumprod(1 + r)); d = 100 * (e / np.maximum.accumulate(e) - 1); A.plot(dt_, e, color=c, lw=w, zorder=2 + w); B.plot(dt_, d, color=c, lw=w * .75, zorder=2 + w); i = int(d.argmin()); B.plot(dt_[i], d[i], 'o', color=c, ms=7, mec='#fcfcfb', mew=1.5, zorder=9); pod.append([np.log10(e[-1]), f'{n}\n{e[-1]:.0f} tys. zł', c, f'{n.replace(" na rynek", "").replace("Pół S&P 500, pół WIG", "same indeksy")}: −{-d[i]:.0f} %']); print(n, round(e[-1]), round(100 * ((e[-1] / 10) ** (12 / len(r)) - 1), 1), round(d[i]), dt_[i].date(), 'dziś', round(d[-1]))
mx = max((10 * np.cumprod(1 + r)).max() for r, _, _ in K.values()) * 1.2; A.set_yscale('log'); A.set_ylim(8, mx); t = [v for v in (10, 20, 50, 100, 200, 500, 1000) if v < mx]; A.set_yticks(t); A.set_yticklabels([str(v) for v in t]); A.minorticks_off(); od = np.log10(mx / 8) * .115; yy = []
for p in (q := sorted(pod, key=lambda p: p[0])): yy.append(max(p[0], yy[-1] + od) if yy else p[0])
for p, y in zip(q, yy): A.annotate(p[1], (dt_[-1], 10 ** p[0]), xytext=(1.03, 10 ** y), textcoords=('axes fraction', 'data'), va='center', weight='bold', arrowprops=dict(arrowstyle='-', color=p[2], lw=1.2, shrinkA=2, shrinkB=0), annotation_clip=False)
A.text(0, 1.115, 'Pół USA, pół GPW: ile spółek na rynek?', transform=A.transAxes, fontsize=16, weight='bold'); A.text(0, 1.05, 'Ile tys. zł byłoby z 10 tys. zł z początku 2012 roku. Skala logarytmiczna, przed podatkiem, wynik GPW zawyżony.', transform=A.transAxes, color='#5f5e5a', fontsize=10.5)
B.text(0, 1.05, 'Spadek od ostatniego szczytu, %', transform=B.transAxes, weight='bold'); B.text(1.03, .55, 'Najgłębszy spadek\n' + '\n'.join(p[3] for p in pod), transform=B.transAxes, va='center', linespacing=1.5, weight='bold')
for x in (A, B): x.set_facecolor('#fcfcfb'); x.grid(axis='y', color='#e4e3de', lw=.8); x.set_axisbelow(True); [x.spines[z].set_visible(False) for z in ('top', 'right', 'left')]; x.spines['bottom'].set_color('#c9c8c2'); x.tick_params(length=0)
A.set_xlim(dt_[0], dt_[-1]); F.subplots_adjust(left=.06, right=.775, top=.89, bottom=.05, hspace=.16); F.savefig(sys.argv[2], dpi=180, facecolor=F.get_facecolor())
