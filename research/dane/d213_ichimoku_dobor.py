"""Etap 217: dobór spółek do miesięcznego Ichimoku przy stałym wyjściu Tenkan < Kijun."""
from d212_ichimoku_mies import *   # noqa: F403
def cechy_m(a):
    d, Lt = a; i = IDX.get_loc(d); L = np.array(Lt); o = {}; ce = np.exp(CUM); lin_ = lambda W: (lambda Y, x: np.where(FIN[i - W + 1:i + 1][:, L].all(0), x @ (Y - Y.mean(0)) / (x @ x), np.nan))(CUM[i - W + 1:i + 1][:, L], np.arange(W) - (W - 1) / 2)
    for W in (3, 9, 12, 24, 36, 60): o[f'kąt {W} mies.'] = lin_(W)
    o['kąt 30 tyg.'] = LN[d, 30, 6][0][L]; o['zwrot 12−1'] = CUM[i - 1, L] - CUM[i - 12, L]; c = C_[i, L]; o['nad chmurą'] = c / GO[i, L]; o['nad Kijun'] = c / K_[i, L]; o['Tenkan nad Kijun'] = T_[i, L] / K_[i, L]; w = WE[:i + 1][:, L][::-1]; o['wiek sygnału'] = np.where(w.all(0), len(w), (~w).argmax(0)).astype(float); o['blisko szczytu 12 mies.'] = CUM[i, L] - CUM[i - 11:i + 1][:, L].max(0); o['zmienność'] = RW[i - 11:i + 1][:, L].std(0); o['beta'] = BT[d][L]; o['wielkość'] = KP[i, L]; o['ostatni miesiąc'] = CUM[i, L] - CUM[i - 1, L]
    if d in FU:
        g = FU[d].reindex([TK[t] for t in L]); kp = KP[i, L]
        for k in FN: o[k] = g[k].values.astype(float) if k not in ('cena / przychody', 'zysk ÷ cena') else None
        with np.errstate(all='ignore'): o['cena / przychody'] = kp / np.where(g.rev0 > 0, g.rev0, np.nan); o['zysk ÷ cena'] = g.ni0.values.astype(float) / kp
    return d, L, o
FN = ['przychody 1 rok', 'przychody 3 lata', 'przyspieszenie', 'zysk na akcję 1 rok', 'ROE', 'zysk brutto ÷ aktywa', 'ROIC', 'marża operacyjna', 'cena / przychody', 'zysk ÷ cena']
def fund():
    a = pd.concat([pd.read_parquet('styl185.parquet'), pd.read_parquet('styl187.parquet')]).merge(pd.read_parquet('jakosc188.parquet'), on=['D', 't'], how='left').merge(pd.read_parquet('garp186.parquet'), on=['D', 't'], how='left'); po = lambda x: x.where(x > 0)
    with np.errstate(all='ignore'):
        a['przychody 1 rok'] = a.rev0 / po(a.rev1) - 1; a['przychody 3 lata'] = (a.rev0 / po(a.rev3)) ** (1 / 3) - 1; a['przyspieszenie'] = a['przychody 1 rok'] - (a.rev1 / po(a.rev2) - 1); e0, e1 = a.ni0 / po(a.wad0), a.ni1 / po(a.wad1); a['zysk na akcję 1 rok'] = (e0 - e1) / e1.abs(); a['ROE'] = a.ni0 / po(a.eq0); a['zysk brutto ÷ aktywa'] = a.gp / po(a.akt); a['ROIC'] = a.ebit / po(a.eq0 + a.dlug.fillna(0)); a['marża operacyjna'] = a.ebit / po(a.rev0)
    a['m'] = pd.PeriodIndex(a.D, freq='M'); G = {m: g.drop_duplicates('t').set_index('t') for m, g in a.groupby('m')}; ks = sorted(G); return {d: G[max(k for k in ks if k <= d)] for d in pd.period_range('2012-06', '2026-10', freq='M')}
def rank(d, n, los=None):   # kolejność spełniających: cecha + kierunek, lista cech (średnia miejsc) albo losowo
    L, o = CEC[d]
    if los is not None: return np.random.default_rng([los, d.ordinal]).permutation(L)
    v = np.mean([pd.Series(o.get(k, np.full(len(L), np.nan))).rank(pct=True, ascending=s > 0).values for k, s in n], 0); g = np.isfinite(v); return L[g][np.argsort(-v[g], kind='stable')]
def port(a):
    n, N, o, los, od = a; w, po, out, tr = {}, {}, [], []
    for q, m in enumerate(pd.period_range(od, O_[1], freq='M')):
        d = m - 1; i = IDX.get_loc(d); st = dict(w); r = rank(d, n, los)
        for t in list(w):
            if not FIN[i, t] or (T_[i, t] < K_[i, t] if o != 'poza30' else t not in set(r[:30])): tr.append((C_[i, t] / po[t][0] - 1 if FIN[i, t] else np.nan, i - po[t][1])); w.pop(t)
        for t in ([t for t in r if t not in w][:N - len(w)] if N else [t for t in r[:10] if t not in w]): w[t] = 0; po[t] = (C_[i, t], i)
        w = {t: 1 / max(len(w), N or 10) for t in w}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); x = RW[i + 1]; g = sum(q_ * x[t] for t, q_ in w.items()); out.append(g - .001 * ob); w = {t: q_ * (1 + x[t]) / (1 + g) for t, q_ in w.items()}
    return np.array(out), np.array(tr) if tr else np.zeros((1, 2)), len(w)
def ini2(*a):
    global CEC, PU, LN, BT, C_, T_, K_, GO, WE, KP, FU; CEC, PU, LN, BT, C_, T_, K_, GO, WE, KP, FU = a
