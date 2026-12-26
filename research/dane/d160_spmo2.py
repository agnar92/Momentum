"""Etap 183, dopisek: mój portfel w okresie SPMO, wrażliwość na miesiące wymiany, wkład spółek, wykres."""
from d159_spmo import *   # noqa: F403
import d159_spmo as A, d157_kiedy_zsiasc as Q
e, g, rf, R1 = pd.read_pickle(f'{E}/spmo183.pkl'); a = pd.Period('2015-11', 'M'); b = pd.Period('2026-11', 'M')
moj = pd.Series(Q.bufor('śr', 20, 5)[0], Q.MR); s = SR; W = [op(n, x.loc[p:k], s.loc[p:k]) for n, x in (('SPMO', e.SPMO), ('mój portfel (etap 182)', moj), ('replika', R1['replika SPMO'])) for p, k in ((a, b), (a, '2023-12'), ('2024-01', b))]
print(pd.DataFrame(W).round(2).to_string(index=False)); pd.DataFrame(W).round(3).to_csv('../wyniki/r233_moj_vs_spmo.csv', index=False)
w = []
for k in range(1, 7): r, o, _ = replika(mies=(k, k + 6)); w.append({'dane z miesięcy': f'{k}/{k + 6}', **{n: round(cagr(r.loc[p:q]) - cagr(s.loc[p:q]), 1) for n, p, q in (('2012-26', '2012-09', b), ('okres SPMO', a, b), ('do 2023', a, '2023-12'), ('2024-26', '2024-01', b))}, 'spadek': round(dd(r))})
w = pd.DataFrame(w); print('Miesiące wymiany, pp ponad SPY'); print(w.to_string(index=False)); w.to_csv('../wyniki/r233_miesiace.csv', index=False)
# wkład: różnica repliki do rynku ważonego kapitalizacją - zapis wag przez podmianę zwrotów jednej spółki na zwrot SPY
def bez(nazwy, p, k):
    A.RW = A.Rx.copy()
    for t in nazwy: A.RW[:, KO[t]] = np.where(np.isfinite(A.RW[:, KO[t]]), SR.reindex(IDX).values, A.RW[:, KO[t]])
    r = A.replika()[0]; A.RW = A.Rx
    return round(cagr(r.loc[p:k]) - cagr(s.loc[p:k]), 1)
G_ = [t for t in ('NVDA', 'META', 'AMZN', 'MSFT', 'AAPL', 'GOOGL', 'GOOG', 'AVGO', 'LLY', 'PLTR', 'TSLA', 'NFLX', 'JPM', 'WMT', 'MU', 'ORCL', 'BRK-B', 'COST', 'GE') if t in KO]
x = pd.DataFrame([{'spółka zastąpiona przez SPY': t, 'okres SPMO': bez([t], a, b), '2024-26': bez([t], '2024-01', b)} for t in G_]); print('pełna replika:', bez([], a, b), bez([], '2024-01', b)); print(x.sort_values('okres SPMO').to_string(index=False))
n5 = list(x.sort_values('okres SPMO').iloc[:3, 0]); print('bez trzech', n5, bez(n5, a, b), bez(n5, '2024-01', b)); x.to_csv('../wyniki/r233_wklad.csv', index=False)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
f, ax = plt.subplots(2, 1, figsize=(11, 9)); os_ = lambda i: pd.PeriodIndex([i[0] - 1, *i]).to_timestamp(how='end')
for n, r, kw in (('Mój portfel z etapu 182 (20 najmocniejszych, po równo)', moj, dict(color='tab:orange', lw=1.8)), ('SPMO', e.SPMO, dict(color='tab:blue', lw=2.4)), ('S&P 500 (SPY)', s, dict(color='gray', lw=2.4))): r = r.loc[a:b]; ax[0].plot(os_(r.index), np.r_[1, np.cumprod(1 + r)], label=f'{n}: {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ','), **kw)
ax[0].axvline(pd.Timestamp('2023-12-31'), color='k', ls=':', lw=.8); ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(); ax[0].set_title('Od startu SPMO (XI 2015 – XI 2026); linia kropkowana = koniec 2023')
z = np.exp(np.cumsum(np.log1p(g) - np.log1p(rf))); ax[1].plot(os_(z.index), np.r_[1, z], color='tab:blue', lw=1.6); ax[1].set_yscale('log'); ax[1].yaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16])); ax[1].yaxis.set_minor_locator(FixedLocator([])); ax[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[1].axvline(pd.Timestamp('2000-01-01'), color='k', ls=':', lw=.8); ax[1].set_title('Duże spółki z momentum ÷ cała giełda USA, 1927–2026 (dane K. Frencha, bez kosztów); rośnie = momentum wygrywa'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r233_spmo.png', dpi=130)
print('French od 2000:', op('2000-', g.loc['2000-01':], rf.loc['2000-01':]))
