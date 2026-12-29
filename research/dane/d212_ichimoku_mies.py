"""Etap 216: miesięczne Ichimoku (Tenkan > Kijun, cena nad chmurą; wyjście Tenkan < Kijun) na spółkach >= 10 mld USD."""
from d204_cem10_kat import *   # noqa: F403
O_ = ('2012-07', '2026-11')
def linie(Lw, km):
    n = len(IDX); C = np.where(FIN, np.exp(CUM), np.nan); H, L = C.copy(), C.copy(); W = np.exp(Lw); xr = np.zeros(C.shape, int)
    for i in range(1, n):
        if km[i] > km[i - 1] >= 0:
            q = W[km[i - 1] + 1:km[i] + 1] / W[km[i]]
            with np.errstate(all='ignore'): H[i] = np.fmax(C[i], C[i] * np.nanmax(np.where(np.isfinite(q), q, 0), 0)); L[i] = np.fmin(C[i], C[i] * np.nanmin(np.where(np.isfinite(q), q, 9e9), 0))
    x = pd.read_parquet('ohlc_top500.parquet'); x['m'] = pd.to_datetime(x.Date).dt.to_period('M'); ix = {t: j for j, t in enumerate(TK)}; pm = {m: i for i, m in enumerate(IDX)}
    x = x[x.t.isin(ix) & x.m.isin(pm) & (x.Close > 0)]; a, b = x.High / x.Close, x.Low / x.Close; g = a.between(1, 4) & b.between(.15, 1); x, a, b = x[g], a[g], b[g]; r, k = x.m.map(pm).values, x.t.map(ix).values; H[r, k] = C[r, k] * a.values; L[r, k] = C[r, k] * b.values; xr[r, k] = 1
    f = lambda k_: ((pd.DataFrame(H).rolling(k_).max() + pd.DataFrame(L).rolling(k_).min()) / 2).values
    t, k, s = f(9), f(26), f(52); sh_ = lambda v: np.vstack([np.full((26, v.shape[1]), np.nan), v[:-26]]); A, B = sh_((t + k) / 2), sh_(s); return C, t, k, np.fmax(A, B), np.fmin(A, B), np.isfinite(A) & np.isfinite(B), xr
def bieg(a):
    N, rank, o, z = a; rng = np.random.default_rng(z); w, po, out, tr, ile = {}, {}, [], [], []
    for m in pd.period_range(*O_, freq='M'):
        d = m - 1; i = IDX.get_loc(d); st = dict(w); P = PU[d]; ok_ = WE[i]
        for t in list(w):
            zle = not FIN[i, t] or T_[i, t] < K_[i, t] or (o.get('wyj') == 'chmura' and C_[i, t] < DO[i, t]) or (o.get('wyj') == 'kijun' and C_[i, t] < K_[i, t])
            if zle: tr.append((C_[i, t] / po[t][0] - 1 if FIN[i, t] else np.nan, i - po[t][1])); w.pop(t)
        L = np.array([t for t in P if ok_[t] and t not in w and (not o.get('nowe') or not WE[i - 1, t]) and (not o.get('beta') or np.nan_to_num(BT[d][t], nan=9) < 2)], int)
        if N and len(L):
            v = {'kąt': lambda: -np.nan_to_num(LN[d, 30, 6][0][L], nan=-9), 'r6': lambda: -np.nan_to_num(CUM[i, L] - CUM[i - 6, L], nan=-9), 'kap': lambda: np.argsort(np.argsort(-KP[i, L])), 'los': lambda: rng.random(len(L))}[rank](); L = L[np.argsort(v, kind='stable')][:N - len(w)]
        for t in L: w[t] = 0; po[t] = (C_[i, t], i)
        mian = N or max(len(w), 10); w = {t: 1 / mian for t in w}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); ile.append(len(w)); e = 1.
        if o.get('vt') and w: e = min(1, .25 / max(RW[i - 5:i + 1][:, list(w)].mean(1).std() * 12 ** .5, .01))
        x = RW[i + 1]; g = sum(q * x[t] for t, q in w.items()); out.append(e * g - .001 * ob); w = {t: q * (1 + x[t]) / (1 + g) for t, q in w.items()}
    return np.array(out), np.mean(ile), np.array(tr) if tr else np.zeros((1, 2))
