"""Etap 176: ROIC ze 100 największych."""
exec(open('d110_etap175.py').read().split("\nif __name__ == '__main__':")[0]); O = lambda r: opis(r).iloc[0][['CAGR', 'h1', 'h2', 'DD', 'Sh', 't']].to_dict(); S = {}
for n, mm in (('rocznie', ROCZ), ('kwartalnie', KW)):
    for N in (10, 20, 30):
        wk = {}; sk = {}; r, ob = bieg_(['roic'], mm, wk, sk, N=N, big=True); S[n, N] = r; b3 = sorted(wk, key=wk.get)[-3:]; print(n, N, O(r), 'obrót', round(ob * 100), 'bez3', round(cagr(bieg_(['roic'], mm, N=N, big=True, bez=b3)[0][None])[0] * 100, 1), b3)
        if (n, N) == ('rocznie', 20): sk20 = sk
ew = []
for m in M: 
    d = m - 1
    if not ew or d.month == 1: l = list(TAB[d][TAB[d].r2 <= 100].index); w = pd.Series(1 / len(l), index=l)
    q = RR.loc[m].reindex(w.index).fillna(0); ew.append((w * q).sum()); w = w * (1 + q); w /= w.sum()
ew = np.array(ew); print('cała setka po równo', O(ew), '\nSPY', O(spy))
a = S['rocznie', 20]; y = pd.DataFrame({'ROIC100': a, 'setka': ew, 'SPY': spy}).add(1).groupby([m.year for m in M]).prod().sub(1).mul(100).round(1); print(y.T.to_string(), '\nlata > SPY', int((y.ROIC100 > y.SPY).sum()))
k = list(sk20)[-1]; print(k, sk20[k])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
f, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([M[0] - 1, *M]).to_timestamp(how='end')
for n, q, kw in [('20 o najwyższym ROIC ze 100, raz w roku', a, dict(color='tab:blue', lw=2)), ('To samo co kwartał', S['kwartalnie', 20], dict(color='tab:blue', lw=1.4, ls='--')), ('Cała setka po równo', ew, dict(color='tab:orange', lw=1.2)), ('SPY', spy, dict(color='gray', lw=2.4))]:
    v = np.r_[1, np.cumprod(1 + q.astype(float))]; h = (v / np.maximum.accumulate(v) - 1) * 100; ax[0].plot(x, v, label=f'{n}: {(v[-1] ** (12 / len(M)) - 1) * 100:.1f} % rocznie, spadek {h.min():.0f} %'.replace('.', ','), **kw); ax[1].plot(x, h, **kw)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 16])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('ROIC wśród 100 największych (II 2012 – XI 2026)'); ax[1].set_title('Obsunięcie od szczytu, %'); [z.grid(alpha=.3) for z in ax]; plt.tight_layout(); plt.savefig('../wyniki/r226_krzywe.png', dpi=130)
