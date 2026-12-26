"""Etap 187: wykres - średnia z 9 ustawień każdego sposobu."""
import os, numpy as np, pandas as pd
from d161_etf_style import cagr, dd
E = os.environ['E181']; R9, _ = pd.read_pickle(f'{E}/wyn187.pkl'); e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); e = e.pct_change(fill_method=None); MR = pd.period_range('2012-02', '2026-11', freq='M')
sr = lambda n: np.mean([r for k, (r, o) in R9.items() if k[0] == n], axis=0)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
x = pd.PeriodIndex([MR[0] - 1, *MR]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2]); W = [('QQQ', e.QQQ.loc[MR].values, 'tab:purple', 1.4), ('Samo momentum', sr('samo momentum (500)'), 'tab:blue', 2.4), ('S&P 500', e.SPY.loc[MR].values, 'gray', 2.6), ('Przyspieszające przychody + momentum', sr('przychody przyspieszają'), 'tab:cyan', 1.5), ('Koszyk ETF-u growth + momentum', sr('koszyk wzrostowy ETF'), 'tab:orange', 1.8), ('GARP + momentum', sr('GARP 75'), 'tab:green', 1.8), ('Mocno wzrostowe (przychody ≥ 20 %) + momentum', sr('przychody ≥ 20 %/rok'), 'tab:red', 1.8), ('20 o najwyższym wzroście, bez momentum', R9['V2', 'najwyższy wzrost zysku i przychodów (500), bez momentum', 3][0], 'tab:brown', 1.4)]
for n, r, c, lw in sorted(W, key=lambda w: -cagr(w[1])):
    v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=lw, label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',').replace('S&P 500,', 'S&P 500'))
    if n in ('Samo momentum', 'S&P 500', 'GARP + momentum'): ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.6)
    print(n, round(cagr(r), 1), round(dd(r)))
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('20 spółek z 500 największych w USA, II 2012 – XI 2026 (portfele z momentum: średnia z 9 ustawień)'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r237_wzrost_momentum.png', dpi=130)