def ini(*a): global PU, LN, BT, C_, T_, K_, GO, DO, WE, KP; PU, LN, BT, C_, T_, K_, GO, DO, WE, KP = a
if __name__ == '__main__':
    AM = pd.period_range('2012-06', '2026-10', freq='M'); Lw_, km, zr = tygodnie(); C, Tn, Kj, gora, dol, ma, xr = linie(Lw_, km)
    with mp.Pool(initializer=stw, initargs=(Lw_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items() if k[1] == 30}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}; WE = ma & (Tn > Kj) & (C > gora); KP = np.zeros(C.shape)
    for m in AM:
        i, j = IDX.get_loc(m), IDX.get_loc(pd.Period(f'{m.year}-01', 'M')); KP[i, PU[m]] = [KAP.get((m.year, TK[t]), 0) for t in PU[m]] * np.exp(CUM[i, PU[m]] - CUM[j, PU[m]])
    print('pula śr.', np.mean([len(PU[m]) for m in AM]).round(), 'z 78 mies. historii', np.mean([ma[IDX.get_loc(m), PU[m]].sum() for m in AM]).round(), 'spełnia warunek', np.mean([WE[IDX.get_loc(m), PU[m]].sum() for m in AM]).round(), 'prawdziwe max/min %', np.mean([xr[IDX.get_loc(m) - 60:IDX.get_loc(m) + 1][:, PU[m]].mean() for m in AM]).round(2))
    s = SR.loc[O_[0]:O_[1]].values; h = len(s) // 2; po_ = lambda f: np.array([RW[IDX.get_loc(m) + 1, f(m)].mean() for m in AM]); PO = po_(lambda m: PU[m]); PH = po_(lambda m: PU[m][ma[IDX.get_loc(m), PU[m]]])
    KL = [('wszystkie spełniające', 0, None, {}), ('wszystkie, tylko nowe sygnały', 0, None, dict(nowe=1)), ('wszystkie, wyjście też pod chmurą', 0, None, dict(wyj='chmura')), ('wszystkie, wyjście też pod Kijun', 0, None, dict(wyj='kijun')), ('wszystkie, beta < 2, zm. 25 %', 0, None, dict(beta=1, vt=1))] + [(f'{N} sp., {r}{x}', N, r, o) for r in ('kąt', 'r6', 'kap') for N in (5, 10, 20) for x, o in (('', {}), (', nowe', dict(nowe=1)), (', beta<2 zm. 25 %', dict(beta=1, vt=1)))]
    A = [(N, r, o, 0) for _, N, r, o in KL] + [(N, 'los', {}, z) for N in (5, 10, 20) for z in range(30)]
    with mp.Pool(initializer=ini, initargs=(PU, LN, BT, C, Tn, Kj, gora, dol, WE, KP)) as p: R = p.map(bieg, A, 2)
    w = lambda n, x, il=np.nan, tr=None: dict(n=n, CAGR=cagr(x), DD=dd(x), Sh=sh(x), I=cagr(x[:h]), II=cagr(x[h:]), t_SPY=nw(x - s) if x is not s else 0, t_pula=nw(x - PH) if x is not PH else 0, spolek=il, **({} if tr is None else dict(mies=tr[:, 1].mean(), plus=100 * np.nanmean(tr[:, 0] > 0), typ=100 * np.nanmedian(tr[:, 0]), sr=100 * np.nanmean(tr[:, 0]), sprz_rok=len(tr) / len(s) * 12)))
    init(LN, PU, BT); T = [w('SPY', s), w('pula po równo', PO), w('pula z 78 mies. historii', PH)]
    for N in (5, 10, 20): T.append(w(f'lista: kąt 30 tyg., beta<2, zm. 25 %, {N}', kat(O_, N, dict(K=3, vt=.25))[0], N))
    T += [w(k[0], r[0], r[1], r[2]) for k, r in zip(KL, R)]; T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r266_ichimoku_mies.csv', index=False)
    for j, N in enumerate((5, 10, 20)): q = [cagr(r[0]) for r in R[len(KL) + 30 * j:len(KL) + 30 * j + 30]]; print(N, 'losowe spośród spełniających 10/50/90 %:', np.quantile(q, [.1, .5, .9]).round(1), 'spadek', round(np.median([dd(r[0]) for r in R[len(KL) + 30 * j:len(KL) + 30 * j + 30]])))
    y = np.array([m.year for m in pd.period_range(*O_, freq='M')]); print(pd.DataFrame({k: {v: round(100 * (np.prod(1 + r[y == v]) - 1)) for v in np.unique(y)} for k, r in (('ichimoku', R[0][0]), ('pula', PH), ('SPY', s))}).T.to_string())
    i = IDX.get_loc(AM[-1]); L = PU[AM[-1]]; L = L[WE[i, L]]; print('dziś spełnia', len(L), [TK[t] for t in L[np.argsort(-KP[i, L])][:25]]); x = pd.PeriodIndex([pd.Period(O_[0], 'M') - 1, *pd.period_range(*O_, freq='M')]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in (('S&P 500', s, 'gray'), ('Wszystkie spółki od 10 mld po równo', PO, 'tab:olive'), ('Ichimoku miesięczne: wszystkie spełniające', R[0][0], 'tab:purple'), ('Obecna lista (linia 30 tygodni), 10 spółek', kat(O_, 10, dict(K=3, vt=.25))[0], 'tab:blue')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.3)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 40])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=9); ax[0].set_title('Tenkan > Kijun i cena nad chmurą (miesięcznie), wyjście: Tenkan < Kijun'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r266_ichimoku_mies.png', dpi=130)
