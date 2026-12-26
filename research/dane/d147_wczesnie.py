"""Etap 181 E (dopisane po D): co pomaga - wcześniejsze wejście czy wolumen; rozkłady 200 losowych portfeli; kiedy sygnał zaświecił w 2026; krzywe."""
from d146_obalanie import *   # noqa: F403
KM = {'R6 > 30 % (późne, jak CEM)': S1v, 'R6 > 30 % + obrót ≥ 1,25×': S1v & (OB >= 1.25), 'pierwszy szczyt po ≥ 6 mies., bez wolumenu': masz('W3', 0), 'pierwszy szczyt + obrót < 1×': masz('W3', 0) & (OB < 1), 'pierwszy szczyt + obrót ≥ 1,25×': masz('W3', 1.25), 'pierwszy szczyt + obrót ≥ 1,5×': masz('W3', 1.5), 'przecięcie SMA10 + obrót ≥ 1,5×': masz('W5', 1.5)}
def z3(z):
    n, s = z; f = kan(KM[n], '1000', s); a = sym(f, 10, '2012-01', '2026-11'); r = a[0]; c, d, h = st(r); t = a[1]; return dict(n=n, s=s, CAGR=c, DD=d, Sharpe=h, zysk=100 * (t[:, 0] > 0).mean(), fal=100 * ((t[:, 0] < 0) & (t[:, 1] <= 4)).mean(), p1=st(r[:84])[0], p2=st(r[84:])[0], p0=st(sym(f, 10, '2007-12', '2011-12')[0])[0], r=r)
if __name__ == '__main__':
    with mp.Pool() as p: X = pd.DataFrame(p.map(z3, [(n, s) for n in KM for s in range(200)], 8))
    B = X[X.n == list(KM)[0]].reset_index(drop=True); w = []
    for n in KM:
        g = X[X.n == n].reset_index(drop=True); w.append(dict(wariant=n, CAGR=g.CAGR.median(), p5=g.CAGR.quantile(.05), p95=g.CAGR.quantile(.95), DD=g.DD.median(), Sharpe=g.Sharpe.median(), l12_18=g.p1.median(), l19_26=g.p2.median(), l08_11=g.p0.median(), zyskowne=g.zysk.median(), falszywe=g.fal.median(), wygrywa_z_poznym=100 * np.mean(g.CAGR.values[:, None] > B.CAGR.values[None]), sharpe_wygrywa=100 * np.mean(g.Sharpe.values[:, None] > B.Sharpe.values[None])))
    T = pd.DataFrame(w).round(2); pd.set_option('display.width', 250); print(T.to_string(index=False)); T.to_csv('../wyniki/r231_wczesnie.csv', index=False)
    sr = {n: np.mean(np.stack(X[X.n == n].r.values), 0) for n in KM}; a = sr['pierwszy szczyt + obrót ≥ 1,5×']; s = SR.loc['2012-02':'2026-11'].values   # średnia z 200 portfeli = szeroki koszyk sygnału
    for n in KM:
        for b, v in (('SPY', s), ('późne R6', sr[list(KM)[0]])): e = sr[n] - v; print(f'  {n} (średnia 200) vs {b}: {1200 * e.mean():+.1f} pp/rok, t {e.mean() / e.std() * len(e) ** .5:.2f}')
    M, M2 = masz('W3', 1.5), masz('W3', 1.25)
    for t in ('PANW', 'AVGO', 'MRNA', 'MU', 'SNDK', 'DELL', 'FTNT', 'CRWD', 'OKTA', 'VLO', 'GKOS', 'AMD', 'LLY', 'NVDA', 'PLTR'):
        if t in KOL: j = KOL[t]; q = [(str(IDX[i]), 'x1,5' if M[i, j] else 'x1,25', round(100 * (Gv[-1, j] / Gv[i, j] - 1))) for i in range(200, len(IDX)) if M2[i, j]]; u = [str(IDX[i]) for i in range(200, len(IDX)) if S1v[i, j] and not S1v[i - 6:i, j].any()]; print(' ', t, 'nowy szczyt+obrót (zwrot % do 20 XI 2026):', q, '| CEM pierwszy raz:', u)
    for i in (-4, -3, -2, -1): L = LI['1000'][2026]; print(IDX[i], 'sygnały ×1,5:', [TK[j] for j in L if M[i, j]])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
    f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([pd.Period('2012-01', 'M'), *pd.period_range('2012-02', '2026-11', freq='M')]).to_timestamp(how='end')
    def srodek(n): g = X[X.n == n]; return g.iloc[(g.CAGR - g.CAGR.median()).abs().argmin()].r
    for n, lab, c in (('pierwszy szczyt + obrót ≥ 1,5×', 'Świeże wybicie: pierwszy szczyt od ≥ 6 mies. + obrót ≥ 1,5×', 'tab:blue'), (list(KM)[0], 'Momentum: już +30 % w 6 miesięcy (pula CEM)', 'tab:orange')):
        E_ = np.cumprod(1 + np.stack(X[X.n == n].r.values), 1); ax[0].fill_between(x[1:], np.quantile(E_, .1, 0), np.quantile(E_, .9, 0), color=c, alpha=.13); r = srodek(n); v = np.r_[1, np.cumprod(1 + r)]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, color=c, lw=2, label=f'{lab}: {st(r)[0]:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ',')); ax[1].plot(x, h, color=c, lw=1.6)
    v = np.r_[1, np.cumprod(1 + s)]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, color='gray', lw=2.6, label=f'S&P 500 (SPY): {st(s)[0]:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ',')); ax[1].plot(x, h, color='gray', lw=2); ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('10 spółek z sygnałem wybranych losowo: linia = typowy portfel, pas = 80 % z 200 portfeli (te same wyjścia)'); ax[1].set_title('Spadek od szczytu, %'); [a_.grid(alpha=.3) for a_ in ax]; plt.tight_layout(); plt.savefig('../wyniki/r231_krzywe.png', dpi=130)
