"""Etap 186: wykres GARP - replika i PEG od 2012; prawdziwe fundusze od II 2020."""
import os, numpy as np, pandas as pd
from d161_etf_style import cagr, dd
RS, e, q = pd.read_pickle(f"{os.environ['E181']}/garp186.pkl")
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
os_ = lambda i: pd.PeriodIndex([i[0] - 1, *i]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 10), height_ratios=[3, 2])
A = (('ETF growth (IVW)', e.IVW, dict(color='tab:blue', lw=1.8)), ('S&P 500 (SPY)', e.SPY, dict(color='gray', lw=2.6)), ('20 najniższych PEG, po równo', RS['PEG: 20 najniższych, po równo'], dict(color='tab:orange', lw=1.5)), ('GARP wg zasad S&P (symulacja)', RS['S&P 500 GARP (jak SPGP)'], dict(color='tab:green', lw=2.2)), ('Szybko rosnące i tanie (górne 1/3), po równo', RS['1/3 wzrostu i 1/3 tanich, po równo'], dict(color='tab:red', lw=1.5)))
B = (('GARP iShares (GARP)', q.GARP, dict(color='tab:purple', lw=2.2)), ('Nasdaq-100 (QQQ)', q.QQQ, dict(color='tab:cyan', lw=1.6)), ('ETF growth (IVW)', q.IVW, dict(color='tab:blue', lw=1.6)), ('S&P 500 (SPY)', q.SPY, dict(color='gray', lw=2.6)), ('GARP Invesco (SPGP)', q.SPGP, dict(color='tab:green', lw=2.2)))
for a, L, t, od in ((ax[0], A, 'Symulacja z raportów dostępnych w danym dniu, II 2012 – XI 2026', '2012-02'), (ax[1], B, 'Prawdziwe fundusze od startu GARP iShares, II 2020 – XI 2026', '2020-02')):
    for n, r, kw in L: r = r.loc[od:'2026-11']; a.plot(os_(r.index), np.r_[1, np.cumprod(1 + r)], label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ','), **kw)
    a.set_title(t); a.set_yscale('log'); a.yaxis.set_major_locator(FixedLocator([.75, 1, 1.5, 2, 3, 5, 8])); a.yaxis.set_minor_locator(FixedLocator([])); a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'.replace('.', ','))); a.grid(alpha=.3); a.legend(fontsize=9)
plt.tight_layout(); plt.savefig('../wyniki/r236_garp.png', dpi=130)
