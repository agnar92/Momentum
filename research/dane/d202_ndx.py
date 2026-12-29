"""Etap 207: te same reguły na składzie Nasdaq-100 z tamtych lat (Wikipedia, ndx_sklad.csv), wszystkie okna."""
from d201_okna import *   # noqa: F403
IX = {t: j for j, t in enumerate(TK)}; NAZ = dict(FB='META', PCLN='BKNG', HANS='MNST', RIMM='BB', SHLD='SHLDQ', LINTA='QVCGA', QRTEA='QVCGA', SPLS='SPLS', NWSA='FOXA', IACI='IAC', LVNTA='GLIBA', BBBY='BBBYQ', JAVA='JAVA', UAUA='UAL', NIHD='NIHD', LMCA='FWONA', LMCK='FWONK'); DRUGA = dict(GOOG='GOOGL', FOX='FOXA', LBTYK='LBTYA', LBTYB='LBTYA', LMCK='LMCA', LILAK='LILA', BATRK='BATRA', DISCK='DISCA', NWS='NWSA')
def sklad(AM):
    n = pd.read_csv('ndx_sklad.csv', keep_default_na=False); n['m'] = pd.PeriodIndex(n.miesiac, freq='M'); G_ = {m: list(g.ticker) for m, g in n.groupby('m')}; PU, pok, brak = {}, {}, {}
    for m in AM:
        z = [k for k in G_ if k <= m]
        if not z: continue
        i = IDX.get_loc(m); t_ = G_[max(z)]; t_ = [t for t in t_ if DRUGA.get(t) not in t_]; o = []
        for t in t_:
            k = [IX[v] for b in (t, NAZ.get(t, t)) for v in (b + '_old', b + '_old1', b + '_old2', b) if v in IX and FIN[i, IX[v]]]
            if k: o.append(k[0])
            else: brak.setdefault(t, []).append(m.year)
        PU[m] = np.array(sorted(set(o))); pok[m] = len(PU[m]) / len(t_)
    return PU, pok, brak
if __name__ == '__main__':
    AM = pd.period_range('2008-07', '2026-10', freq='M'); PU, pok, brak = sklad(AM); print('pokrycie wg roku', pd.Series(pok).groupby(lambda m: m.year).mean().mul(100).round().astype(int).to_dict()); print('brak:', {k: (min(v), max(v)) for k, v in brak.items()})
    LN, BT = mac(AM); s = SR.loc[T1[0]:T1[1]].values; T8_ = ('2008-08', '2012-01'); TT = dict(T1=T1, T8=T8_); KL = [(t, W, N, l) for t in TT for W in [*OK, 'śr. 6–12'] for N in NN for l in ('bez bety', '< 2')]; PB = {m: pula('10mld', m) for m in AM}; M1 = pd.period_range(*T1, freq='M')
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: R = dict(zip(KL, p.map(go, [(*TT[t], W, N, VT, LIM[l], ()) for t, W, N, l in KL], 4))); BV = p.map(go, [(*T1, 9, N, dict(K=3), LIM[l], ()) for l in ('bez bety', '< 2') for N in NN]); B3 = p.map(go, [(*T1, 9, N, VT, LIM[l], tuple(R['T1', 9, N, l][1])) for l in ('bez bety', '< 2') for N in NN])
    ew = np.array([np.nanmean(RW[IDX.get_loc(m), PU[m - 1]]) for m in M1]); q = pd.read_csv('qqq_miesieczne.csv', index_col=0).QQQ; q.index = pd.PeriodIndex(q.index, freq='M'); q = q.pct_change().dropna().reindex(M1).dropna().values; op = lambda n, x: print(f'{n}: {cagr(x):.1f} / {dd(x):.0f}, Sharpe {sh(x):.2f}, I {cagr(x[:89]):.1f} II {cagr(x[89:]):.1f}'); op(f'QQQ ({len(q)} mies.)', q); op('spółki indeksu po równo', ew); op('SPY', s)
    T = tabela(R, KL, s); T.round(3).to_csv('../wyniki/r257_ndx.csv', index=False); j = 0
    for l in ('bez bety', '< 2'):
        for N in NN: x = R['T1', 9, N, l][0]; print(l, N, 'spółek, 9 mies.:', f'{cagr(x):.1f} / {dd(x):.0f}, Sharpe {sh(x):.2f}, t vs QQQ {nw(x[:len(q)] - q):.2f}, vs po równo {nw(x - ew):.2f}, bez celu zmienności {cagr(BV[j][0]):.1f} / {dd(BV[j][0]):.0f}, bez 3 najlepszych {cagr(B3[j][0]):.1f}', [TK[t] for t in R['T1', 9, N, l][1]]); j += 1
    pd.to_pickle((R, q, ew), f'{E}/ndx207.pkl'); D = pd.read_pickle(f'{E}/okna207.pkl'); f, ax = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True); md = lambda R_, W, l, h: np.median([cagr(R_['T1', W, N, l][0][h]) for N in NN])
    for a, R_, t, b in ((ax[0], D, 'Wszystkie spółki od 10 mld USD', ('S&P 500', cagr(s))), (ax[1], R, 'Nasdaq-100 (skład z tamtych lat)', ('QQQ', cagr(q)))):
        for l, c, n in (('< 2', 'tab:blue', 'beta < 2'), ('bez bety', 'tab:red', 'bez bety')): a.plot(OK, [md(R_, W, l, slice(None)) for W in OK], 'o-', color=c, label=n, lw=2)
        a.axhline(b[1], color='gray', ls='--', label=f'{b[0]}: {b[1]:.1f} %'.replace('.', ',')); a.set_title(t); a.set_xlabel('Z ilu miesięcy liczony kąt'); a.set_xticks(OK); a.grid(alpha=.3); a.legend(); a.set_ylim(0)
    ax[0].set_ylabel('Zysk rocznie, % (typowo dla 5 / 10 / 20 spółek)'); plt.tight_layout(); plt.savefig('../wyniki/r257_okna.png', dpi=130)