if __name__ == '__main__':
    AM = pd.period_range('2012-06', '2026-10', freq='M'); Lw_, km, zr = tygodnie(); C, Tn, Kj, gora, dol, ma, xr = linie(Lw_, km); FU = fund()
    with mp.Pool(initializer=stw, initargs=(Lw_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items() if k[1] == 30}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}; WE = ma & (Tn > Kj) & (C > gora); KP = np.zeros(C.shape)
    for m in AM: i, j = IDX.get_loc(m), IDX.get_loc(pd.Period(f'{m.year}-01', 'M')); KP[i, PU[m]] = [KAP.get((m.year, TK[t]), 0) for t in PU[m]] * np.exp(CUM[i, PU[m]] - CUM[j, PU[m]])
    sp_ = {m: PU[m][WE[IDX.get_loc(m), PU[m]]] for m in AM}; bez = {m: PU[m][ma[IDX.get_loc(m), PU[m]]] for m in AM}; arg = lambda c: (c, PU, LN, BT, C, Tn, Kj, gora, WE, KP, FU)
    with mp.Pool(initializer=ini2, initargs=arg({})) as p, np.errstate(all='ignore'): CEC = {d: (L, o) for d, L, o in p.map(cechy_m, [(m, sp_[m]) for m in AM], 8)}; CEB = {d: (L, o) for d, L, o in p.map(cechy_m, [(m, bez[m]) for m in AM], 8)}
    print('pokrycie raportami %', round(100 * np.mean([np.isfinite(o['przychody 1 rok']).mean() for L, o in CEC.values()]))); s = SR.loc[O_[0]:O_[1]].values; h = len(s) // 2; WS = np.array([RW[IDX.get_loc(m) + 1, sp_[m]].mean() for m in AM]); K_l = [k for k in CEC[AM[-1]][1]]; ALL = [((k, z),) for k in K_l for z in (1, -1)]
    with mp.Pool(initializer=ini2, initargs=arg(CEC)) as p: R = p.map(port, [(n, 0, '', None, O_[0]) for n in ALL], 2); Lo = p.map(port, [((), 0, '', z, O_[0]) for z in range(20)], 2)
    w = lambda n, x, tr=None, il=np.nan: dict(n=n, CAGR=cagr(x), DD=dd(x), Sh=sh(x), I=cagr(x[:h]), II=cagr(x[h:]), t=nw(x - WS) if x is not WS else 0, **({} if tr is None else dict(trans=len(tr), plus=100 * np.nanmean(tr[:, 0] > 0), typ=100 * np.nanmedian(tr[:, 0]), sr=100 * np.nanmean(tr[:, 0]), mies=tr[:, 1].mean(), koniec=il)))
    T = pd.DataFrame([w('SPY', s), w('wszystkie spełniające', WS)] + [w(f'{n[0][0]} {"↑" if n[0][1] > 0 else "↓"}', *r) for n, r in zip(ALL, R)]); print(T.sort_values('CAGR', ascending=False).round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r267_dobor.csv', index=False); print('10 losowych co mies.:', np.quantile([cagr(r[0]) for r in Lo], [.1, .5, .9]).round(1)); q = T.iloc[2:]; print('zgodność połów (rangi)', round(q.I.corr(q.II, method='spearman'), 2))
    od_ = [str(pd.Period(O_[0], 'M') + j) for j in range(12)]; b1 = q.sort_values('I', ascending=False).index[:3] - 2; b2 = q.assign(mn=q[['I', 'II']].min(axis=1)).sort_values('mn', ascending=False).index[:6] - 2; print('najlepsze w I połowie:', [ALL[j] for j in b1], 'ich II', [round(q.II.iloc[j], 1) for j in b1], '; pula II', round(cagr(WS[h:]), 1)); KO = [('3 najlepsze z I połowy razem', tuple(ALL[j][0] for j in b1))] + [(f'{ALL[j][0][0]} {"↑" if ALL[j][0][1] > 0 else "↓"}', ALL[j]) for j in dict.fromkeys([*b1, *b2])] + [('kąt 30 tyg. ↑', (('kąt 30 tyg.', 1),))]
    ZA = [(n, N, w_) for n in KO for N in (0, 10, 20) for w_ in ('', 'poza30')]
    def seria(C0):
        with mp.Pool(initializer=ini2, initargs=arg(C0)) as p: return p.map(port, [(n[1], N, w_, None, od) for n, N, w_ in ZA for od in od_], 4)
    U = []
    for et, C0 in (('Ichimoku', CEC), ('tylko 78 mies. historii', CEB)):
        Z_ = seria(C0)
        for j, (n, N, w_) in enumerate(ZA):
            X = [r[0][-(len(s) - 11):] for r in Z_[12 * j:12 * j + 12]]; f = lambda g: float(np.median([g(x) for x in X])); hh = len(X[0]) // 2; df = np.mean(X, 0) - WS[11:]; U.append(dict(wejscie=et, dobor=n[0], N=N or 'bez limitu', wyjscie=w_ or 'Tenkan<Kijun', CAGR=f(cagr), najg=min(map(cagr, X)), najl=max(map(cagr, X)), DD=f(dd), Sh=f(sh), I=f(lambda x: cagr(x[:hh])), II=f(lambda x: cagr(x[hh:])), t=nw(df)))
    U = pd.DataFrame(U); print('od', od_[-1], 'SPY', round(cagr(s[11:]), 1), 'pula', round(cagr(WS[11:]), 1)); print(U.round(2).to_string(index=False)); U.round(3).to_csv('../wyniki/r267_portfele.csv', index=False)
